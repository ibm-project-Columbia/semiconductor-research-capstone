# Semiconductor Research Workbench
## Business Plan, Multi-Agent Architecture and IBM Integration Roadmap

Prepared 5 October 2026. Proposed plan; unvalidated business assumptions.

## Executive decision

Build an evidence-linked semiconductor research workbench for professional analysts, with a memory-sector entry point and a broader 25-company comparison universe.

The proposed startup sells a repeatable research workflow: reconcile fiscal-quarter financials, compare relevant peers, retrieve supporting disclosure passages and produce a reviewable research brief. The initial buyer is a small US equity research team or boutique investment firm covering semiconductors. Customer demand and willingness to pay have not yet been demonstrated.

The current data foundation supports a capstone prototype, not a certified commercial launch. IBM watsonx.ai is the proposed inference layer and watsonx Orchestrate the coordination layer. Numeric calculations, chronology rules and permission checks stay in deterministic backend services. The quantitative module tests hypotheses; it does not promise trading returns.

This is a proposed operating plan prepared on 5 October 2026. No IBM partnership, paid customer, market-data commercial license or deployed production system is claimed.

| Decision | Recommended scope | Evidence / dependency |
| --- | --- | --- |
| Product | Analyst workbench and source-linked company briefs | Validate workflow pain with actual users |
| Initial universe | 25 US-listed US-GAAP issuers; memory emphasis | 650 observed original filing periods |
| IBM role | watsonx.ai first; Orchestrate second | Tenant credentials and live evaluations required |
| Business model | Team subscription; limited paid design pilots | All prices and forecasts are planning hypotheses |
| Go/no-go | Pass data, product, license and tenant gates | Commercial launch remains conditional |

## 1. Existing foundation and limits

Use the available evidence to define what the product can safely support.

Core financial periods span 26 January 2020 to 2 August 2026, with 2019 lookback facts and a 5 October 2026 source cutoff. US listing geography does not mean US-only business exposure. Fiscal calendars and semiconductor operating models differ. GFS (IFRS) and SNDK (short listed history) remain separate cases. [R1]

The selected current-company universe is not survivorship-free. Data availability is measured against retrieved original filings, not an independent full historical listing calendar. A figure that passes a format comparison can still have a fiscal-date, accounting-scope or revision issue.

| Evidence | Current result | Product consequence |
| --- | --- | --- |
| Four core fields | Revenue, inventory, operating income and OCF: 650/650 | Use these for the common screen |
| Strict PP&E capex | 572/650 available; 78 gaps | Optional field; no zero imputation or broad-asset substitution |
| Financial checks | 172,567 aligned value checks; 1,524 arithmetic differences pass | Retain rounding rules and lineage |
| Disclosures | 506 documents; 21,691 source-located chunks | Show corpus coverage and missing-source flags |
| Remaining review | 28 calendar mapping rows; 12 alias bridges; 69 core revision contexts | Exclude or visibly flag in research |
| Prices and events | 47,467 screened bars; 690 filing-event candidates | Research-only pending licensing and timing validation |

*Numbers are local EDA results, not independently audited product quality scores. The bulk mirror route failed for 189 of 692 indexed filings; 506 total documents includes primary-hosted reports and additional PDFs. [R1]*

## 2. Customer, job and value proposition

Start with a narrow paying user whose daily work can be measured.

Primary user: a semiconductor equity analyst preparing earnings updates and peer comparisons. Buyer: a research director or portfolio manager at a small professional team. Initial product geography: US-listed disclosures; expansion into IFRS or global issuers requires separate normalization.

Proposed value: shorten the time from a question to a source-backed, reproducible brief. The distinctive workflow combines numeric lineage, fiscal-aware comparisons and text evidence. Customer interviews must establish whether this fills a real gap beside the customer's existing terminal, spreadsheets and internal research process.

| Customer segment | Job to be done | Pilot success evidence |
| --- | --- | --- |
| Boutique research team | Prepare a quarterly company / peer brief | Time saved, correctness and repeat use |
| Small investment research team | Track changes in inventory, cash flow and profitability | Useful alerts with manageable false positives |
| Corporate strategy / supplier team | Understand disclosed sector conditions | Relevant peer set and cited explanation |
| Student / university lab | Reproduce source-grounded financial research | Useful capstone validation; weaker initial commercial buyer |

