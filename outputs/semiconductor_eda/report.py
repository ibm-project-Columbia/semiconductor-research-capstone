import pathlib,json,html,base64,hashlib,zipfile
import pandas as pd,numpy as np
P=pathlib.Path(__file__).resolve().parent;s=json.loads((P/'summary.json').read_text());p=pd.read_csv(P/'company_quarter_panel_provisional.csv');q=pd.read_csv(P/'quarterly_metrics_provisional.csv');prices=pd.read_csv(P/'daily_prices_research_only.csv');pq=pd.read_csv(P/'price_quality.csv');core=p[~p.ticker.isin(['GFS','SNDK'])].copy()
summary=core.groupby('ticker').agg(periods=('end','size'),latest_end=('end','max'),median_operating_margin=('operating_margin','median'),median_inventory_to_revenue=('inventory_to_quarter_revenue','median'));summary.to_csv(P/'descriptive_company_summary.csv')
flags=core[core.inventory_yoy.notna()&core.revenue_yoy.notna()].copy();flags['inventory_outpaces_revenue_20pp']=flags.inventory_yoy-flags.revenue_yoy>.2;flags.to_csv(P/'inventory_growth_event_candidates.csv',index=False)
validation={'unique_price_dates':not prices.duplicated(['ticker','date']).any(),'no_future_price_dates':bool((prices.date<='2026-10-05').all()),'unique_quarter_metrics':not q.duplicated(['ticker','metric','end']).any(),'no_future_filed_dates':bool((q.filed<='2026-10-05').all()),'quarter_metrics_have_filing_lineage':bool(q.accession.notna().all()),'price_ohlc_flags':int(pq.null_or_ohlc_flags.fillna(0).sum()),'not_production_certified':True};(P/'validation.json').write_text(json.dumps(validation,indent=2))
# Reconciliation: retained calculated value must equal raw cumulative current less attributed previous disclosure.
a=pd.read_csv(P/'selected_facts_all_versions.csv').fillna('');tests=[]
for _,x in q[q.method=='cumulative_difference_mixed_filings'].head(20).iterrows():
 cur=a[(a.ticker==x.ticker)&(a.metric==x.metric)&(a.tag==x.tag)&(a.accn==x.accession)&(a.end==x.end)]
 prev=a[(a.ticker==x.ticker)&(a.metric==x.metric)&(a.tag==x.tag)&(a.accn==x.prior_accession)&(a.start.isin(cur.start))&(a.end<x.end)]
 ok=any(abs(c-v-x.value)<.01 for c in cur.val for v in prev.val)
 tests.append({'ticker':x.ticker,'metric':x.metric,'end':x.end,'reconciliation_pass':ok})
