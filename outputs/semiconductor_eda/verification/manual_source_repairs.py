import pathlib,pandas as pd,json,sqlite3
P=pathlib.Path(__file__).resolve().parent;D=P.parent;f=pd.read_csv(D.parent/'semiconductor_data_audit/filing_index.csv').fillna('');a=pd.read_csv(P/'all_fact_versions.csv',low_memory=False).fillna('');q=pd.read_csv(D/'quarterly_metrics_verified_lineage.csv').fillna('');new=[];evidence=[]
qr_url='https://www.sec.gov/Archives/edgar/data/1604778/000162828026050166/rfmd-20260627.htm';am_url='https://www.sec.gov/Archives/edgar/data/1047127/000104712726000046/amkr-20260630.htm'
def add(t,end,metric,value,url,locator,method='official_statement_manual_extraction',start='',prior_acc='',current=None,prior=None):
 z=f[(f.ticker==t)&(f.report_date==end)&f.form.isin(['10-K','10-Q'])].sort_values('filed').iloc[0]
 row={'ticker':t,'metric':metric,'end':end,'source_context_end':end,'period_mapping':'exact_fiscal_date','filed':z.filed,'accepted':z.accepted,'accession':z.accession,'prior_accession':prior_acc,'prior_tag':'','value':value,'method':method,'tag':'manual_statement:'+metric,'start':start,'validation_scope':'official_statement_web_read_source_values_retained','source_url':url,'source_locator':locator,'current_cumulative':current,'prior_value':prior}
 new.append(row);evidence.append({'ticker':t,'end':end,'metric':metric,'value_usd':value,'url':url,'locator':locator,'extraction':'manual numeric fields from official SEC web-tool rendering; source table in USD thousands; annual and YTD explicitly distinguished'})
for metric,val,loc in [('revenue',784795000,'Consolidated income statement, three months ended June 27 2026'),('inventory',592492000,'Note 3 total inventories at June 27 2026'),('operating_income',96770000,'Consolidated income statement GAAP operating income'),('operating_cash_flow',139493000,'Cash-flow statement, three months ended June 27 2026'),('capex_strict',24144000,'Cash-flow statement purchase of property and equipment; outflow magnitude'),('gross_profit',400968000,'Consolidated income statement gross profit')]:add('QRVO','2026-06-27',metric,val,qr_url,loc)
for metric,val,loc in [('revenue',1897965000,'Consolidated income statement, three months ended June 30 2026'),('inventory',560681000,'Consolidated balance sheet inventories at June 30 2026'),('operating_income',199854000,'Consolidated income statement GAAP operating income'),('gross_profit',318590000,'Consolidated income statement gross profit')]:add('AMKR','2026-06-30',metric,val,am_url,loc)
for metric,tag,ytd in [('operating_cash_flow','NetCashProvidedByUsedInOperatingActivities',381573000),('capex_strict','PaymentsToAcquirePropertyPlantAndEquipment',688425000)]:
 prev=a[(a.ticker=='AMKR')&(a.tag==tag)&(a.end=='2026-03-31')&(a.start=='2026-01-01')&(a.unit=='USD')].sort_values('filed').iloc[0]
 add('AMKR','2026-06-30',metric,ytd-prev.val,am_url,'Six-month cash-flow statement minus first-quarter SEC structured value','manual_current_statement_minus_prior_filing','2026-04-01',prev.accn,ytd,prev.val)
