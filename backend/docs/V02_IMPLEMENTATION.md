# v0.2: bounded research workflow

## What changed

The existing `/api/v1` deterministic financial API remains available. `/research` is a small application page for creating research tasks and viewing numeric facts, source quotations, role events and optional model interpretations.

The new workflow has a **fixed graph**, not open-ended autonomy:

```mermaid
flowchart TD
    R[Request: ticker + cutoff + period + focus] --> S[Supervisor: deterministic routing]
    S --> D[Data: deterministic metrics + coverage + eligible evidence]
    D --> G{Required metrics and selected-period evidence available?}
    G -->|No| X[Refuse interpretation]
    G -->|Yes, model disabled| W[Waiting for model: numeric result only]
    G -->|Yes, provider enabled| E[FilingEvidence model role: exact quotes]
    E --> Q1[Deterministic quote and passage-ID checks]
    Q1 --> F[Fundamental model role: qualitative observations + metric references]
    F --> Q2[Deterministic schema, reference and numeric-text checks]
    Q2 --> Q[Quality model role: approve or reject each observation]
    Q --> O[Release for human review, or withhold interpretation]
```

Supervisor and Data are ordinary Python code. FilingEvidence, Fundamental and Quality become separate model calls **only when a provider is explicitly enabled**. All three can share one provider/model. They have distinct prompts and output contracts; they cannot call arbitrary APIs, shell commands, SQL or URLs. This is a bounded multi-role AI workflow, not three independent autonomous systems.

## Evidence and financial rules

- Financial data remain the frozen 2026-10-05 snapshot. API v2 rejects later cutoffs.
- Required metrics, their filing dependencies and source timestamps pass the existing rules before inference.
- Evidence is additionally restricted to the financial statements' **selected fiscal-period source accessions**, not whatever later report happens to mention inventory.
- The Evidence role must return verbatim quotations from eligible excerpts; unknown source IDs and fabricated quotations are refused.
- The Fundamental role returns metric **keys**, never financial values, dates or source URLs. Values and ratios shown in the page are always code-generated.
- Numeric text in the qualitative interpretation is refused. This is a limited safeguard: it does not prove that qualitative prose, spelled-out numbers or causal claims are correct.
- Quality review checks every observation. A negative review withholds the interpretation. An approval must identify every observation and pass reference consistency checks.
- Same-model review can reproduce the same model's mistakes. Passing these gates is not a factual or accounting certification. Human review remains mandatory.
- QuantResearch, price forecasting, peer ranking and trade execution are not implemented in this release.

## Task API

| Operation | Endpoint |
|---|---|
| Provider and workflow configuration, without secrets | GET `/api/v2/research/provider` |
| Submit explicit research scope | POST `/api/v2/research` |
| Poll task and role events | GET `/api/v2/research/{job_id}` |
| Explicitly resume an eligible task | POST `/api/v2/research/{job_id}/resume` |

Example:

```sh
curl -X POST http://127.0.0.1:8000/api/v2/research \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: mu-inventory-first-run' \
  -d '{"ticker":"MU","as_of":"2026-10-05","focus":"inventory","question":"What do the selected quarter disclosures support?"}'
```

Poll the returned `poll_url`. Creation returns HTTP 202. Reusing the same idempotency key and identical request/snapshot returns the same task; changing the request under that key returns 409. The embedded queue accepts at most ten queued/running jobs. Terminal states include `completed`, `refused`, `waiting_for_model`, `failed` and `interrupted`.

A disabled provider does not simulate a model answer. With no eligible selected-period text, the task is refused even if numeric values are available. A failed/disabled/interrupted task can be resumed explicitly. Refused and completed tasks need a new request rather than automatically re-running paid inference.

## Persistence and failure handling

`backend/data/research_jobs.sqlite` is separate from the read-only financial database. SQLite stores requests, events, states and validated checkpoints. Model response bodies are not logged on failure; errors use sanitized codes.

- One embedded POSIX worker runs per task database, enforced with an exclusive file lock. This is a local development runner, **not** a distributed queue.
- After a crashed process releases its lock, the next runner marks unfinished running tasks as interrupted. Resume is explicit; queued tasks can continue.
- Snapshot/request/prompt/schema/provider fingerprints control checkpoint reuse. Changing the model invalidates model checkpoints. Data checkpoints are tied to the same frozen snapshot and data-contract version.
- A model role receives at most two attempts for transient transport/429/5xx failures. Access errors and schema/grounding failures do not trigger blind retries. A fresh/resumed graph has at most six inference attempts, in addition to any IAM token exchange.
- Each HTTP request has a thirty-second timeout and five-second connection timeout. There is no instant cancellation of an in-flight model request.
- Token counts are recorded when returned by the provider. No unverified monetary cost estimate is generated.
- Old job databases can contain drafts/requests from local research. They are ignored by Git and are not a tamper-proof audit system.

