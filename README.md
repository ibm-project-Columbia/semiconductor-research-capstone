# Semiconductor Research Capstone

IBM capstone research workspace: semiconductor financial-disclosure EDA, source validation, a runnable offline FastAPI backend, and a proposed multi-agent / IBM integration plan.

**Current implementation (v0.2):** deterministic financial tools, a persistent bounded research workflow, and optional FilingEvidence / Fundamental / Quality model roles. **AI remains disabled by default; no real model inference has been validated in this environment.** This is a research prototype, not a commercial-certified financial database or trading system.

## Start here

| Material | Location |
|---|---|
| Backend source, API contract and setup | [backend/README.md](backend/README.md) |
| Current EDA report | [outputs/semiconductor_eda/report.md](outputs/semiconductor_eda/report.md) · [HTML](outputs/semiconductor_eda/report.html) |
| Current quarterly panel | [company_quarter_panel_current.csv](outputs/semiconductor_eda/company_quarter_panel_current.csv) |
| Metric lineage | [quarterly_metrics_current_lineage.csv](outputs/semiconductor_eda/quarterly_metrics_current_lineage.csv) |
| Data validation and revisions | [verification](outputs/semiconductor_eda/verification) |
| Business, multi-agent and IBM integration plan | [Plan](outputs/semiconductor_business_plan/Semiconductor_Business_MultiAgent_IBM_Plan.md) · [PDF](outputs/semiconductor_business_plan/Semiconductor_Business_MultiAgent_IBM_Plan.pdf) |
| Latest ten-slide presentation | [Median-fixed deck](outputs/IBM_W4_review/IBM_W4_Key_Messages_Median_Fixed_10Slides.pptx) |
| Original source acquisition and coverage | [semiconductor_data_audit](outputs/semiconductor_data_audit) |
| Complete source-data inventory and hashes | [data_manifest.json](data_manifest.json) |

The latest PPT filename is explicitly identified above. Other decks and earlier provisional EDA outputs are retained as history; do not treat them as the current conclusion. Legacy Olist projects are **not included**.

## Clone and run locally

Python **3.12** is recommended for the backend. Git access to this private repository is required to clone; no IBM credentials are needed to run the prototype.

```sh
git clone https://github.com/ibm-project-Columbia/semiconductor-research-capstone.git
cd semiconductor-research-capstone
python3.12 scripts/restore_data.py
python3.12 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.lock
backend/.venv/bin/python backend/scripts/build_snapshot.py
sh backend/run.sh
```

Open <http://127.0.0.1:8000/research> for the new research workflow, <http://127.0.0.1:8000> for the deterministic API console, or <http://127.0.0.1:8000/docs> for OpenAPI. The backend binds only to loopback. Stop with Ctrl-C.

```sh
cd backend
.venv/bin/python -m pytest -q
```

The suite currently has 44 passing tests covering financial cutoff rules, model contracts, fabricated evidence, retry/resume, idempotency and provider transport guards. Twelve synthetic contract/gate evaluation cases also pass. No real model accuracy score has been measured.

## Why data are split into archive volumes

Downloaded SEC / issuer documents, extracted text, raw snapshots and large crosscheck tables are preserved in `data_volumes/` as checksum-protected parts of one ZIP. Small source code, charts, reports and core CSVs remain browsable in the repository. This avoids individual oversized GitHub files and duplicating the large generated API database.

- `python3.12 scripts/restore_data.py --verify-only` checks all volumes and archived file hashes without extracting.
- `python3.12 scripts/restore_data.py` restores missing data locally, with safe-path checks; it refuses to overwrite a differing existing file.
- Keep **all** numbered parts; individual parts are not standalone ZIPs.
- `backend/data/snapshot.sqlite` is rebuilt from the restored source files; local API run logs and virtual environments are excluded.
- Source versions discovered by later monitor runs are preserved separately. They are **not** silently merged into the frozen research snapshot.

## Snapshot and limitations

Financial snapshot cutoff: **2026-10-05**. Core scope: **25 companies / 650 observed fiscal periods**. GFS and SNDK remain separate from comparable core endpoints. Four core metrics have 650/650 coverage; five-metric strict PP&E-capex coverage still has **78 missing cells**. Missing metrics are not zero-filled or replaced with productive-assets proxies.

The API uses the EDA's **first_report** metric policy. Its separate inventory-version endpoint only returns disclosures available by the requested cutoff. Date-level SEC filing/acceptance checks are not earliest-public-announcement or intraday trading guarantees. Some fiscal mapping and concept bridges remain provisional. Current-universe selection introduces survivorship bias.

MU at 2021-01-15 must show the then-public 5.607bn inventory figure, not the later 5.373bn comparative presentation or an early warning about that future reclassification. Historical coverage uses four then-observed periods, not the full 26-period series.

Source data can support research, but accessibility does not establish commercial redistribution rights. Market-price licensing, full corporate-action reconciliation, complete statement certification and commercial permissions remain separate work. Archived monitor results and older report prose describe their own saved timestamps; they are not live service status.

## EDA reproducibility

Install `requirements-eda.lock` in a **separate environment**. It records the original EDA Python 3.9 environment; the backend has its own Python 3.12 environment and dependency lock.

The original scripts and inputs are preserved. Some original manifests contain workstation-specific source paths. After checksum verification and restoration, opt in to relocation before a cached rebuild:

```sh
python scripts/relocate_eda_manifests.py
python outputs/semiconductor_eda/verification/run_cached_pipeline.py
```

This rebuild writes research outputs and retains original manifest backups. It has not been certified end-to-end in a clean environment; original acquisition scripts may require provider access and should not be mistaken for an offline refresh. Read current validation tables and explicit account requirements before making commercial claims.

## Agent architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for proposed versus implemented roles and which APIs are actually required. Multiple agents can share one watsonx.ai endpoint; agent count does not imply API-provider count.

## v0.2 research workflow

See [implementation and acceptance boundaries](backend/docs/V02_IMPLEMENTATION.md), [synthetic evaluation results](backend/evals/contract_results.json) and the [candidate read-only IBM tool contract](backend/docs/ibm_readonly_tools.openapi.json). Research tasks persist in a separate local database; resumable model checkpoints are matched to snapshot, prompt/schema and provider configuration. This remains a local single-worker prototype with human review, not a production service.

## Next IBM integration

1. Keep financial calculations, cutoff checks and evidence retrieval as controlled Python tools.
2. Validate the optional transport in `backend/app/agent_providers.py` against a tenant-approved chat model; the current adapter tests mock HTTP and do not prove live access or model quality.
3. Add role-specific tool permissions and orchestration only after the deterministic API contract is stable.
4. Validate source citations, future-information exclusion, refusal behavior, latency and cost before enabling generated explanations.
5. Add authentication / RBAC, tenant isolation, deployment, persistent workers and production monitoring before a pilot involving external users.

IBM credentials, model entitlements and tenant access are not bundled. No secret should be committed.

## Rights and attribution

No open-source license or commercial data sublicense is granted by this private research repository. Third-party filings, provider data, and copied reference materials retain their respective rights and terms. References such as EdgarTools, Qlib and LEAN are research examples, not dependencies claimed to have been deployed here. See [DATA_NOTES.md](DATA_NOTES.md).