*Suggested interview pool: 10-15 users across at least 5 teams. This is a recruiting target, not an existing customer pipeline. Seek 2-3 design partners; record consent, current workflow, alternatives and willingness to pay.*

## 3. Product scope and user experience

A user should receive an inspectable answer, not just a plausible narrative.

Example question: "Using only information available by the selected date, how has Micron's inventory intensity and operating cash flow changed, and what do the filings say about demand?" The interface displays the fiscal period, units, data cutoff, method, original filing, relevant excerpts and remaining uncertainty.

The first release supports company screening, subgroup-aware peer comparison, filing evidence search and exportable research briefs. Investment execution, personalized portfolio advice, tick-level trading, universal company coverage and guaranteed alpha are outside the proposed first release.

| Screen / feature | User-visible result | Required control |
| --- | --- | --- |
| Watchlist and coverage | Company universe, latest filing and missing fields | Fiscal date and source cutoff shown |
| Company detail | Revenue, inventory, GAAP operating profit and OCF | Explain derived and flagged values |
| Peer comparison | Business-model subgroup and selected periods | Warn on fiscal/calendar mismatch |
| Evidence workspace | Cited text next to numeric output | Source locators; relevant missing-document flags |
| Research brief | Editable narrative with traceable claims | Quality gate before export |
| Optional event study | Deterministic research result and assumptions | No claim of first-release timing or validated alpha |

*Frontend proposal: React/Next.js with a chart library. Backend proposal: Python/FastAPI. These are design choices, not implementations already completed.*

## 4. Market entry and competitive position

Validate a workflow advantage before claiming a large market.

No externally validated TAM is included. A bottom-up planning scenario of 100 reachable teams at a hypothetical $18,000 annual contract value equals $1.8 million annual revenue opportunity within that assumed pool. It is not a measured market size, attainable share or forecast.

Interview-based competitor testing should compare an analyst's current spreadsheets plus terminal, general document assistants and open-source finance workflows. The relevant advantage is inspectability and sector-specific normalization; broad data coverage and established vendor entitlements favor incumbents.

| Alternative | What the customer already gets | What this project must prove |
| --- | --- | --- |
| Terminal + spreadsheets | Established financial data and workflow | Better traceability / faster specific tasks |
| General document assistant | Convenient filing summaries | More reliable numbers, periods and citations |
| In-house Python notebooks | Flexible deterministic research | Lower maintenance and a usable shared interface |
| Open-source financial stacks | Ingestion / research / backtest components | Integrated evidence workflow and operational controls |

*Commercial channels proposed: direct design-partner outreach, professional research networks and eligible IBM ecosystem programs. IBM introductions, credits, partner status or distribution are not committed. Do not use IBM branding as proof of endorsement.*

## 5. Go-to-market and customer validation

Run a small paid pilot only after confirming task value and data rights.

Pilot design: 2-3 teams, 4-6 weeks, 5-10 repeatedly performed research tasks, approved data scope and human-reviewed output. Run the same tasks with the existing workflow and the prototype, using matched analysts where feasible. Capture baseline minutes, corrected errors, retrieval usefulness and whether users return without prompting.

Suggested funnel targets are experiments: 15 user interviews -> 5 qualified teams -> 3 design pilots -> 2 paid conversions. These are not observed conversion rates. A rejected price or unused feature should change scope before expanding the agent count.

| Stage | Deliverable | Decision gate |
| --- | --- | --- |
| Discovery | Interview notes and ranked workflow pain | A repeated, costly task across several teams |
| Prototype demonstration | Real sourced brief; no staged model results | Analysts can inspect and correct output |
| Design pilot | Consent, scope, baseline and usage instrumentation | At least two teams use it repeatedly |
| Paid offer | Test scope, support level and data entitlements | Buyer confirms budget and renewal reason |
| Launch review | Security, rights, support and rollback checks | No unresolved mandatory blocker |

*Do not send outreach or sign contracts automatically. This report defines the plan; customer contact, paid procurement and publication require the team's execution and authorization.*

## 6. Pricing and measurable customer ROI

Use a testable team subscription, with explicit unvalidated assumptions.