## Provider setup

Default: `CAPSTONE_AI_PROVIDER=disabled`. `.env.example` documents variable names, and is **not automatically loaded**. No keys are accepted through the browser or research API.

### Existing local Ollama service

This code does not install Ollama or download a model. If a model is already running locally:

```sh
export CAPSTONE_AI_PROVIDER=ollama
export CAPSTONE_AI_MODEL='your-installed-model-name'
export CAPSTONE_OLLAMA_URL=http://127.0.0.1:11434
sh backend/run.sh
```

Only loopback HTTP origins are accepted. Successful use depends on the installed model's ability to satisfy the structured contracts; an adapter contract test is not model-quality validation.

### IBM Cloud watsonx.ai

Use a project and chat-capable model approved in your tenant. Configure values in your terminal environment or deployment secret manager, not in Git:

- `CAPSTONE_AI_PROVIDER=watsonx`
- `WATSONX_SERVICE_URL`: your regional IBM Cloud `https://<region>.ml.cloud.ibm.com` origin
- `WATSONX_PROJECT_ID`
- `WATSONX_MODEL_ID` (or `CAPSTONE_AI_MODEL`)
- `IBM_CLOUD_API_KEY`
- `WATSONX_API_VERSION`: defaults to the versioned `2024-10-10` chat contract; confirm supported behavior for the target model/tenant

The adapter exchanges the key at IBM IAM, caches the token in memory, and calls `/ml/v1/text/chat`. These cloud contracts have **only been tested with mocked HTTP responses in this environment**. Model IDs, access permissions, tenant compatibility, actual output quality, cost and latency are not live-verified.

Changing provider configuration requires restarting the backend. A waiting task can then be resumed; the stored snapshot and input remain fixed.

## Validation and honest maturity

```sh
cd backend
.venv/bin/python -m pytest -q
.venv/bin/python evals/run_contract_eval.py
```

`evals/contract_results.json` reports synthetic contract/gate tests, not LLM accuracy. Fixture providers are available only in tests/evaluation; the server does not expose a fake-model mode.

Once a real provider is configured, `evals/run_live_eval.py` attempts one MU workflow and writes an ignored local acceptance artifact. It makes real inference requests, records the final status, and leaves semantic correctness and model accuracy unscored for human review.

Remaining work before any production claim: real-provider evaluation, authentication/RBAC, tenant isolation, deployment, production workers, cancellation, quotas, backups, migrations, observability, full data licensing and independent financial-source verification. The original financial data gaps are not cured by adding agents.

## IBM Orchestrate integration boundary

`python backend/scripts/export_ibm_tools.py` generates `docs/ibm_readonly_tools.openapi.json` containing only the three deterministic read-only endpoints: metrics, coverage and evidence. It is a **candidate import contract**, not a verified tenant integration.

An IBM cloud tenant cannot access a backend bound to the laptop's loopback address. Before importing there, provide an authenticated reachable deployment or an appropriate authorized development network path, update the OpenAPI server address, and verify the tenant's importer/schema support and tool outputs. This prototype does not create a public tunnel or expose the local service.

Choose one runtime to own orchestration in a deployment. If Orchestrate owns it, reuse the deterministic tools and port the role contracts; do not silently stack an independently looping ADK agent on top of another autonomous controller.

## Reference projects and sources

These are architecture references, not bundled runtime dependencies; no third-party implementation was copied into this release.

- [FinRobot equity research service](https://github.com/AI4Finance-Foundation/FinRobot/tree/master/finrobot_equity): research-task/report application pattern.
- [OpenBB REST API](https://docs.openbb.co/odp/python/quickstart/rest_api): exposing financial tools through a typed API.
- [EdgarTools](https://github.com/dgunning/edgartools): future alternative SEC extraction/crosschecking path; **not integrated in v0.2**.
- [TradingAgents](https://github.com/TauricResearch/TradingAgents): role/state/checkpoint design reference; **not installed**.
- [IBM Orchestrate ADK examples](https://github.com/IBM/ibm-watsonx-orchestrate-adk/tree/main/examples): typed tools, evaluations and runtime separation.
- [IBM chat API guide](https://www.ibm.com/watsonx/developer/capabilities/chat/) and [IBM IAM tokens](https://cloud.ibm.com/docs/iam?topic=iam-iamtoken_from_apikey): provider contract.
- [Ollama chat API](https://docs.ollama.com/api/chat): local optional model transport.
