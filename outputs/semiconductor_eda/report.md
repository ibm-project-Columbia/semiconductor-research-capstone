# Semiconductor Financial Data EDA and IBM Integration — Verified Scope

Snapshot: 5 October 2026

## Decision and supported product scope

This dataset supports a bounded research prototype: a US-listed semiconductor financial-disclosure workbench with memory-sector emphasis, reproducible fiscal-quarter screening and source-linked explanations. It is not certified production data or a validated profitable trading strategy. The common screen uses revenue, inventory, GAAP operating income and total operating cash flow. Strict PP&E-only capex is an optional, explicitly incomplete field. Commercial launch remains blocked by market-data rights, authenticated IBM integration tests and operational/data validation described below.

## 1. Data population, time range and geography

Snapshot cutoff: 5 October 2026. Financial observations: 2020-01-26–2026-08-02; 25 US-listed, US-GAAP core issuers and 650 observed original filing periods. 2019 historical facts support cumulative differences and year-on-year comparisons. GFS IFRS and newly listed SNDK are separate cases, not silently pooled into the core. Listing geography is the United States; issuer revenues and operations are global. This is a current-company universe, not a survivorship-free historical investable universe. Fiscal years differ; dates must not be treated as identical calendar quarters. Daily prices cover 29 securities including SPY and SOXX; exclude the snapshot-day incomplete bar. Availability is measured against retrieved original 10-K/10-Q filings, not an independently purchased complete historical calendar.

```csv
ticker,observed_filing_periods,revenue_available,inventory_available,operating_income_available,operating_cash_flow_available,capex_strict_available
ACLS,26,26,26,26,26,26
ADI,27,27,27,27,27,27
AMAT,27,27,27,27,27,27
AMD,26,26,26,26,26,26
AMKR,26,26,26,26,26,26
AVGO,27,27,27,27,27,27
COHU,26,26,26,26,26,26
CRUS,26,26,26,26,26,26
INTC,26,26,26,26,26,26
KLAC,26,26,26,26,26,26
LRCX,26,26,26,26,26,0
MCHP,26,26,26,26,26,26
MPWR,26,26,26,26,26,26
MRVL,22,22,22,22,22,22
MU,26,26,26,26,26,26
NVDA,27,27,27,27,27,2
ON,26,26,26,26,26,26
ONTO,26,26,26,26,26,26
QCOM,26,26,26,26,26,0
QRVO,26,26,26,26,26,26
SLAB,26,26,26,26,26,26
SWKS,26,26,26,26,26,25
SYNA,26,26,26,26,26,26
TER,26,26,26,26,26,26
TXN,26,26,26,26,26,26
```

## 2. What was repaired

The prior report had 147 missing core-field cells. Current four-field availability is 650/650; five-field availability is 572/650. The 78 remaining cells are strict capex only: LRCX 26, NVDA 25, QCOM 26 and SWKS 1. Repairs include KLA operating-profit reconstruction, cash-flow component matching, original-report extraction for AMKR/QRVO latest quarters, SLAB annual totals and flagged early SYNA fiscal-context bridges. Missingness reduction is not equivalent to full semantic certification. Productive-asset spending remains a separate proxy; absent strict capex is never zero-filled.

```csv
ticker,metric,missing_cells
LRCX,capex_strict,26
NVDA,capex_strict,25
QCOM,capex_strict,26
SWKS,capex_strict,1
```

## 3. Source acquisition and original-document corpus

Refreshed all 27 SEC Company Facts endpoints successfully; their contents matched the previous snapshot. Retained 284,462 fact-version records. Downloaded 506 unique financial documents with URLs and SHA-256 hashes, including issuer-hosted primary documents and publicly available SEC mirrors. A bulk mirror check succeeded for 503 of 692 indexed filings; 189 returned HTTP 404 and remain unavailable from that route. The exact per-company document inventory and failures are retained. Extracted 21,691 retrievable text chunks with document locators. PDF page locators and HTML character locators identify source fragments; HTML character offsets are not SEC paragraph IDs. Document availability does not prove completeness of every required original accounting table. Mirror redistribution rights are unverified.

```csv
ticker,downloaded_documents
ACLS,20
ADI,19
AMAT,19
AMD,20
AMKR,19
AVGO,19
COHU,19
CRUS,19
GFS,5
INTC,19
KLAC,27
LRCX,20
MCHP,19
MPWR,19
MRVL,19
MU,18
NVDA,21
ON,19
ONTO,19
QCOM,19
QRVO,19
SLAB,19
SNDK,8
SWKS,24
SYNA,20
TER,19
TXN,19
```

## 4. Financial validation and point-in-time limits