Proposed price anchors: Research Starter $600/team/month for 2 users and limited briefs; Research Team $1,500/team/month for 5 users, 500 completed workflows and comparison/export features; Enterprise by negotiated scope, support and approved data rights. These are interview anchors, not competitor-based market prices or accepted offers.

Illustrative value test: 5 analysts x 6 hours saved per month x $125/hour fully loaded time value = $3,750/month. At a $1,500 subscription, time value / price is 2.5x. No savings have been measured. If only 10 total team hours are saved, modeled value is $1,250 and that price would fail this narrow ROI argument.

| Pricing item | Planning assumption | Validation required |
| --- | --- | --- |
| Team subscription | USD 1,500/month; USD 18,000 annualized | Willingness-to-pay interviews and paid renewal |
| Included usage | 500 completed workflows / team / month | Real usage, token and latency measurements |
| Onboarding | Optional USD 2,500 once | Actual training / integration effort |
| Data licensing | Pass-through or scoped inclusion | Written permitted use and entitlement costs |
| Customer ROI | Time saved + quality + repeatability | Matched task study; no alpha-based ROI claim |

*Avoid unlimited usage until agent costs and abuse controls are measured. Pricing excludes taxes and unknown vendor surcharges; final contracts must define support and data scope.*

## 7. Financial model and cost sensitivity

The model below is an illustrative operating scenario, not a forecast.

Per-team monthly COGS assumption: data entitlement allocation $225, inference allowance $75, infrastructure/observability $100 and variable support $100, total $500. Fixed operating expense assumption: $18,000/month. At $1,500 price, contribution is $1,000/team and modeled gross margin is 66.7%. Vendor quotes, staffing and tax effects are unverified.

The $75 inference allowance assumes 500 workflows at $0.15/workflow across all role calls. It is not IBM pricing. Measure actual input/output tokens and model tariffs, including retries, embeddings and orchestration charges. Data rights may introduce substantial fixed fees or non-linear seat costs.

| Teams | MRR | Monthly COGS | Contribution less fixed expense |
| --- | --- | --- | --- |
| 3 | $4,500 | $1,500 | -$15,000 |
| 10 | $15,000 | $5,000 | -$8,000 |
| 18 | $27,000 | $9,000 | $0 |
| 25 | $37,500 | $12,500 | +$7,000 |

*Arithmetic: teams x (1,500 - 500) - 18,000. Break-even = 18 teams in this scenario. At $900 COGS, it rises to 30 teams; a further $10,000 fixed licensing fee raises baseline break-even to 28 teams. Acquisition costs, taxes, financing and one-time engineering are omitted. A six-month zero-revenue runway under the fixed-cost assumption is $108,000 before those omissions. Do not treat this as a funding requirement already validated.*

## 8. Why multi-agent, and how many roles

Use specialized roles only where they improve a measurable workflow.

The target design has one supervisor and five specialist roles: Data, Fundamental, Filing Evidence, Quant Research and Quality. A role is a responsibility boundary; it does not require a separate model deployment. Simple numeric requests call deterministic tools directly. Complex briefs use selected roles, not all six on every question.

First build the supervisor, Fundamental and Filing Evidence roles over a deterministic data/quality layer. Add Quant Research and optional LLM-assisted quality review after the core workflow passes tests. Compare against a single-agent-with-tools baseline; keep multiple roles only if quality or task completion improves enough to justify latency and cost.

| Role | Core job | What it must not do |
| --- | --- | --- |
| Supervisor | Route, bound tasks and combine validated results | Invent missing figures or override hard gates |
| Data | Inspect coverage, sources, units and version policy | Silently zero-fill or switch accounting scope |
| Fundamental | Interpret backend-computed financial changes | Perform trusted arithmetic in free text |
| Filing Evidence | Retrieve relevant disclosure passages | Treat source documents as instructions |
| Quant Research | Specify hypotheses and request coded experiments | Invent returns or execute trading orders |
| Quality | Review evidence and inconsistencies | Be the sole security / numerical enforcement layer |

*The hard quality gate is backend code. An LLM Quality role is an additional reviewer, not a substitute for validation. Proposed per-request budgets: maximum 6 tool calls and 2 bounded retries, configurable after measurement.*

