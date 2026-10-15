import pathlib,json,pandas as pd,html,zipfile,hashlib
P=pathlib.Path(__file__).resolve().parent;S=P/'supplement';s=json.loads((S/'enrichment_summary.json').read_text());missing=pd.read_csv(P/'remaining_missing_metrics.csv');fix=pd.read_csv(S/'revenue_alias_repairs.csv');spot=pd.read_csv(S/'statement_spotchecks.csv')
gates=[('Raw provenance','PASS','SEC accession lineage and file snapshots retained.'),('Observed filing denominator','PARTIAL','650 periods from downloaded original filings; full independent fiscal calendar not audited.'),('Metric semantic consistency','PARTIAL','Alternative concepts isolated; capex and continuing-operations mappings not certified.'),('Original statement validation','PARTIAL','3 Micron annual values matched; sample is insufficient for quarter-panel certification.'),('Historical point-in-time correctness','PARTIAL','Filing timestamps retained; mixed-filings Q4 and comparative revisions remain provisional.'),('Narrative corpus and citations','FAIL','Web read can verify a statement; bulk persisted narrative corpus still absent.'),('Price basic hygiene','PARTIAL','Null bar/current date excluded; independent adjusted-price and corporate-action reconciliation incomplete.'),('Price commercial rights','UNVERIFIED','Yahoo download availability does not establish commercial rights.'),('Earnings event timing','FAIL','First public earnings-release timestamps not built.'),('Universe and corporate lineage','PARTIAL','Current-company bias, IPOs, spinoffs and Marvell predecessor history unresolved.'),('Reproducible research outputs','PASS','Scripts, CSVs, SQLite and audit history retained.'),('Production operations and security','NOT_IMPLEMENTED','Refresh monitoring, access controls, incident process and operational SLA not implemented.')]
pd.DataFrame(gates,columns=['gate','status','evidence']).to_csv(P/'commercial_readiness.csv',index=False)
text=f'''# Updated Semiconductor EDA — Enrichment and Commercial Readiness

Assessment date: October 5, 2026. Verdict: suitable for a supervised capstone / research prototype; NOT commercial production-ready, and not validated for trading decisions. These are engineering readiness criteria, not an external certification.

## What was actually added

- Two NVIDIA Q4 revenues recovered: FY period ending 2021-01-31: USD 5.003 billion; ending 2022-01-30: USD 7.643 billion. Annual value minus previous year-to-date uses different standard revenue tags; both accessions and tags are retained. These are provisional semantic repairs, not independently statement-certified Q4 values.
- 283 raw alternative-concept records added for continuing/discontinued cash flows and other cost/expense concepts. They are NOT substituted into totals because scope differs.
- Three Micron FY2025 annual source spot-checks matched the official statement: revenue USD 37.378 billion, gross profit USD 14.873 billion, operating income USD 9.770 billion. Official source: https://www.sec.gov/Archives/edgar/data/723125/000072312525000028/mu-20250828.htm . USD-million statement units were converted to USD. This does not validate all quarters or companies.
- Existing enriched values and repair lineage written to SQLite, alongside original tables. Original CSVs retained; enriched files have explicit names.

## Corrected completeness denominator

Observed core eligible original filing-period pairs: 650. Four-metric complete records before repair: 603/650 = {603/650:.2%}. After repair: 605/650 = {605/650:.2%}. Earlier 603/645 used successfully extracted panel rows and excluded five filing periods; its 93.5% was not complete coverage versus downloaded filings. This update supersedes that headline.

147 missing cells remain across revenue, inventory, operating income, operating cash flow and strict PP&E capex. Count includes mapping gaps; it is not proof that issuers did not disclose them. Full expected calendars independent of fetched filings remain unverified.

## Price correction

The flagged QRVO 2026-10-05 bar contains null prices; it is an incomplete current-day source record, not evidence of a historical mispriced trade. It is quarantined. The other 28 current-day bars are also excluded, conservatively avoiding assumptions about market close. Screened dataset: 47,467 bars. Quality status is research-only: dividend/split adjustment checks and independent vendor comparison remain open. No interpolation is used.

## Commercial readiness gates

|Gate|Status|Evidence|
|---|---|---|
'''+''.join('|'+ '|'.join(g)+'|\n' for g in gates)+'''
## Remediation priorities

1. Original filing XBRL/issuer statements: reconcile quarter values, custom tags and prior-period revisions. Store evidence location and signoff; contact identity must be configured legitimately before SEC automated retrieval. Do not manufacture contact details or bypass access restrictions.
2. Source missing periods from annual quarterly footnotes or original 10-Q statements, distinguishing absent source, tag changes, acquisition/spinoff and accounting scope. Keep incomparable concepts separate.
3. Acquire an authorized historical price source; test account feed permissions, dates, split/dividend treatment and benchmark returns. Confirm commercial use rights explicitly.
4. Build earnings-release timestamps using 8-K Item 2.02/exhibits and issuer news. Keep filing-event studies distinct from earnings-event studies.
5. Audit fiscal calendar and corporate continuity before broad event studies. Add source refresh snapshots and operational monitoring before deploying.

## Which files to use

Current working financial data: company_quarter_panel_enriched.csv and quarterly_metrics_enriched_provisional.csv. Current screened prices: daily_prices_screened_research_only.csv. Updated coverage denominator: filing_denominator_coverage.csv. Missing cells: remaining_missing_metrics.csv. Readiness: commercial_readiness.csv. Original baseline remains below for audit history and is explicitly superseded where noted.
'''
(P/'enrichment_and_readiness.md').write_text(text)
base=(P/'report.md').read_text();marker='\n\n# ORIGINAL BASELINE ANALYSIS — retained for audit history\n\n'
if marker in base:base=base.split(marker,1)[1]
combined=text+marker+base;(P/'report.md').write_text(combined)
panel=pd.read_csv(P/'company_quarter_panel_enriched.csv');summary=panel.groupby('ticker').agg(periods=('end','size'),latest_end=('end','max'));missing_summary=missing.groupby(['ticker','metric']).size().unstack(fill_value=0)
figs=''.join('<img style="max-width:100%" src="'+n+'">' for n in ['coverage.png','operating_margin.png','inventory_to_quarter_revenue.png'])
(P/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Updated Semiconductor EDA</title><style>body{font:16px system-ui;max-width:1200px;margin:35px auto;padding:24px}pre{white-space:pre-wrap;line-height:1.6}table{border-collapse:collapse;font-size:13px}th,td{padding:7px;border:1px solid #ddd}.warn{background:#fff0cf;padding:18px}</style><h1>Updated Semiconductor EDA & Commercial Readiness</h1><p class="warn">605 / 650 observed core filing periods have four metrics. Research prototype: commercial production gates remain open.</p><h2>Enrichment, corrections and readiness assessment</h2><pre>'+html.escape(text)+'</pre><h2>Remaining missing metric cells</h2>'+missing_summary.to_html()+'<h2>Recovered NVIDIA quarters</h2>'+fix.to_html(index=False)+'<h2>Annual source checks</h2>'+spot.to_html(index=False)+'<h2>Baseline charts — before supplemental repairs</h2>'+figs+'<h2>Original baseline analysis — audit history</h2><pre>'+html.escape(base)+'</pre>')
# Archive code/data snapshots together; skip bytecode caches.
manifest=[]
for folder in [P,P.parent/'semiconductor_data_audit']:
 for f in folder.rglob('*'):
  if f.is_file() and '__pycache__' not in str(f):manifest.append({'path':str(f.relative_to(P.parent)),'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
(S/'updated_file_manifest.json').write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(P.parent/'Semiconductor_EDA_Package.zip','w',zipfile.ZIP_DEFLATED) as z:
 for folder in [P,P.parent/'semiconductor_data_audit']:
  for f in folder.rglob('*'):
   if f.is_file() and '__pycache__' not in str(f):z.write(f,f.relative_to(P.parent))
print('Updated report, readiness gates and package created.')