Compared 172,567 aligned inline-XBRL/SEC fact contexts; 172,567 passed numeric tolerances and 0 exceptions are retained for review. Comparisons are between formats of the same underlying disclosure, not independent economic audits. All 14 manually added current/direct or cumulative components also match downloaded inline-XBRL values; prior-component and accounting-scope evidence remains separate. Monetary tolerances respect XBRL rounding, with a $1,000 floor; passing does not verify every displayed sign or accounting scope. KLA reconciled 89/89 statement-period identities against pretax income. All 1,524 automated cumulative differences pass arithmetic checks; same-document and cross-document differences remain identifiable. There are 28 flagged fiscal-context mapping rows, 12 concept bridges and 0 prior-disclosure metadata checks not established by the retrieved filing index. 99 broader differing-value contexts are revision candidates; a narrower core-tag ledger has 69 contexts (67 changes above $1,000 and two rounding candidates), not automatically proven restatements. No blanket claim of fully point-in-time-certified backtests is made.

```csv
check,value
core_periods,650
duplicate_company_periods,0
negative_revenues,0
negative_inventories,0
future_filing_rows,0
crosscheck_rows,172567
crosscheck_passes,172567
crosscheck_exceptions,0
provisional_period_mapping_rows,28
concept_alias_bridge_rows,12
quarter_difference_checks,1524
arithmetic_failures,0
prior_filing_metadata_not_validated_rows,0
public_document_files,506
document_bytes,1064244024
indexed_mirror_unavailable,189
narrative_chunks,21691
revision_candidate_contexts,99
price_rows,47467
event_rows,690
```

## 5. Market-data and corporate-action validation

Screened 47,467 daily bars. Dividend-adjustment-factor reconstruction passed for all 29 securities at a 10 bp relative-error threshold; this is a same-source consistency test. Seven observed splits were matched to issuer or exchange announcements. An official iShares SOXX holdings file dated 2 October 2026 supplied a one-date crosscheck: 16 overlapping holdings matched within one cent. This strengthens a limited latest-date test and does not establish full-history independent-vendor agreement or permission to redistribute prices. Future announced actions beyond the cutoff are not applied. Adjusted-price assumptions, settlement/trading calendars and all individual dividends still need contractual-grade validation before a trading product.

```csv
ticker,bars,max_factor_relative_error,median_factor_relative_error,factor_error_over_10bp,comparison_scope,extreme_close_returns_over_50pct
ACLS,1697,0.0,0.0,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
ADI,1697,5.165809637830421e-07,6.768948290769572e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
AMAT,1697,3.7874873970444867e-07,6.414228903572905e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
AMD,1697,0.0,0.0,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
AMKR,1697,4.52796226624308e-07,8.445333976592195e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
AVGO,1697,4.037406247103803e-07,5.970432415125515e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
COHU,1697,4.574804346457739e-08,0.0,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
CRUS,1697,0.0,0.0,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
GFS,1237,1.194601663145889e-07,3.094466038966459e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
INTC,1697,3.013083358371915e-07,2.8247270966730298e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
KLAC,1697,4.589068183236123e-07,5.97370671817643e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
LRCX,1697,4.30743553048174e-07,6.024216370192903e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
MCHP,1697,3.8442836403085323e-07,6.03372731777796e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
MPWR,1697,4.3084184442321316e-07,7.432942839002976e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
MRVL,1697,4.100807835527576e-07,8.247644633918584e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
MU,1697,4.848251411448956e-07,6.43684959777957e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
NVDA,1697,3.897187663692847e-07,5.5272317833754414e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
ON,1697,0.0,0.0,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
ONTO,1697,0.0,0.0,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
QCOM,1697,4.1258778737951474e-07,5.7174340817311986e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
QRVO,1697,0.0,0.0,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
SLAB,1697,0.0,0.0,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
SNDK,411,0.0,0.0,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
SOXX,1697,4.980156621536835e-07,5.733132901752924e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
SPY,1697,4.491931608896494e-07,5.786072843072532e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
SWKS,1697,5.258323652057584e-07,7.401557011732508e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
SYNA,1697,0.0,0.0,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
TER,1697,3.775666136407452e-07,5.539683112232297e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
TXN,1697,4.244199249825442e-07,6.20135482964912e-08,0,internal_source_dividend_consistency_not_independent_vendor_verification,0
```

## 6. Event timing, narrative retrieval and monitoring

Retained 690 SEC 8-K Item 2.02 filing-event candidates. SEC acceptance timestamps are not necessarily the earliest public earnings announcement. The implemented filing-mode event definition waits until the next observed benchmark trading session, conservatively avoiding same-session exposure. First-release event studies must inspect issuer press releases or an authorized event feed separately. A complete-period calendar screen found no gaps above 120 days in the retrieved core original-filing series; it cannot establish an independent vendor calendar. Public narrative extraction is implemented and source-linked, but missing originals, table semantics, OCR quality and retrieval relevance remain measurable limitations. A local weekday 17:00 desktop heartbeat is enabled to run the 27-issuer SEC snapshot monitor and alert only on changes/failures. Latest run: zero changes, zero failures. It does not update prices or certify new data automatically, and it is not a production SLA.