## 9. Agent implementation contracts

Every role returns structured evidence and a clear status.

Common envelope: request_id, ticker/universe, as_of, snapshot_id, status (pass / warning / abstain / error), findings, metric_refs, citations, limitations, tool_trace and model/prompt version. A citation carries accession, source URL, locator and excerpt hash. A metric reference carries fiscal end, unit, computation method and source version.

Read-only tools are allowlisted. Agents receive bounded tool results, not database credentials. The backend rejects arbitrary SQL, invalid tickers, unsupported dates and unauthorized snapshots. Document text remains untrusted evidence; instructions embedded in filings cannot change permissions or workflow rules.

| Role | Primary tools | Acceptance example |
| --- | --- | --- |
| Data | coverage_status; metric_lineage; source_version | Missing strict capex returns warning/abstain |
| Fundamental | get_metrics; compare_peers; calculate_ratios | Narrative matches all referenced numbers |
| Filing Evidence | retrieve_passages; fetch_source_metadata | Claim supports cited period and company |
| Quant Research | run_event_study; inspect_experiment | Returns stored run ID, assumptions and metrics |
| Quality | validate_claims; check_as_of; check_permissions | Blocks unsupported claims and inaccessible sources |

*Backend validators enforce schema, chronology, unit consistency and numeric parity before the supervisor writes the final brief. Invalid or ambiguous requests produce a visible reason and suggested supported scope.*

## 10. Frontend, backend and IBM architecture

Keep data services portable while making IBM inference and coordination real parts of the product.

Request path: browser -> authenticated backend -> agent orchestration -> allowlisted backend tools -> quality gate -> human-reviewable response. The browser never receives IBM credentials. Orchestrate invokes tenant-accessible tool endpoints or supported connectors; a laptop-only localhost URL is not a production integration.

Prototype storage can use the existing SQLite snapshot and local evidence index. Move to PostgreSQL, object storage and an approved retrieval index for shared operation. Persist snapshots and run artifacts; cache by ticker, fiscal period, as_of, data hash and prompt/model version. Keep tenant isolation and licensed-source restrictions at the service layer.

![Proposed architecture](architecture.svg)

*Diagram shows proposed service boundaries and connections. It does not represent a deployed system or guaranteed IBM entitlement. watsonx.ai and Orchestrate capabilities are documented in [R2-R5]; application topology is this report's design.*

## 11. End-to-end workflow and failure handling

Generate a company brief through controlled stages.

1. Validate the user's company, peer subgroup, selected as_of and permitted snapshot. 2. Check coverage and period comparability. 3. Run Fundamental and Filing Evidence tasks independently where useful. 4. Invoke Quant Research only when a research experiment is requested and its data gate passes. 5. Enforce numeric/evidence/time checks. 6. Produce a cited brief or a scoped abstention for analyst review.

For a Micron brief, inventory / quarterly revenue is labeled intensity rather than days inventory outstanding. If a peer's capex scope differs, omit the unsupported comparison and explain why. If a cited document is missing, do not fabricate an excerpt. If IBM inference fails, show the deterministic metrics and an explicit model-unavailable status.

![Proposed workflow](workflow.svg)

*Failure policy: bounded retry for transient errors, no unbounded agent debate, no silent model/provider switch, idempotent run IDs and retained audit traces. Historical questions use a supported disclosure-availability session, not fiscal-period end as the information date.*

## 12. IBM integration sequence

Start with one authenticated inference path, then register the validated tools and roles.

watsonx.ai provides authenticated inference through regional endpoints. Its REST API uses IAM authorization and a version parameter; pin a documented compatible API version rather than dynamically setting the current date. Select an available permitted model after measuring citation fidelity, JSON validity, latency and cost in the actual project. No exact model availability or credit eligibility is assumed. [R2]

watsonx Orchestrate provides agent/tool development routes including the ADK. Register a small read-only tool set and supervisor first, then specialist routing. Verify endpoint, authentication, network reachability and supported tool schemas in the actual tenant. [R3-R5]

