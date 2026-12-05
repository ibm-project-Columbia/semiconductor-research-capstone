
import json
import sys
import time
from pathlib import Path

from pydantic import ValidationError

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))

from app.agent_providers import (
    provider_from_env,
    ProviderError,
)
from app.agent_models import (
    EvidenceCandidateSelection,
    FundamentalDraft,
)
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

INPUT_FILE = (
    Path.home()
    / "Desktop"
    / "bluebridge_model_c_success.json"
)

OUTPUT_FILE = (
    BACKEND
    / "evals"
    / "abc"
    / "results"
    / "model_b_pilot.json"
)


SYSTEM_PROMPT = """
You are a bounded semiconductor financial research assistant.

Generate exactly ONE short qualitative observation
using only the supplied metric keys and SEC quotations.

STRICT RULES:
1. Do not include ANY digits in the interpretation.
2. Do not mention quarter identifiers such as Q1, Q2, Q3, or Q4.
3. Do not mention fiscal years, dates, amounts, percentages,
   currency symbols, or numerical comparisons.
4. Do not convert numerical quantities into words.
5. Use only metric keys and passage IDs supplied in the input.
6. Describe only qualitative information directly
   supported by the SEC quotation.
7. Do not invent growth trends, causes, or future outcomes.
8. Avoid vague expressions such as "approximately a portion".

Example of an acceptable interpretation:
"The company reported significant revenue exposure
to the data center end market."

Return exactly one valid JSON object matching the schema.
Do not include Markdown or code fences.
"""



def main():
    job = json.loads(INPUT_FILE.read_text())
    baseline = (job.get("result") or {}).get("data") or {}
    request = job.get("request") or {}

    focus = request.get("focus")
    question = request.get("question")
    facts = baseline.get("facts") or []
    period_end = baseline.get("period_end")

    evidence = baseline.get("evidence") or {}
    passages = (
        (evidence.get("data") or {}).get("passages")
        or []
    )

    if not focus or not question or not period_end:
        raise ValueError("Missing research request fields")

    if not facts or not passages:
        raise ValueError("Missing SEC facts or passages")

    provider = provider_from_env()

    if not provider.enabled:
        raise RuntimeError("Model provider disabled")

    output = {
        "model_type": "B",
        "evaluation_type": "source_matched_pilot",
        "source_job_id": job.get("id"),
        "provider": provider.name,
        "model": provider.model,
        "ticker": baseline.get("ticker"),
        "focus": focus,
        "period_end": period_end,
        "as_of": baseline.get("as_of"),
        "status": "not_started",
        "reason_code": None,
        "observations": [],
        "verified_quotes": [],
        "deterministic_facts": facts,
        "raw_response": None,
        "model_latency_seconds": None,
        "pipeline_latency_seconds": None,
        "usage": {},
    }

    start = time.perf_counter()

    try:
        # 1. Extract eligible quote candidates
        candidates = evidence_candidates(passages)

        # 2. Prioritize relevant evidence
        ranked = rank_candidates_by_focus(
            candidates, focus
        )

        # 3. Check fiscal-period alignment
        ranked = filter_period_aligned_candidates(
            ranked, focus, period_end, question
        )

        # 4. Keep distinct source passages
        ranked = one_candidate_per_passage(ranked)

        if not ranked:
            raise RuleViolation(
                "no_eligible_quote_candidate"
            )

        candidate_ids = [
            c["candidate_id"] for c in ranked[:3]
        ]

        # 5. Reuse existing exact-quote validation
        selection = EvidenceCandidateSelection.model_validate(
            {"candidate_ids": candidate_ids}
        )

        selected = validated_candidate_selection(
            selection,
            candidates,
            passages,
        )

        output["verified_quotes"] = (
            selected.model_dump()["quotes"]
        )

        # 6. Build numeric-safe model input
        payload = qualitative_fundamental_payload(
            question,
            focus,
            facts,
            selected,
        )

        # 7. Exactly ONE Granite generation call
        model_start = time.perf_counter()

        try:
            reply = provider.complete(
                SYSTEM_PROMPT,
                payload,
                FundamentalDraft.model_json_schema(),
            )
        finally:
            output["model_latency_seconds"] = round(
                time.perf_counter() - model_start, 3
            )

        output["usage"] = reply.usage
        output["raw_response"] = reply.content

        # 8. Validate the model response schema
        draft = FundamentalDraft.model_validate_json(
            reply.content
        )

        # 9. Reuse existing deterministic gates
        validate_draft(
            draft,
            facts,
            selected,
            focus=focus,
        )

        output["observations"] = [
            ob.model_dump() for ob in draft.observations
        ]

        output["status"] = "gates_passed"

    except RuleViolation as e:
        output["status"] = "refused"
        output["reason_code"] = e.code

    except (ValidationError, ValueError, TypeError):
        output["status"] = "refused"
        output["reason_code"] = "model_schema_invalid"

    except ProviderError as e:
        output["status"] = "failed"
        output["reason_code"] = e.code

    finally:
        output["pipeline_latency_seconds"] = round(
            time.perf_counter() - start, 3
        )

        OUTPUT_FILE.parent.mkdir(
            parents=True, exist_ok=True
        )

        OUTPUT_FILE.write_text(
            json.dumps(output, indent=2, ensure_ascii=False)
        )

    print("\n=== Model B Results ===")
    print("Status:", output["status"])
    print("Reason:", output["reason_code"])
    print(
        "Model latency:",
        output["model_latency_seconds"],
    )
    print(
        "Pipeline latency:",
        output["pipeline_latency_seconds"],
    )
    print("Token usage:", output["usage"])
    print(
        "Verified quotes:",
        len(output["verified_quotes"]),
    )
    print(
        "Observations:",
        len(output["observations"]),
    )

    print("\nGenerated observations:")
    print(json.dumps(
        output["observations"],
        indent=2,
        ensure_ascii=False,
    ))

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