## 7. Current descriptive EDA

The table below reports fiscal-period medians, not predictive coefficients. Inventory divided by quarterly revenue is an intensity ratio, not days inventory outstanding. Negative operating income or cash flow may be genuine observations. Cross-company comparisons must account for fabless, IDM, equipment and packaging business models. The selected-company time series is exploratory; no alpha, causal inventory effect or out-of-sample trading performance is claimed. New current-panel charts replace the earlier incomplete-panel conclusions.

```csv
ticker,quarters,first_period,last_period,median_revenue_usd,median_operating_margin,median_ocf_to_revenue,median_inventory_to_quarter_revenue
ACLS,26,2020-03-31,2026-06-30,214393000.0,0.1925140282202042,0.16175196696690897,1.138777842499614
ADI,27,2020-02-01,2026-08-01,2640068000.0,0.2878330046094595,0.3988063847451166,0.5051092116594594
AMAT,27,2020-01-26,2026-07-26,6646000000.0,0.2923282386110699,0.2404449515116942,0.8327645051194539
AMD,26,2020-03-28,2026-06-27,5699500000.0,0.1072681944116334,0.16374487971296559,0.7197324880237312
AMKR,26,2020-03-31,2026-06-30,1554104000.0,0.0910093431913733,0.13742370972446533,0.26058163918977095
AVGO,27,2020-02-02,2026-08-02,8915000000.0,0.3884964009597441,0.4729346013431288,0.1611471491976784
COHU,26,2020-03-28,2026-06-27,149824500.0,0.00219682316436835,0.10254567710451615,0.9832423558756973
CRUS,26,2020-03-28,2026-06-27,454123000.0,0.20190069184506676,0.18266028556543765,0.5311898296893443
INTC,26,2020-03-28,2026-06-27,14790500000.0,0.0356541350267837,0.2912687896851435,0.8232049477341121
KLAC,26,2020-03-31,2026-06-30,2459667000.0,0.3857410969184982,0.34876216272905397,0.9928367574692871
LRCX,26,2020-03-29,2026-06-28,4156577500.0,0.3077368677424943,0.2750371930890786,0.8443336278792933
MCHP,26,2020-03-31,2026-06-30,1409600000.0,0.20057164143658002,0.3344232608723019,0.587160301245526
MPWR,26,2020-03-31,2026-06-30,458948500.0,0.2545733149712198,0.3106780803768109,0.7704195639823355
MRVL,22,2021-05-01,2026-08-01,1436700000.0,0.0211010280530346,0.23540419490997894,0.5906811914846446
MU,26,2020-02-27,2026-05-28,7116500000.0,0.2082767471949944,0.4417324991974677,0.9751400557324248
NVDA,27,2020-01-26,2026-07-26,8288000000.0,0.3885908674604213,0.4053285049146404,0.3200907087692274
ON,26,2020-04-03,2026-07-03,1728850000.0,0.208749632076913,0.26209330009452125,0.9761247902260697
ONTO,26,2020-03-28,2026-06-30,227245000.0,0.16324929672959076,0.21534700018215486,1.1877463706989153
QCOM,26,2020-03-29,2026-06-28,9699000000.0,0.269403107901544,0.2871025874649282,0.5604111299320842
QRVO,26,2020-03-28,2026-06-27,1014158500.0,0.12052146798036964,0.23227960861654073,0.6808823002457477
SLAB,26,2020-04-04,2026-07-04,208443000.0,-0.0014864948136002,0.0553139578138092,0.4091700172177104
SWKS,26,2020-03-27,2026-07-03,1085700000.0,0.2151736090715582,0.31254766832755815,0.7850631460515018
SYNA,26,2020-03-28,2026-06-27,305250000.0,-0.01244875551776075,0.1918601990254831,0.4566667871274605
TER,26,2020-03-29,2026-06-28,757169000.0,0.26526175650119577,0.249175814012623,0.3636706500313547
TXN,26,2020-03-31,2026-06-30,4435500000.0,0.41950548262626824,0.43422048532754176,0.7869267453878535
```

## 8. Commercial readiness evaluation

Ready: cached structured data, four-field availability within the observed-filing denominator, source/version lineage, arithmetic checks, document hashes, public-source narrative corpus, conservative filing-event definition and local change detection. Conditional: fiscal-context/concept comparability, incomplete original-document coverage, precise restatement decisions and individual event-first-release audit. Blocked for commercial launch: permitted independent market data, redistribution/caching rights, real IBM tenant/model/tool tests, production authentication, persistent runtime controls and out-of-sample product acceptance. An enterprise research workflow is feasible; calling this already commercial-grade data would exceed the evidence. A narrow internal prototype can proceed with clear flags and optional capex exclusions.

