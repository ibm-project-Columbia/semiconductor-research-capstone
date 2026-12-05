
import argparse
import csv
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from pydantic import ValidationError

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))

from evals.abc import model_a, model_b
from app.agent_providers import provider_from_env, ProviderError
from app.agent_models import EvidenceCandidateSelection, FundamentalDraft
from app.demo_rules import (
    RuleViolation,
    evidence_candidates,
    rank_candidates_by_focus,
    filter_period_aligned_candidates,
    one_candidate_per_passage,
    validated_candidate_selection,
    qualitative_fundamental_payload,
    validate_draft,
)

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
API = "http://127.0.0.1:8080"


def api_json(method, path, payload=None):
    body = None if payload is None else json.dumps(payload).encode()
    req = Request(
        API + path,
        data=body,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=20) as response:
        return json.load(response)


def get_model_c(case, reuse_path=None):
    if reuse_path:
        job = json.loads(Path(reuse_path).expanduser().read_text())
    else:
        submitted = api_json("POST", "/api/v2/research", case["request"])
        job_id = submitted["job_id"]
        print("Model C job:", job_id)

        deadline = time.monotonic() + 180

        while True:
            job = api_json("GET", f"/api/v2/research/{job_id}")

            if job.get("state") in {
                "completed", "refused", "failed",
                "interrupted", "waiting_for_model"
            }:
                break

            if time.monotonic() > deadline:
                raise TimeoutError(
                    f"Model C job still running: {job_id}"
                )

            time.sleep(0.4)

    if job.get("request") != case["request"]:
        raise ValueError("Model C request does not match benchmark case")

    if job.get("snapshot_id") != case.get("snapshot_id"):
        raise ValueError("Model C snapshot does not match benchmark case")

    return job


def run_model_a(provider, case, baseline):
    output = {"status": "failed", "schema_valid": False}
    start = time.perf_counter()

    try:
        payload = {
            "research_request": case["request"],
            "financial_source_material": baseline,
        }

        reply = provider.complete(
            model_a.SYSTEM_PROMPT,
            payload,
            model_a.OUTPUT_SCHEMA,
        )

        output["raw_response"] = reply.content
        output["usage"] = reply.usage

        try:
            parsed = json.loads(reply.content)
            valid = (
                isinstance(parsed, dict)
                and set(parsed) == {"answer", "citations"}
                and isinstance(parsed["answer"], str)
                and isinstance(parsed["citations"], list)
                and all(isinstance(c, str) for c in parsed["citations"])
            )
        except (ValueError, TypeError):
            parsed = None
            valid = False

        output["parsed_response"] = parsed
        output["schema_valid"] = valid
        output["status"] = "generated" if valid else "schema_invalid"

    except ProviderError as exc:
        output["reason_code"] = exc.code

    output["elapsed_seconds"] = round(time.perf_counter() - start, 3)
    return output


def run_model_b(provider, case, baseline):
    output = {
        "status": "failed",
        "verified_quotes": [],
        "observations": [],
    }
    start = time.perf_counter()

    try:
        request = case["request"]
        focus = request["focus"]
        facts = baseline["facts"]
        passages = baseline["evidence"]["data"]["passages"]

        candidates = evidence_candidates(passages)
        ranked = rank_candidates_by_focus(candidates, focus)
        ranked = filter_period_aligned_candidates(
            ranked,
            focus,
            baseline["period_end"],
            request["question"],
        )
        ranked = one_candidate_per_passage(ranked)

        if not ranked:
            raise RuleViolation("no_eligible_quote_candidate")

        selection = EvidenceCandidateSelection.model_validate({
            "candidate_ids": [
                candidate["candidate_id"]
                for candidate in ranked[:3]
            ]
        })

        selected = validated_candidate_selection(
            selection, candidates, passages
        )

        output["verified_quotes"] = selected.model_dump()["quotes"]

        payload = qualitative_fundamental_payload(
            request["question"], focus, facts, selected
        )

        reply = provider.complete(
            model_b.SYSTEM_PROMPT,
            payload,
            FundamentalDraft.model_json_schema(),
        )

        output["raw_response"] = reply.content
        output["usage"] = reply.usage

        draft = FundamentalDraft.model_validate_json(reply.content)

        validate_draft(draft, facts, selected, focus=focus)

        output["observations"] = [
            item.model_dump() for item in draft.observations
        ]
        output["status"] = "gates_passed"

    except RuleViolation as exc:
        output["status"] = "refused"
        output["reason_code"] = exc.code

    except (ValidationError, ValueError, TypeError, KeyError):
        output["status"] = "refused"
        output["reason_code"] = "input_or_schema_invalid"

    except ProviderError as exc:
        output["reason_code"] = exc.code

    output["elapsed_seconds"] = round(time.perf_counter() - start, 3)
    return output


