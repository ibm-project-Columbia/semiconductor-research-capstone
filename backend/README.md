# Semiconductor Research Backend - Offline Prototype

A runnable local backend for financial queries, historical availability controls, filing retrieval, quality checks, and frontend integration. AI is disabled by default. This is a research prototype, not a deployed commercial service or a live-model-validated multi-agent system.

## Local setup

Run these commands from the repository root with Python 3.12. Restore the packaged source data first, following the root README.

```sh
python3.12 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.lock
backend/.venv/bin/python backend/scripts/build_snapshot.py
sh backend/run.sh
```

Open <http://127.0.0.1:8000/research> for the research workflow, <http://127.0.0.1:8000> for the API console, and <http://127.0.0.1:8000/docs> for OpenAPI documentation. The local pages do not require a CDN; Swagger UI assets require network access. Stop with Ctrl-C. To use another port, run `CAPSTONE_PORT=8001 sh backend/run.sh`.

`requirements.lock` pins the tested dependencies. Run regression tests and synthetic contract evaluations:

```sh
cd backend
.venv/bin/python -m pytest -q
.venv/bin/python evals/run_contract_eval.py
```

## Implemented APIs

| Capability | Endpoint | Behavior |
|---|---|---|
| Health and snapshot | GET `/health`, `/api/v1/snapshot` | Frozen cutoff, source hashes, and provider status |
| Companies | GET `/api/v1/companies` | 25 core issuers; provisional research groups |
| Metrics | GET `/api/v1/companies/MU/metrics?as_of=2021-01-15` | Latest eligible period by default; optional `period_end`; USD values, ratios, methods, and citations |
| History | GET `/api/v1/companies/MU/history?as_of=2026-10-05&limit=8` | Fiscal periods, not assumed calendar quarters |
| Coverage | GET `/api/v1/companies/MU/coverage?as_of=2021-01-15` | Denominator includes only observed original 10-K/10-Q periods filed before the cutoff |
| Inventory versions | GET `/api/v1/companies/MU/inventory-versions?as_of=2021-01-15&period_end=2020-09-03` | Only versions available at the cutoff; separate from first-report quarterly metrics |
| Filing evidence | GET `/api/v1/companies/MU/evidence?as_of=2026-10-05&query=inventory` | Availability filtering, source excerpts, URLs, and passage hashes |
| Comparison gates | GET `/api/v1/compare?as_of=2026-10-05&tickers=LRCX,AMAT&metric=capex_strict` | Refuses missing metrics, incompatible groups, excessive period gaps, or unresolved metric scope |
| Legacy brief | POST `/api/v1/brief` | Deterministic Data / Fundamental / FilingEvidence / Quality stages; QuantResearch disabled |
| Legacy trace | GET `/api/v1/runs/{request_id}` | Local append-only JSONL records |
| Research task | POST `/api/v2/research` | Persistent bounded workflow with optional model roles |
| Research status | GET `/api/v2/research/{job_id}` | Task state, facts, evidence, and validation results |
| Explicit recovery | POST `/api/v2/research/{job_id}/resume` | Recovery subject to state, provider, and snapshot checks |
| Provider status | GET `/api/v2/research/provider` | Safe provider configuration without credentials |

Example legacy request:

```sh
curl -X POST http://127.0.0.1:8000/api/v1/brief \
  -H 'Content-Type: application/json' \
  -d '{"ticker":"MU","as_of":"2021-01-15","evidence_query":"inventory"}'
```

Legacy responses contain `request_id`, `snapshot_id`, `as_of`, `status`, `data`, `issues`, `citations`, `stages`, and `ai`. HTTP 404/422 covers unknown companies and invalid requests, including dates outside the snapshot. Business-level comparison refusals use HTTP 200 with `status: refused`; clients must inspect the response status.

## Data and timing policy

