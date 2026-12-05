
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))

from app.config import DB_PATH
from app.service import Service
from app.agent_models import ResearchRequest
from app.research import ResearchRunner, GateError, FOCUS
from app.demo_rules import (
    RuleViolation,
    focused_evidence_queries,
    merge_focused_evidence,
)

ROOT = Path(__file__).resolve().parent
CASES_FILE = ROOT / "benchmark_cases.json"
OUTPUT_DIR = ROOT / "input_bundles"


def prepare_source_material(service, request):
    ticker = request.ticker.upper()
    asof = request.as_of.isoformat()
    period = (
        request.period_end.isoformat()
        if request.period_end else None
    )

    query, required, _ = FOCUS[request.focus]

    # Read independently from the frozen SEC Service.
    metrics = service.metrics(ticker, asof, period)
    selected_period = metrics["data"]["period_end"]

    eligible_rows = [
        row for row in service.rows(ticker, asof)
        if row["period_end"] == selected_period
        and row["metric"] in required
    ]

    source_rows = [
        {
            "metric": row["metric"],
            "value": row["value"],
            "period_end": row["period_end"],
            "filed": row["filed"],
            "accession": row["accession"],
        }
        for row in eligible_rows
    ]

    accessions = sorted({
        row["accession"] for row in eligible_rows
    })

    # Preserve official filing metadata.
    filing_metadata = []

    if accessions:
        with service.db() as con:
            for accession in accessions:
                row = con.execute(
                    """
                    SELECT accession, form, filed,
                           report_date, url
                    FROM filings
                    WHERE accession = ?
                    """,
                    (accession,),
                ).fetchone()

                if row:
                    filing_metadata.append(dict(row))

    # Retrieve eligible evidence using the same
    # focus-specific retrieval policy as the workflow.
    evidence_error = None

    if request.focus in {"revenue", "profitability"}:
        responses = [
            service.evidence(
                ticker, asof, term,
                limit=5,
                accessions=accessions,
            )
            for term in focused_evidence_queries(
                request.focus, query
            )
        ]

        try:
            evidence = merge_focused_evidence(
                responses,
                request.focus,
                asof,
                set(accessions),
                limit=5,
            )
        except RuleViolation as exc:
            evidence_error = exc.code
            evidence = {"data": {"passages": []},
                        "citations": []}
    else:
        evidence = service.evidence(
            ticker, asof, query,
            limit=5,
            accessions=accessions,
        )

    return {
        "ticker": ticker,
        "as_of": asof,
        "period_end": selected_period,
        "focus": request.focus,
        "question": request.question,
        "required_metrics": required,
        "source_metric_rows": source_rows,
        "filing_metadata": filing_metadata,
        "passages": (
            evidence.get("data") or {}
        ).get("passages", []),
        "evidence_citations": evidence.get(
            "citations", []
        ),
        "evidence_error": evidence_error,
    }


def main():
    benchmark = json.loads(CASES_FILE.read_text())
    cases = benchmark["cases"]

    service = Service(DB_PATH)

    # Reuse production Data Gate logic locally.
    # This does NOT start a worker or make AI calls.
    runner = ResearchRunner(
        service=service,
        store=None,
        provider=None,
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("=== BENCHMARK INPUT PREPARATION ===")
    print("Snapshot:", service.meta["snapshot_id"])
    print("Cases:", len(cases))

    for case in cases:
        case_id = case["case_id"]

        if case["snapshot_id"] != service.meta["snapshot_id"]:
            raise ValueError(
                f"Snapshot mismatch for {case_id}"
            )

        request = ResearchRequest.model_validate(
            case["request"]
        )

        source_material = prepare_source_material(
            service, request
        )

        try:
            gated_baseline = runner.data(request)
            gate_status = "passed"
            gate_reason = None

        except GateError as exc:
            gated_baseline = None
            gate_status = "refused"
            gate_reason = exc.code

        bundle = {
            "case_id": case_id,
            "snapshot_id": service.meta["snapshot_id"],
            "request": case["request"],
            "source_material": source_material,
            "gated_baseline": gated_baseline,
            "data_gate": {
                "status": gate_status,
                "reason": gate_reason,
            },
        }

        output = OUTPUT_DIR / f"{case_id}.json"
        output.write_text(
            json.dumps(
                bundle,
                indent=2,
                ensure_ascii=False,
            )
        )

        print(f"\n{case_id}")
        print(
            "Source metric rows:",
            len(source_material["source_metric_rows"])
        )
        print(
            "Source passages:",
            len(source_material["passages"])
        )
        print("Data Gate:", gate_status)
        print("Gate Reason:", gate_reason)
        print("Saved:", output)


if __name__ == "__main__":
    main()