# SLAB annual operating cash flow explicitly total: continuing plus discontinued (zero), less nine-month total.
y=a[(a.ticker=='SLAB')&(a.tag=='NetCashProvidedByUsedInOperatingActivities')&(a.end=='2024-09-28')&(a.start=='2023-12-31')].sort_values('filed').iloc[0]
add('SLAB','2024-12-28','operating_cash_flow',-13910000-y.val,'https://investor.silabs.com/node/23991/html','Annual cash-flow total -13.910m, including zero discontinued cash flow; minus nine-month total','annual_components_minus_prior_filing','2024-09-29',y.accn,-13910000,y.val)
y=a[(a.ticker=='SLAB')&(a.tag=='NetCashProvidedByUsedInOperatingActivitiesContinuingOperations')&(a.end=='2023-09-30')&(a.start=='2023-01-01')].sort_values('filed').iloc[0]
add('SLAB','2023-12-30','operating_cash_flow',-30348000-y.val,'https://investor.silabs.com/node/23451/html','Original 2023 annual report explicitly states zero discontinued cash flow; annual continuing OCF -30.348m minus nine-month -48.885m','annual_components_minus_prior_filing','2023-10-01',y.accn,-30348000,y.val)
q=pd.concat([q,pd.DataFrame(new)],ignore_index=True).drop_duplicates(['ticker','metric','end'],keep='last');q.to_csv(D/'quarterly_metrics_current_lineage.csv',index=False);pd.DataFrame(evidence).to_csv(P/'manual_numeric_source_evidence.csv',index=False)
panel=q.pivot(index=['ticker','end'],columns='metric',values='value').reset_index().sort_values(['ticker','end'])
for col in ['gross_profit','cost_of_revenue','revenue','inventory','operating_income','operating_cash_flow','capex_strict','productive_assets_proxy']:
 if col not in panel:panel[col]=float('nan')
mask=panel.gross_profit.isna()&panel.revenue.notna()&panel.cost_of_revenue.notna();panel.loc[mask,'gross_profit']=panel.loc[mask,'revenue']-panel.loc[mask,'cost_of_revenue']
for metric,num in [('gross_margin','gross_profit'),('operating_margin','operating_income'),('ocf_to_revenue','operating_cash_flow'),('inventory_to_quarter_revenue','inventory')]:panel[metric]=panel[num]/panel.revenue.where(panel.revenue>0)
for col in ['revenue','inventory','operating_cash_flow']:
 panel[col+'_yoy']=float('nan')
 for t,g in panel.groupby('ticker'):
  for i,x in g.iterrows():
   delta=(pd.Timestamp(x.end)-pd.to_datetime(g.end)).dt.days;old=g[delta.between(350,380)]
   if len(old)==1 and pd.notna(x[col]) and pd.notna(old.iloc[0][col]) and old.iloc[0][col]>0:panel.loc[i,col+'_yoy']=x[col]/old.iloc[0][col]-1
panel.to_csv(D/'company_quarter_panel_current.csv',index=False)
expected=f[f.form.isin(['10-Q','10-K'])&~f.ticker.isin(['GFS','SNDK'])&(f.report_date>='2020-01-01')].sort_values('filed').drop_duplicates(['ticker','report_date'])[['ticker','report_date']].rename(columns={'report_date':'end'});e=expected.merge(panel,on=['ticker','end'],how='left',validate='one_to_one');ms=[];coverage=[]
for t,g in e.groupby('ticker'):
 row={'ticker':t,'observed_filing_periods':len(g)}
 for m in ['revenue','inventory','operating_income','operating_cash_flow','capex_strict']:
  row[m+'_available']=int(g[m].notna().sum())
  for _,x in g[g[m].isna()].iterrows():ms.append({'ticker':t,'end':x.end,'metric':m,'status':'strict_capex_comparability_or_prior_source_gap','mitigation':'exclude_strict_capex_from_common_four_metric_product; report broader productive_asset_cash_spending separately'})
 coverage.append(row)
pd.DataFrame(ms).to_csv(D/'remaining_missing_metrics_current.csv',index=False);pd.DataFrame(coverage).to_csv(D/'filing_denominator_coverage_current.csv',index=False)
stats={'manual_source_metric_additions':len(new),'core_filing_periods':len(e),'four_metric_complete':int(e[['revenue','inventory','operating_income','operating_cash_flow']].notna().all(axis=1).sum()),'five_metric_complete':int(e[['revenue','inventory','operating_income','operating_cash_flow','capex_strict']].notna().all(axis=1).sum()),'remaining_missing_cells':len(ms),'missing_metric_types':list(set(x['metric'] for x in ms))}
(P/'final_coverage_summary.json').write_text(json.dumps(stats,indent=2));assert not q.duplicated(['ticker','metric','end']).any();con=sqlite3.connect(D/'research.sqlite');panel.to_sql('quarter_panel_current',con,if_exists='replace',index=False);q.to_sql('metrics_current_lineage',con,if_exists='replace',index=False);con.close();print(json.dumps(stats,indent=2))