## 9. IBM integration plan and agent boundaries

Expose deterministic backend tools over the current SQLite/CSV snapshot: get_company_metrics(ticker, as_of), compare_peers(metric, as_of), retrieve_filing_evidence(ticker, period, query), validate_source_quality(ticker, period), and describe_filing_event(accession). A Data agent checks provenance and refuses unsupported substitutions; a Fundamental agent explains validated financial metrics; a Filing agent retrieves cited text; a Research agent proposes testable hypotheses; a Quality agent blocks claims when source or timing flags are unresolved. Financial calculations and backtests run in code, not LLM arithmetic. watsonx.ai supplies authenticated model inference; Orchestrate registers and routes tool calls when its tenant is available. The frontend must show fiscal dates, data cutoff, source citations and uncertainty. First integration acceptance requires schema-valid tool outputs, source-grounded answers, refusal of missing/unavailable fields, deterministic numeric parity, no future-data access, timeout handling, token/cost logs and a human-reviewed evaluation set. IBM live integration has not been executed without credentials. Reference architectures: EdgarTools for SEC extraction, Qlib for research pipelines and LEAN for event/corporate-action mechanics; their public examples were inspected, not deployed or validated here.

## 10. Account-dependent work

# Account-dependent work — credentials are not collected in this report

## Required to connect the IBM product

1. **IBM watsonx.ai**: IBM Cloud account, authorized API key, project ID, regional service URL and model access. Needed for authenticated inference and live agent evaluation. Local data validation does not require this account. [IBM authentication](https://www.ibm.com/docs/en/watsonx/saas?topic=resources-credentials-programmatic-access), [API reference](https://cloud.ibm.com/docs/apis/watsonx-ai).
2. **IBM watsonx Orchestrate**, if used for agent coordination: an enabled instance, service instance URL and permitted API credentials. Needed to deploy and test tools/agents in the actual tenant. [Endpoint documentation](https://www.ibm.com/docs/en/watsonx/watson-orchestrate/base?topic=api-getting-endpoint).

## Required before commercial market-data use

3. **A licensed market-data provider** with historical adjusted/unadjusted bars and corporate actions, an account/API key and contractual permissions for the intended application. Needed for a second full-history validation source and permitted commercial display/redistribution. A free developer tier or successful public download does not establish these rights. Request written confirmation of derived-data, caching, display, redistribution and exchange entitlements. Alpaca is an evaluation candidate, not an already licensed vendor. [Market-data documentation](https://docs.alpaca.markets/us/docs/about-market-data-api).

## Optional, depending on scope

4. Institutional news/event feed account for comprehensive first-public-release timing at scale. Public issuer press releases remain an alternative; an account is **not inherently required** to inspect them. Until first-release timing is established, the supported event definition is conservative SEC filing availability.
5. Cloud deployment account only if persistent hosted operation is needed. The installed desktop heartbeat is local monitoring and does not establish a production SLA.

SEC public APIs, issuer financial reports, the current local EDA and public GitHub examples do not require new accounts. Never paste API secrets into chat, source files or a data package. Configure them privately through environment variables or an approved secret store.

# Public verification limitations — these are NOT account requirements

- Original-document downloads did not cover every indexed filing; HTTP failures are logged.
- Strict PP&E-only capital expenditure remains distinct from spending on productive assets or other asset classes; do not impute zeros or rename a broader concept.
- Early SYNA calendar-context bridges and cross-document concept bridges retain review flags. Arithmetic checks do not prove accounting comparability.
- Differences between historical fact versions are revision candidates, not automatically certified restatements.
- First SEC acceptance is not necessarily first public earnings release. Current filing-mode events use the next observed trading session conservatively.
- Source-format agreement uses the same underlying issuer disclosure. It is not independent economic verification.
- Publicly reachable document mirrors and market data have not been certified for commercial redistribution.


## 11. Reproduction and evidence files

Use the project virtual environment and run verification/run_cached_pipeline.py to rebuild from retained sources. It parses cached documents, rebuilds financials, reapplies source-backed repairs and regenerates this report. Acquisition, price validation, event timing and monitoring are separate scripts to avoid silently changing the snapshot. Evidence tables include source_crosscheck_exceptions.csv, document_integrity_checks.csv, all_quarter_difference_checks.csv, remaining_missing_metrics_current.csv, revision_candidates_full.csv and accounts_required.md. The compact review package excludes bulky raw financial documents and unlicensed price files; those remain locally available for audit. A manifest states omissions. No paid API, real IBM inference or complete strategy backtest has been simulated as completed.

