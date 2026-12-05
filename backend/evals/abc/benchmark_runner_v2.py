
import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))

from app.agent_providers import provider_from_env
from evals.abc.benchmark_runner import (
    run_model_a,
    run_model_b,
    summarize_c,
)

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
BUNDLES = ROOT / "input_bundles"


def load_json(path):
    return json.loads(Path(path).expanduser().read_text())


def load_model_c(case):
    case_id = case["case_id"]

    if case_id == "MU_REVENUE_001":
        path = Path.home() / "Desktop/bluebridge_model_c_success.json"
    else:
        path = RESULTS / f"{case_id}_model_c_job.json"

    if not path.exists():
        raise FileNotFoundError(f"Saved Model C job missing: {path}")

    job = load_json(path)

    if job.get("request") != case["request"]:
        raise ValueError(f"Model C request mismatch: {case_id}")

    if job.get("snapshot_id") != case["snapshot_id"]:
        raise ValueError(f"Model C snapshot mismatch: {case_id}")

    return job


def prepare_cases():
    cases = load_json(ROOT / "benchmark_cases.json")["cases"]
    prepared = []

    for case in cases:
        case_id = case["case_id"]
        bundle = load_json(BUNDLES / f"{case_id}.json")

        if bundle.get("case_id") != case_id:
            raise ValueError(f"Bundle ID mismatch: {case_id}")

        if bundle.get("request") != case["request"]:
            raise ValueError(f"Bundle request mismatch: {case_id}")

        if bundle.get("snapshot_id") != case["snapshot_id"]:
            raise ValueError(f"Bundle snapshot mismatch: {case_id}")

        source = bundle["source_material"]
        cutoff = case["request"]["as_of"]

        # Ensure every displayed source row is cutoff eligible.
        for row in source["source_metric_rows"]:
            if row["filed"] > cutoff:
                raise ValueError(f"Future metric row: {case_id}")

        for citation in source["evidence_citations"]:
            if citation["filed"] > cutoff:
                raise ValueError(f"Future evidence citation: {case_id}")

        job = load_model_c(case)

        prepared.append((case, bundle, job))

    return prepared


def run_case(provider, case, bundle, c_job):
    source_material = bundle["source_material"]
    baseline = bundle.get("gated_baseline")
    gate = bundle["data_gate"]

    # A uses the independently prepared source material.
    a = run_model_a(provider, case, source_material)

    # B uses the independently recomputed Data Gate.
    if gate["status"] == "refused":
        b = {
            "status": "data_gate_refused",
            "reason_code": gate["reason"],
            "elapsed_seconds": 0,
            "usage": {
                "input_tokens": 0,
                "output_tokens": 0,
            },
            "observations": [],
        }
    elif baseline is None:
        raise ValueError("Passed Data Gate has no baseline")
    else:
        b = run_model_b(provider, case, baseline)
        b["deterministic_facts"] = baseline.get("facts", [])

    # C is loaded from the saved historical job.
    c = summarize_c(c_job, reused=True)
    c["reason_code"] = c_job.get("error_code")

    c_result = c_job.get("result") or {}
    c["brief_kind"] = (
        (c_result.get("brief") or {}).get("kind")
    )
    c["deterministic_facts"] = (
        (c_result.get("data") or {}).get("facts", [])
    )

    return {
        "case_id": case["case_id"],
        "snapshot_id": case["snapshot_id"],
        "input_basis": "independent_frozen_sec_service",
        "source_metric_rows": len(
            source_material["source_metric_rows"]
        ),
        "source_passages": len(
            source_material["passages"]
        ),
        "human_verified": case.get("human_verified", False),
        "score_status": "not_scored",
        "model_a": a,
        "model_b": b,
        "model_c": c,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()

    prepared = prepare_cases()

    print("=== BENCHMARK V2 ===")
    print("Cases:", len(prepared))

    for case, bundle, _ in prepared:
        print(
            case["case_id"],
            "| rows:",
            len(bundle["source_material"]["source_metric_rows"]),
            "| passages:",
            len(bundle["source_material"]["passages"]),
            "| data gate:",
            bundle["data_gate"]["status"],
        )

    if not args.run:
        print("\nPreview only. No IBM calls made.")
        print("Use --run to execute A and B.")
        return

    provider = provider_from_env()
    if not provider.enabled:
        raise RuntimeError("Model provider disabled")

    RESULTS.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )

    rows = []

    for case, bundle, c_job in prepared:
        result = run_case(provider, case, bundle, c_job)
        case_id = case["case_id"]

        path = RESULTS / f"{case_id}_v2_{run_id}.json"
        path.write_text(
            json.dumps(result, indent=2, ensure_ascii=False)
        )

        print("\nCase:", case_id)

        for name in ("model_a", "model_b", "model_c"):
            item = result[name]
            usage = item.get("usage") or {}

            print(
                name,
                "|", item.get("status"),
                "| reason:", item.get("reason_code"),
            )

            rows.append({
                "case_id": case_id,
                "model": name,
                "status": item.get("status"),
                "reason_code": item.get("reason_code"),
                "elapsed_seconds": item.get("elapsed_seconds"),
                "timing_type": (
                    "saved_job_lifecycle"
                    if name == "model_c"
                    else "local_execution"
                ),
                "input_tokens": usage.get("input_tokens"),
                "output_tokens": usage.get("output_tokens"),
                "human_verified": result["human_verified"],
                "score_status": "not_scored",
            })

        print("Saved:", path)

    csv_path = RESULTS / f"benchmark_v2_{run_id}.csv"

    with csv_path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0].keys()),
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\n=== BENCHMARK V2 COMPLETED ===")
    print("Results:", csv_path)
    print("Accuracy scoring: NOT YET PERFORMED")


if __name__ == "__main__":
    main()