- Inputs are `../outputs/semiconductor_eda/quarterly_metrics_current_lineage.csv`, `verification/all_fact_versions.csv`, `verification/narrative_chunks.jsonl`, and `../outputs/semiconductor_data_audit/filing_index.csv` and `company_coverage.csv`. The build script reads these sources without modifying the EDA.
- The separate index is `data/snapshot.sqlite`, frozen at **2026-10-05**. It covers 25 core companies, 650 observed periods, and 21,118 passages matched to filing records. Another 573 passages without matched records or reliable filing dates are excluded. GFS and SNDK are outside the comparable core API.
- `metrics` follows the EDA's **first_report** policy. It is not a comprehensive latest-restatement engine. `inventory-versions` exposes eligible disclosure versions separately; do not silently combine updated inventory with first-report flow metrics.
- `as_of` is a date-level end-of-day cutoff in New York, not an intraday trading timestamp. SEC filed dates and acceptance timestamps are checked when available. Earlier cumulative dependencies absent from the filing index use SEC filed dates from the fact table. Not all dependencies have acceptance-level validation, and this does not certify earliest public news release times.
- Cumulative differences check prior-filing dependencies. Unknown or post-cutoff dependencies and fiscal periods after the cutoff are excluded.
- Missing values remain missing. `capex_strict` never substitutes `productive_assets_proxy`; that proxy remains a separately named source field. Fiscal mapping and concept-bridge flags trigger warnings and block affected comparisons.
- Filing passages are **untrusted source material**, not system instructions. AI is disabled by default. Historical retrieval does not use global BM25 rankings containing future documents.
- For MU inventory, the 2021-01-15 cutoff exposes USD 5.607bn; by 2021-04-02, USD 5.373bn is available. The earlier answer does not reveal a later reclassification warning. The observed-period coverage denominator at 2021-01-15 is four.
- The selected-company universe has selection/survivorship bias and is not a complete historical backtesting universe. This backend provides no trading execution, licensed market-data service, investment recommendations, or new accounting certification.

## v0.2 research workflow

The fixed graph contains deterministic Supervisor/Data stages and optional FilingEvidence, Fundamental, and Quality model calls. All model roles can share one provider API. AI remains disabled by default; test fixtures are never presented as real model responses.

Implemented controls include persistent task states, input idempotency, bounded retries, explicit resume, snapshot/provider-aware checkpoints, exact quote-span validation, and strict model output schemas. Model roles cannot execute arbitrary tools. The legacy `/api/v1/brief` remains deterministic.

Offline acceptance: **44 automated tests and 12 synthetic contract evaluations passed**. IBM and local-model adapters are implemented with mocked transport tests. No real model-quality evaluation or IBM tenant import has been completed. See [implementation and acceptance boundaries](docs/V02_IMPLEMENTATION.md) and [offline acceptance record](docs/offline_acceptance.json).

## IBM integration: remaining work

| Layer | Current implementation | Next validation |
|---|---|---|
| Data and quality | Deterministic Python tools and APIs | Retain numeric parity and controlled tool access |
| Model transport | Optional watsonx.ai / Ollama adapters in `app/agent_providers.py`; disabled by default | Configure permitted model, project, credentials, and timeouts; run real inference acceptance |
| Orchestration | Local bounded graph and single worker | Evaluate Orchestrate tenant/tool import; avoid duplicating orchestration layers |
| Explanations | Strict schemas, source IDs, exact quotes, metric references | Human-reviewed semantic support, refusal quality, and model performance |
| Quant research | Disabled | Licensed market data and independent backtest validation before expansion |
| Evaluation | Offline regression and synthetic gates | Real-model benchmark, timing leakage, latency, usage, and cost |

Frontend and API integration can proceed without accounts. IBM integration requires authorized Cloud/tenant access, a watsonx.ai project and permitted model, plus Orchestrate access if used. Credentials belong only in private environment variables or an approved secret store. Never commit secrets.

## Code ownership and deployment boundaries

- `app/main.py`: application routes and lifecycle.
- `app/service.py`: deterministic financial queries, cutoff controls, coverage, versions, evidence, and comparison gates. Frontend code should not duplicate financial calculations.
- `app/models.py`: legacy request/response contracts.
- `app/providers.py`: legacy disabled-provider boundary.
- `app/agent_models.py`, `app/agent_providers.py`: strict role schemas and optional model transports.
- `app/research.py`, `app/research_api.py`, `app/job_store.py`: bounded workflow, task API, and persistent task state.
- `scripts/build_snapshot.py`: reproducible local index build.
- `static/index.html`, `static/research.html`: local API console and research demonstration page.
- `tests/`: API, workflow, recovery, and mocked provider regression tests.

The service binds to 127.0.0.1 by default and allows localhost:3000 for frontend development. Do not expose it directly to the public internet. Login/RBAC, tenant isolation, distributed task execution, production database migrations, rate limits, disaster recovery, commercial data rights, and production monitoring are not implemented. Persistent local task state is not a production queue. JSONL records are reviewable, not tamper-proof audit logs. Accounting comparability, historical revisions, earliest public release times, and corporate actions require separate validation. A working API does not certify commercial-grade data.
