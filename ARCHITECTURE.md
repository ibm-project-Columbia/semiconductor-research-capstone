# v0.2 agent architecture and implementation status

The software now implements a fixed, bounded research graph with optional model calls. AI remains disabled by default; no IBM or local-model inference was executed during acceptance. Supervisor and Data are deterministic Python roles. FilingEvidence, Fundamental and Quality have distinct prompts and structured contracts and share one configured model provider when enabled. QuantResearch remains disabled.

| Role | Implemented behavior |
|---|---|
| Supervisor | Explicit ticker/cutoff/focus routing, persistent task lifecycle |
| Data | Existing cutoff and lineage gates; selected-period financial facts and evidence |
| FilingEvidence | Optional model selection of exact quotes, followed by deterministic span/ID checks |
| Fundamental | Optional model interpretation using metric keys; numbers are rendered by code |
| Quality | Optional model review plus deterministic reference/approval consistency gates |
| QuantResearch | Not implemented; no price forecast, strategy backtest or execution |

Multiple roles do not require different API providers. The optional `watsonx` and `ollama` adapters implement the same internal completion contract. Tests use an explicitly synthetic fixture that is never offered as a server provider.

Read the [full implementation, reference projects and limitations](backend/docs/V02_IMPLEMENTATION.md). IBM ADK tool export is a candidate contract; tenant import and deployment have not been validated. Pick one orchestration runtime to own the final deployment.

Before a commercial claim, complete real-model evaluation, authentication, multi-user isolation, production job processing, observability, data rights and independent financial validation. Same-model review and exact quotations cannot certify semantic correctness.
