# Updated Semiconductor EDA — Enrichment and Commercial Readiness

Assessment date: October 5, 2026. Verdict: suitable for a supervised capstone / research prototype; NOT commercial production-ready, and not validated for trading decisions. These are engineering readiness criteria, not an external certification.

## What was actually added

- Two NVIDIA Q4 revenues recovered: FY period ending 2021-01-31: USD 5.003 billion; ending 2022-01-30: USD 7.643 billion. Annual value minus previous year-to-date uses different standard revenue tags; both accessions and tags are retained. These are provisional semantic repairs, not independently statement-certified Q4 values.
- 283 raw alternative-concept records added for continuing/discontinued cash flows and other cost/expense concepts. They are NOT substituted into totals because scope differs.
- Three Micron FY2025 annual source spot-checks matched the official statement: revenue USD 37.378 billion, gross profit USD 14.873 billion, operating income USD 9.770 billion. Official source: https://www.sec.gov/Archives/edgar/data/723125/000072312525000028/mu-20250828.htm . USD-million statement units were converted to USD. This does not validate all quarters or companies.
- Existing enriched values and repair lineage written to SQLite, alongside original tables. Original CSVs retained; enriched files have explicit names.

## Corrected completeness denominator

Observed core eligible original filing-period pairs: 650. Four-metric complete records before repair: 603/650 = 92.77%. After repair: 605/650 = 93.08%. Earlier 603/645 used successfully extracted panel rows and excluded five filing periods; its 93.5% was not complete coverage versus downloaded filings. This update supersedes that headline.

147 missing cells remain across revenue, inventory, operating income, operating cash flow and strict PP&E capex. Count includes mapping gaps; it is not proof that issuers did not disclose them. Full expected calendars independent of fetched filings remain unverified.

## Price correction

The flagged QRVO 2026-10-05 bar contains null prices; it is an incomplete current-day source record, not evidence of a historical mispriced trade. It is quarantined. The other 28 current-day bars are also excluded, conservatively avoiding assumptions about market close. Screened dataset: 47,467 bars. Quality status is research-only: dividend/split adjustment checks and independent vendor comparison remain open. No interpolation is used.

## Commercial readiness gates

|Gate|Status|Evidence|
|---|---|---|
|Raw provenance|PASS|SEC accession lineage and file snapshots retained.|
|Observed filing denominator|PARTIAL|650 periods from downloaded original filings; full independent fiscal calendar not audited.|
|Metric semantic consistency|PARTIAL|Alternative concepts isolated; capex and continuing-operations mappings not certified.|
|Original statement validation|PARTIAL|3 Micron annual values matched; sample is insufficient for quarter-panel certification.|
|Historical point-in-time correctness|PARTIAL|Filing timestamps retained; mixed-filings Q4 and comparative revisions remain provisional.|
|Narrative corpus and citations|FAIL|Web read can verify a statement; bulk persisted narrative corpus still absent.|
|Price basic hygiene|PARTIAL|Null bar/current date excluded; independent adjusted-price and corporate-action reconciliation incomplete.|
|Price commercial rights|UNVERIFIED|Yahoo download availability does not establish commercial rights.|
|Earnings event timing|FAIL|First public earnings-release timestamps not built.|
|Universe and corporate lineage|PARTIAL|Current-company bias, IPOs, spinoffs and Marvell predecessor history unresolved.|
|Reproducible research outputs|PASS|Scripts, CSVs, SQLite and audit history retained.|
|Production operations and security|NOT_IMPLEMENTED|Refresh monitoring, access controls, incident process and operational SLA not implemented.|

## Remediation priorities

1. Original filing XBRL/issuer statements: reconcile quarter values, custom tags and prior-period revisions. Store evidence location and signoff; contact identity must be configured legitimately before SEC automated retrieval. Do not manufacture contact details or bypass access restrictions.
2. Source missing periods from annual quarterly footnotes or original 10-Q statements, distinguishing absent source, tag changes, acquisition/spinoff and accounting scope. Keep incomparable concepts separate.
3. Acquire an authorized historical price source; test account feed permissions, dates, split/dividend treatment and benchmark returns. Confirm commercial use rights explicitly.
4. Build earnings-release timestamps using 8-K Item 2.02/exhibits and issuer news. Keep filing-event studies distinct from earnings-event studies.
5. Audit fiscal calendar and corporate continuity before broad event studies. Add source refresh snapshots and operational monitoring before deploying.

## Which files to use

Current working financial data: company_quarter_panel_enriched.csv and quarterly_metrics_enriched_provisional.csv. Current screened prices: daily_prices_screened_research_only.csv. Updated coverage denominator: filing_denominator_coverage.csv. Missing cells: remaining_missing_metrics.csv. Readiness: commercial_readiness.csv. Original baseline remains below for audit history and is explicitly superseded where noted.