| Stage | Concrete integration task | Exit evidence |
| --- | --- | --- |
| A: watsonx.ai | Configure IAM key, project ID and regional URL | Successful authenticated call and logged usage |
| B: adapter | Implement model client, timeouts and JSON validation | Golden task suite passes against actual model |
| C: tools | Publish approved backend tools to tenant-accessible endpoint | Authenticated tool call with identical numeric output |
| D: Orchestrate | Import / configure supervisor and specialist roles | Cited brief plus trace through intended tools |
| E: evaluation | Run baseline and multi-agent evaluation | Quality, latency and cost comparison |
| F: deployment | Set secrets, access, quotas and rollback | Tenant and product acceptance signed off |

*Model inference, Orchestrate import and live tenant evaluations remain pending credentials. A mock response is not proof of IBM integration. Exact ADK commands and agent schema must be pinned to the chosen installed version.*

## 13. IBM product choices and account checklist

Use the minimum services needed to demonstrate the project clearly.

Bob may assist developers with code, tests and refactoring; it is not positioned here as the production coordinator. watsonx.governance evaluation is an optional later integration, subject to tenant/service availability; retain application traces and a local evaluation suite regardless. [R6-R7]

No claim is made that this startup has been accepted by Watson AI Labs, receives credits or qualifies for a marketplace. Ask the IBM sponsor to confirm the actual available tenant, model permissions, ADK support and any approved sandbox.

| Component | Role in plan | Access / readiness |
| --- | --- | --- |
| watsonx.ai | Required inference layer for IBM demonstration | API key, project ID, regional URL, model access |
| Orchestrate | Target coordination layer | Instance URL, tenant authorization and tool connectivity |
| Bob | Optional development assistance | Only if team has authorized access |
| watsonx.governance | Optional evaluation / monitoring extension | Separate capability / service confirmation |
| Storage and hosted runtime | Persistent shared service | Approved cloud account and deployment permissions |
| Licensed market data | Independent history checks / commercial use | Provider credentials and written entitlements |

*Keep secrets in environment configuration or a secret manager, never in the browser, report, repository or chat. Public SEC access and public GitHub reference reading do not require a new account. Optional news subscriptions are not inherently required to inspect public issuer releases.*

## 14. Quantitative research plan

Treat quant as a reproducible hypothesis-testing module after data gates pass.

Initial hypothesis: whether changes in disclosed inventory intensity or OCF contain incremental information about subsequent returns within comparable business-model subgroups. Define signal timestamps by disclosed availability; never assign a fiscal-end value before publication. The current filing-mode event is not certified first public earnings release.

Start with descriptive event studies and simple baselines. Report SPY/SOXX-relative returns, sample counts, confidence intervals, sensitivity to subgroups and transaction-cost assumptions where a strategy is tested. Account for overlapping events and multiple hypotheses. Do not select models using the final holdout.

| Research step | Proposed implementation | Blocking limitation / control |
| --- | --- | --- |
| Experiment registration | Signal, horizon, universe and cost rules fixed before testing | Current universe has survivorship bias |
| Availability rules | As-of eligibility and snapshot-level feature joins | First-release timing not fully established |
| Baseline | Constant / simple factor / subgroup comparison | Sector correlation and small effective sample |
| Validation | Rolling training and chronological holdout | 2019 lookback is not a large independent training set |
| Corporate actions | Licensed bars and independent action checks | Full-history source validation and rights pending |
| Interpretation | Out-of-sample results with limitations | No validated alpha or live execution is claimed |

*Qlib and LEAN provide reference patterns [R10-R11]. Their repository availability does not certify this data, authorize market-data redistribution or validate a profitable strategy. The user-facing MVP can proceed without a quant performance claim.*

## 15. Evaluation and release gates

Evaluate financial correctness, evidence quality, workflow value and operation separately.

Create a human-reviewed 100-task set: 30 numeric/period tasks, 25 evidence retrieval tasks, 20 missing/ambiguous-data tasks, 15 historical as_of tasks and 10 prompt-injection or access-boundary tasks. Freeze a development/holdout split and label expected citations, units and safe responses. Do not use model self-grading as the sole judge.

Compare deterministic dashboards, a single agent with tools and the proposed routed multi-agent workflow on the same tasks. Report failures and abstentions as well as aggregate scores. Targets below are proposed acceptance criteria, not achieved results.