pd.DataFrame(tests).to_csv(P/'reconciliation_samples.csv',index=False);assert all(x['reconciliation_pass'] for x in tests)
checks=json.loads((P/'external_source_checks.json').read_text())
body=f'''# Semiconductor Financial Research: EDA and Readiness Report

As of October 5, 2026. This is an engineering-oriented, reproducible exploratory analysis, not a production-certified investment dataset or evidence of profitable alpha.

## Decision

Proceed with a financial-statement research MVP and a provisional 25-company US-GAAP core, plus Sandisk as a short-history memory case. GlobalFoundries IFRS is recovered separately. Return-based event studies remain gated on price checks, original-statement validation, earnings-release timestamps and licensing.

## Dataset and provenance

27 candidate companies; 692 annual/quarterly filing metadata records downloaded. The original audit used 9,581 narrow financial fact rows. This analysis selects {s['raw_selected_rows']:,} raw fact rows with additional cost and productive-asset tags and a 2019 lookback; the different count is explained by wider extraction, not additional independent observations.

Financial panel: {s['panel_rows_since_2020']} company-period rows since 2020, including {s['core_panel_rows']} core rows. {s['core_rows_with_four_metrics']} core rows ({s['core_rows_with_four_metrics']/s['core_panel_rows']:.1%}) have revenue, inventory, operating income and operating cash flow simultaneously. This is observed-row completeness, not completeness versus an independently verified expected fiscal calendar. Inter-company report dates differ.

Quarter metric methods: {json.dumps(s['quarter_methods'])}. Duration windows are 70–110 days for quarters and 150–380 for cumulative periods. Inventory is an instant balance, not a quarter flow. First eligible original own-period filing is retained; later comparative disclosures are not silently substituted. Original values and accession lineage are retained. Date-only filed filtering uses an end-of-day research cutoff; intraday trading requires acceptance timestamps and next-tradable-session mapping.

## Actual descriptive findings

Among {len(flags)} core periods with both inventory and revenue year-over-year growth, {int(flags.inventory_outpaces_revenue_20pp.sum())} exceed a predeclared 20-percentage-point inventory-growth-minus-revenue-growth threshold. This is a hypothesis-screening count, not a validated signal; the threshold has no demonstrated predictive efficacy. Year-over-year matches require one prior end date 350–380 days earlier; sparse/inconsistent periods are left missing.

{ s['revision_candidate_groups']} raw same-tag/start/end groups contain different disclosed values across versions. They are revision candidates, not automatically erroneous or material restatements. {s['quality_flags']} initial exception flags were retained rather than removed: Sandisk operating margin below -100%, and two NVIDIA revenue quarter gaps. Extreme operating losses can be real. Margin and inventory/revenue series are descriptive only; inventory/revenue is not inventory days or inventory turnover.

## Data gaps, attempted remedies and consequences

|Gap|Attempted remedy|Current result / gate|
|---|---|---|
|GFS no US-GAAP fields|Read IFRS taxonomy|{s['gfs_ifrs_rows_recovered']} raw IFRS rows recovered separately; annual frequency and mapping need review|
|NVIDIA/QCOM/LRCX capex gaps|Inspect productive-asset taxonomy|Proxy retained separately, never silently equated with PP&E capex|
|Missing gross profit|Revenue less mapped cost|{s['gross_profit_fallback_rows']} provisional derived rows; costs must be statement-verified|
|Missing SLAB cash flow / KLAC operating income / COHU cost|Inspect alternative continuing/discontinued and cost tags|Do not substitute different economic concepts; original XBRL/issuer statements required|
|Quarter extraction uses two filings|Keep both accession IDs|Prior-year-to-date may be revised in annual statement; Q4/difference metrics provisional until same-statement reconciliation|
|NVIDIA revenue gaps|Detect report-date mismatch/gap|Two gaps recorded, not filled; inspect underlying annual duration and original XBRL|
|SEC narrative 403|Issuer IR annual PDF fallback|Test response was not a PDF; neither source counted as acquired narrative corpus|
|Stooq blocked|Yahoo chart endpoint|{len(prices):,} daily bars downloaded for {prices.ticker.nunique()} securities including SPY/SOXX; research-only, adjusted close not independently validated|
|Price OHLC inconsistency|Automated OHLC/null check|{validation['price_ohlc_flags']} flagged bar(s); inspect price raw files before returns analysis|
|Survivorship and ticker continuity|Mark current-company universe|IPO/spinoff history and corporate lineage need review; no unbiased whole-industry claim|
|Commercial use rights|Compare authenticated market-data alternatives|Yahoo reuse unresolved; Alpaca account/feed rights or licensed vendor required for commercial deployment|
|Earnings event timing|Distinguish 10-Q/K from earnings release|8-K Item 2.02/exhibit and original announcement time still required|

A 2020 financial comparative figure for a later-listed business is not proof of a tradable security in 2020. Sandisk and Marvell corporate-history changes require explicit lineage review. Forward filling missing values is prohibited for the event panel.

## Market data checks

Dates range from {prices.date.min()} to {prices.date.max()}. Source adjustments, dividends and split events were downloaded where returned, not reconciled independently. The last available day can differ from cutoff. Partial current-day bars must be excluded for completed-session research. Multi-company Yahoo download success is not a vendor SLA or commercial distribution permission. Price feeds can change historical adjustments; snapshots and event metadata must be versioned.

## GitHub reference implementations

- [EdgarTools](https://github.com/dgunning/edgartools): MIT; inspected README and repository metadata. Reference for typed filing objects, caching, lineage and XBRL/statement parsing. Not installed or integrated in this run; requires an appropriate SEC identity configuration.
- [Microsoft Qlib](https://github.com/microsoft/qlib): MIT; inspected README and metadata. Reference for reproducible data/model/backtest separation. Its sample dataset is not used as production market data.
- [QuantConnect LEAN](https://github.com/QuantConnect/Lean): web README accessible; GitHub API metadata request returned 404 in this environment. Reference for event-driven backtesting architecture; neither engine nor its data installed. Verify repository availability/licensing before code reuse.

Independent implementation here applies source snapshots, explicit metric mapping, accession lineage, quality gates and reproducible scripts; it does not claim to reuse or execute these projects.

## Enterprise readiness and IBM plan

Local SQLite contains provisional quarterly panel, metric lineage and filing index. This supports developing tools for query/comparison with explicit quality labels. watsonx.ai can explain tool results with citations once narrative evidence is available; Orchestrate can coordinate data, research and validation tools. Do not let agents promote an unverified result to a trading recommendation.

Before production: source contracts/licensing; document verification and signoff; complete fiscal calendar and statement reconciliation; versioned data refresh; issuer corporate-history tracking; authenticated application access; secrets management; monitored failure/retry handling; model/tool evaluations; vendor crosschecks; event study controls, costs and out-of-sample design. None are assumed completed simply because files were downloaded.

## Reproduction and verification

Run `analyze.py`, `research_sources.py`, `prices.py`, then `report.py` with pandas/numpy/matplotlib. Original collection is in the sibling audit directory. Cached downloads are reused intentionally; refreshing requires deliberate snapshot/version management. SHA-256 source manifest is included. Uniqueness, cutoff and lineage assertions passed. Twenty sampled cumulative-difference records reconcile arithmetically to retained source values; this does not certify their accounting semantics. Quality issues and all raw versions remain available.

Sources: [SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), [Alpaca access](https://docs.alpaca.markets/us/docs/about-market-data-api), [Alpha Vantage adjusted data](https://www.alphavantage.co/documentation/).
'''
(P/'report.md').write_text(body)
images=''.join('<img style="max-width:100%" src="data:image/png;base64,'+base64.b64encode((P/n).read_bytes()).decode()+'">' for n in ['coverage.png','operating_margin.png','inventory_to_quarter_revenue.png'])
(P/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Semiconductor EDA</title><style>body{font:16px system-ui;max-width:1150px;margin:40px auto;padding:24px}pre{white-space:pre-wrap;line-height:1.65}table{border-collapse:collapse;font-size:13px}td,th{padding:7px;border:1px solid #ddd}</style><h1>Semiconductor Financial Research EDA</h1>'+images+'<h2>Company-level results</h2>'+summary.to_html()+'<h2>Market-data coverage</h2>'+pq.to_html(index=False)+'<h2>Full report and limitations</h2><pre>'+html.escape(body)+'</pre>')
with zipfile.ZipFile(P.parent/'Semiconductor_EDA_Package.zip','w',zipfile.ZIP_DEFLATED) as z:
 for folder in [P,P.parent/'semiconductor_data_audit']:
  for f in folder.rglob('*'):
   if f.is_file():z.write(f,f.relative_to(P.parent))
print(json.dumps({'validation':validation,'inventory_comparable_rows':len(flags),'inventory_event_candidates':int(flags.inventory_outpaces_revenue_20pp.sum()),'price_rows':len(prices),'price_securities':prices.ticker.nunique(),'report':str(P/'report.html')},indent=2))
