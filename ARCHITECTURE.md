# Proposed agents versus implemented backend

The proposal uses multiple AI roles. The current backend runs a **deterministic workflow**; it has no model inference, autonomous planning, inter-agent conversation or cloud credentials. Role names in a trace do not establish a working multi-agent implementation.

| Role | Current executable behavior | Future model-assisted behavior |
|---|---|---|
| Supervisor | `Service.brief()` calls a fixed sequence | Route supported tasks and combine validated outputs |
| Data | Cutoff filters, dependency checks, metrics, coverage | Choose approved query tools; cannot change numeric results |
| Fundamental | Numeric ratios computed in Python | Interpret validated metrics with cited evidence |
| FilingEvidence | Date-filtered lexical retrieval and source excerpts | Select and summarize relevant passages; treat documents as untrusted data |
| QuantResearch | Explicitly disabled | Requires a separately validated market-data and backtest pipeline |
| Quality | Missing-data, comparison and timing rules | Add grounded-claim review; deterministic gates remain authoritative |

```mermaid
flowchart LR
    UI[Frontend / API console] --> API[FastAPI]
    API --> W[Fixed workflow today]
    W --> D[Data tools]
    W --> F[Financial calculations]
    W --> E[Dated evidence retrieval]
    D --> G[Deterministic quality gates]
    F --> G
    E --> G
    G --> R[Structured response + citations + run trace]
    AI[Future: one watsonx.ai provider] -.interpretation only.-> W
```

## Do agents need different APIs?

**No.** Multiple roles can share one model endpoint and authenticated provider client. Their differences are instructions, allowed tools, state, output schemas and evaluation criteria. Separate calls per role can incur separate inference usage even if the endpoint and model are shared.

| Connection | Required now? | Why / when |
|---|---|---|
| Local FastAPI and frozen SQLite | Yes, already implemented | Financial and evidence tools |
| watsonx.ai model endpoint | No; required when AI is enabled | Shared inference provider for role-specific calls |
| Orchestration runtime | Fixed Python sequence now | Choose a supported framework or Orchestrate later; not both by default |
| watsonx Orchestrate tenant/API | Only if selected | Register/route tools and operate agents in that tenant |
| SEC public acquisition | Only when fetching new source data | Cached prototype runs offline; source refresh must be separately reviewed |
| Licensed market-data service | Not for current financial-query prototype | Needed if a future QuantResearch design requires data not covered by validated cached research files |

## Implementation order

1. Keep the tested API and financial rules stable; connect frontend against its response schema.
2. Connect **one** tenant-approved model through `app/providers.py`; test one cited explanation end-to-end before adding roles.
3. Implement role-specific input/output schemas, prompts, tool allowlists, call budgets, retries and timeouts.
4. Add Supervisor routing and independent Quality review, while keeping numerical and cutoff rules in Python.
5. Compare fixed-workflow and multi-agent results on identical data, cutoff, questions and model budget; measure whether delegation improves grounded accuracy enough to justify cost/latency.
6. Enable QuantResearch only after data rights, price adjustments, corporate actions and backtest evaluation are sufficiently validated.

Until those steps are implemented and evaluated, label the delivered software **offline deterministic backend prototype, designed for later multi-agent integration**.