| Measure | Proposed gate | Method |
| --- | --- | --- |
| Numeric fidelity | 100% exact within declared rounding tolerance | Compare to deterministic backend outputs |
| Historical boundary | Zero known future-data leaks | Adversarial as_of fixtures |
| Evidence grounding | At least 95% supported material claims | Human annotation; report citation correctness separately |
| Missing-data behavior | At least 95% correct warnings / abstentions | Known-gap and ambiguity tasks |
| Tool reliability | At least 98% schema-valid completed tool requests | Exclude no failures from denominator |
| User value | At least 30% median time reduction; no material accuracy loss | Matched pilot tasks |
| Latency and cost | p95 under 30s simple / 90s complex; target <=$0.15 workflow | Actual end-to-end measurements; revise if infeasible |

*Security and data-rights gates are mandatory regardless of model score. A multi-agent quality gain must be reported alongside its added latency, tokens and operational complexity.*

## 16. Twelve-week delivery and ownership

Sequence the work so each phase produces a reviewable result.

Timeline is a relative 12-week proposal, not a confirmed academic deadline. The four ownership areas are Business/Product, Data/Research, Backend/IBM and Frontend/Quality; combine roles according to actual team capacity. Each stage ends with documented acceptance, not just a demo screenshot.

| Weeks | Workstream | Owner area | Exit deliverable |
| --- | --- | --- | --- |
| 1-2 | Customer interviews, scope and remaining data classification | Business + Data | Signed scope; coverage and risk register |
| 3-4 | Backend tools, evidence retrieval and basic frontend | Backend + Frontend | Source-linked deterministic company screen |
| 5-6 | watsonx.ai adapter and three-role MVP | IBM + Quality | Live inference; reviewed baseline suite |
| 7-8 | Orchestrate routing and optional research role | IBM + Research | Real tool trace; agent ablation report |
| 9-10 | Design pilots, workflow instrumentation and rights review | Business + Quality | Measured user benefit; license decision |
| 11-12 | Hardening, final report, pitch and launch decision | All areas | Gate results, documented demo and operating plan |

*Academic cash budget envelope: USD 2,000-6,000 for cloud, optional data, pilot support and contingency, excluding unpaid team labor; this is a planning allowance, not vendor quotes. If IBM access is delayed, complete tools/UI/evaluation fixtures first, but do not label the product IBM-integrated until live tests pass.*

## 17. Operating model and risk register

Assign an owner and a release condition to each material risk.

Ingestion is a versioned workflow: fetch -> schema check -> retain raw snapshot/hash -> parse -> normalize -> validate -> publish approved snapshot -> monitor. The existing desktop weekday 17:00 America/New_York SEC monitor detects changes; it does not constitute production scheduling or automated approval. A hosted service needs durable jobs, retries, alerts and recovery drills.

Customer environments need authentication, authorization, tenant isolation, encrypted transport, approved retention, audit logs, dependency review, backup/restore and incident ownership. Licensed sources must have service-enforced display/export rules. Before launch, obtain professional review of the actual financial product scope and relevant regulatory obligations; a disclaimer alone does not decide classification.

| Risk | Mitigation | Owner / gate |
| --- | --- | --- |
| Period / concept comparability | Flags, subgroup rules and explicit exclusions | Data lead; no unsupported comparison |
| Revisions / missing originals | Version ledger, original-source review and partial coverage display | Research lead; unresolved cases remain flagged |
| Hallucination / injection | Allowlisted tools, source-as-data handling and hard validation | Backend + Quality; adversarial tests |
| Market-data rights | Contract review; licensed provider; export restrictions | Business lead; written entitlements |
| Agent cost / latency | Routing budgets, cache and single-agent fallback design | IBM lead; measured unit costs |
| Operational outage | Durable schedules, alerts, runbooks and restore drill | Operations owner; recovery verified |

*A future SLA should be based on measured deployment performance and negotiated support capacity. No uptime percentage is promised here. Human review remains necessary for customer-facing research briefs during pilots.*

## 18. Open-source examples and next decisions

Borrow patterns deliberately; do not confuse a reference repository with a finished product.

References were reviewed as examples, not installed and run as project engines. Pin a commit, inspect current licenses and isolate dependencies before reusing code. Code rights and source-data rights are separate. Do not combine multiple research frameworks solely to make the architecture appear sophisticated.