def summarize_c(job, reused):
    result = job.get("result") or {}
    usage = result.get("usage") or []

    started = job.get("created_at")
    finished = job.get("updated_at")
    elapsed = None

    if started and finished:
        begin = datetime.fromisoformat(started)
        end = datetime.fromisoformat(finished)
        elapsed = round((end - begin).total_seconds(), 3)

    return {
        "status": job.get("state"),
        "job_id": job.get("id"),
        "quality_verdict": (
            (result.get("quality_review") or {}).get("verdict")
        ),
        "usage": {
            "input_tokens": sum(x.get("input_tokens") or 0 for x in usage),
            "output_tokens": sum(x.get("output_tokens") or 0 for x in usage),
        },
        "elapsed_seconds": elapsed,
        "elapsed_type": "job_lifecycle",
        "reused": reused,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--reuse-c",
        help="Existing Model C job JSON; must match the benchmark case",
    )
    parser.add_argument("--reuse-c-map")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    cases = json.loads(
        (ROOT / "benchmark_cases.json").read_text()
    )["cases"]

    reuse_map = {}
    if args.reuse_c_map:
        reuse_map = json.loads(
            Path(args.reuse_c_map).expanduser().read_text()
        )
        if not isinstance(reuse_map, dict):
            raise ValueError("Reuse map must be a JSON object")

    if args.reuse_c and len(cases) > 1:
        raise ValueError(
            "For multiple cases, use --reuse-c-map instead"
        )

    print("Benchmark cases:", len(cases))

    if args.dry_run:
        for case in cases:
            print(
                case["case_id"],
                "| verified:", case["human_verified"],
                "| question:", case["request"]["question"],
            )
        return

    provider = provider_from_env()
    if not provider.enabled:
        raise RuntimeError("IBM model provider is disabled")

    RESULTS.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rows = []

    for case in cases:
        case_id = case["case_id"]
        print("\nRunning:", case_id)

        reuse_path = reuse_map.get(case_id, args.reuse_c)
        job = get_model_c(case, reuse_path)
        baseline = (job.get("result") or {}).get("data")

        record = {
            "case_id": case_id,
            "human_verified": case.get("human_verified", False),
            "score_status": "not_scored",
            "input_basis": "model_c_deterministic_baseline",
            "model_c": summarize_c(job, bool(reuse_path)),
        }

        if baseline:
            record["model_a"] = run_model_a(provider, case, baseline)
            record["model_b"] = run_model_b(provider, case, baseline)
        else:
            record["model_a"] = {"status": "not_run_no_baseline"}
            record["model_b"] = {"status": "not_run_no_baseline"}

        path = RESULTS / f"{case_id}_{run_id}.json"
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False))
        print("Saved:", path)

        for name in ("model_a", "model_b", "model_c"):
            item = record[name]
            usage = item.get("usage") or {}
            rows.append({
                "case_id": case_id,
                "model": name,
                "status": item.get("status"),
                "input_tokens": usage.get("input_tokens"),
                "output_tokens": usage.get("output_tokens"),
                "elapsed_seconds": item.get("elapsed_seconds"),
                "human_verified": case.get("human_verified", False),
                "score_status": "not_scored",
            })

    csv_path = RESULTS / f"benchmark_pilot_{run_id}.csv"

    with csv_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print("\n=== PILOT BENCHMARK COMPLETED ===")
    print("Cases:", len(cases))
    print("Result CSV:", csv_path)
    print("Accuracy scoring: NOT YET PERFORMED")


if __name__ == "__main__":
    main()