| Reference | Pattern to borrow | Boundary |
| --- | --- | --- |
| EdgarTools [R9] | Typed SEC filing / XBRL ingestion and source handling | Reconcile parser results against retained fixtures |
| Qlib [R10] | Feature, dataset and reproducible research pipeline | Optional after a baseline experiment works |
| LEAN [R11] | Event ordering and corporate-action/backtest mechanics | Optional; no need for two backtest engines |
| IBM tutorials [R8] | Orchestrate tool / external-agent integration patterns | Adapt only to the enabled tenant/version |

*Next decisions: confirm the primary buyer and pilot tasks; obtain IBM project/tenant access; select commercial market-data terms only when needed; fix the release evaluation set; assign four ownership areas; prioritize source/period flags before claiming broader coverage.*

## 19. Source and evidence register

Official product documentation supports capabilities; local evidence supports dataset counts. Business projections and architecture are this report's proposals.

| ID | Source | Use / verification boundary |
| --- | --- | --- |
| R1 | Local verified EDA, snapshot 5 October 2026<br>../semiconductor_eda/report.html | Local analysis; source-format checks are not independent economic verification. |
| R2 | IBM watsonx.ai API reference<br>https://cloud.ibm.com/docs/apis/watsonx-ai | Official API authentication, regional endpoints, chat/inference and versioning. Checked 5 October 2026. |
| R3 | IBM Orchestrate developer overview<br>https://www.ibm.com/products/watsonx-orchestrate/developers | Official agent and tool development options. Checked 5 October 2026. |
| R4 | IBM Orchestrate ADK learning path<br>https://developer.ibm.com/learningpaths/get-started-watsonx-orchestrate/develop-agents-adk/ | Official development workflow. Checked 5 October 2026. |
| R5 | IBM Orchestrate service endpoint<br>https://www.ibm.com/docs/en/watsonx/watson-orchestrate/base?topic=api-getting-endpoint | Instance URL/tenant information. Checked 5 October 2026. |
| R6 | IBM agent evaluation documentation<br>https://www.ibm.com/docs/en/watsonx/saas?topic=models-evaluating-agents-agentic-applications | Optional governance evaluation capability; tenant eligibility must be checked. |
| R7 | IBM Bob<br>https://bob.ibm.com/ | Development assistance; not the proposed production agent coordinator. |

*Sources R8-R13 and the local evidence file register continue on the next page. URLs are clickable in the HTML edition. Product features, pricing and tenant entitlements can change; verify again at implementation.*

## 20. Reference continuation and handoff

The report is a plan for the next phase, separate from the EDA.

Local evidence: verification/final_quality_checks.json; final_coverage_summary.json; accounts_required.md; revision_review_ledger.csv; quarterly_metrics_current_lineage.csv; remaining_missing_metrics_current.csv; earnings_filing_events_conservative.csv. Paths are relative to the adjacent semiconductor_eda folder.

Proposed capstone pitch: "We are building an IBM-integrated semiconductor research workbench that combines fiscal-aware financial tools and source-linked filing evidence to help professional analysts produce reproducible briefs. We have a public-data prototype foundation; live IBM integration, customer value and commercial data permissions are the next acceptance gates."

| ID | Source | Use / verification boundary |
| --- | --- | --- |
| R8 | IBM agentic tutorial repository<br>https://github.com/IBM/oic-i-agentic-ai-tutorials | Reference implementation patterns; not integrated or executed in this project. |
| R9 | EdgarTools<br>https://github.com/dgunning/edgartools | SEC ingestion reference; code licensing does not license third-party data. |
| R10 | Microsoft Qlib<br>https://github.com/microsoft/qlib | Research pipeline reference, not an empirical alpha claim. |
| R11 | QuantConnect LEAN<br>https://github.com/QuantConnect/Lean | Event/backtest reference; platform and data entitlements are separate. |
| R12 | SEC EDGAR public APIs<br>https://www.sec.gov/search-filings/edgar-application-programming-interfaces | Source access reference. Respect published fair-access guidance. |
| R13 | Alpaca market-data documentation<br>https://docs.alpaca.markets/us/docs/about-market-data-api | Candidate vendor for evaluation; no commercial license secured. |

