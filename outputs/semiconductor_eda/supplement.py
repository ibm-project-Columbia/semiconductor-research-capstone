import pathlib,json,hashlib,datetime,sqlite3
import pandas as pd,numpy as np
P=pathlib.Path(__file__).resolve().parent;S=P/'supplement';S.mkdir(exist_ok=True);R=P.parent/'semiconductor_data_audit'
a=pd.read_csv(P/'selected_facts_all_versions.csv').fillna('');q=pd.read_csv(P/'quarterly_metrics_provisional.csv').fillna('');f=pd.read_csv(R/'filing_index.csv').fillna('');fix=[];separate=[]
for t in ['NVDA']:
 for _,fil in f[(f.ticker==t)&(f.form=='10-K')].iterrows():
  end=fil.report_date
  if ((q.ticker==t)&(q.metric=='revenue')&(q.end==end)).any():continue
  cur=a[(a.ticker==t)&(a.metric=='revenue')&(a.accn==fil.accession)&(a.end==end)&(a.duration.between(330,380))].sort_values('rank')
  if cur.empty:continue
  x=cur.iloc[0];prev=a[(a.ticker==t)&(a.metric=='revenue')&(a.start==x.start)&(a.end<end)&(a.filed<=fil.filed)]
  prev=prev[(pd.Timestamp(end)-pd.to_datetime(prev.end)).dt.days.between(70,110)].sort_values(['end','filed','rank'],ascending=[False,False,True])
  if prev.empty:continue
  y=prev.iloc[0];fix.append({'ticker':t,'metric':'revenue','end':end,'filed':fil.filed,'accepted':fil.accepted,'accession':fil.accession,'value':x.val-y.val,'method':'cumulative_difference_revenue_alias_review_required','tag':x.tag,'start':(pd.Timestamp(y.end)+pd.Timedelta(days=1)).strftime('%Y-%m-%d'),'prior_accession':y.accn,'prior_tag':y.tag,'review_status':'provisional_alias_bridge_not_statement_verified','current_cumulative':x.val,'previous_cumulative':y.val})
# Preserve economically distinct missing-field alternatives instead of overwriting total metrics.
alt={'SLAB':{'ocf_continuing':'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations','ocf_discontinued':'CashProvidedByUsedInOperatingActivitiesDiscontinuedOperations'},'COHU':{'cost_excluding_da':'CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization'},'KLAC':{'research_development':'ResearchAndDevelopmentExpense','selling_general_admin':'SellingGeneralAndAdministrativeExpense'}}
for t,maps in alt.items():
 d=json.loads((R/'raw'/f'{t}_companyfacts.json').read_text())
 for metric,tag in maps.items():
  for z in d['facts'].get('us-gaap',{}).get(tag,{}).get('units',{}).get('USD',[]):
   if z.get('end','')>='2020-01-01' and z.get('filed','')<='2026-10-05':separate.append(dict(ticker=t,metric=metric,tag=tag,**z))
pd.DataFrame(fix).to_csv(S/'revenue_alias_repairs.csv',index=False);pd.DataFrame(separate).to_csv(S/'alternative_concepts_not_substituted.csv',index=False)
updated=pd.concat([q,pd.DataFrame(fix)],ignore_index=True);updated.to_csv(P/'quarterly_metrics_enriched_provisional.csv',index=False)
panel=pd.read_csv(P/'company_quarter_panel_provisional.csv');
for x in fix:
 ix=(panel.ticker==x['ticker'])&(panel.end==x['end']);panel.loc[ix,'revenue']=x['value']
for metric,num in [('gross_margin','gross_profit'),('operating_margin','operating_income'),('ocf_to_revenue','operating_cash_flow'),('inventory_to_quarter_revenue','inventory')]:panel[metric]=panel[num]/panel.revenue.where(panel.revenue>0)
for col in ['revenue','inventory','operating_cash_flow']:
 panel[col+'_yoy']=np.nan
 for t,g in panel.groupby('ticker'):
  for i,x in g.iterrows():
   delta=(pd.Timestamp(x.end)-pd.to_datetime(g.end)).dt.days;old=g[delta.between(350,380)]
   if len(old)==1 and pd.notna(x[col]) and pd.notna(old.iloc[0][col]) and old.iloc[0][col]>0:panel.loc[i,col+'_yoy']=x[col]/old.iloc[0][col]-1
panel.to_csv(P/'company_quarter_panel_enriched.csv',index=False)
# Denominator: observed eligible original filings, NOT an independent complete fiscal calendar.
expected=f[(f.form.isin(['10-K','10-Q']))&(f.report_date>='2020-01-01')&(~f.ticker.isin(['GFS','SNDK']))].sort_values('filed').drop_duplicates(['ticker','report_date'])[['ticker','report_date']].rename(columns={'report_date':'end'})
base=expected.merge(panel,on=['ticker','end'],how='left',validate='one_to_one');metrics=['revenue','inventory','operating_income','operating_cash_flow','capex_strict'];cov=[];missing=[]
for t,g in base.groupby('ticker'):
 r={'ticker':t,'expected_observed_filings':len(g)}
 for m in metrics:
  r[m+'_available']=int(g[m].notna().sum());r[m+'_coverage']=g[m].notna().mean()
  for _,x in g[g[m].isna()].iterrows():missing.append({'ticker':t,'end':x.end,'metric':m,'status':'missing_from_selected_standard_mapping','action':'original_statement_custom_XBRL_or_scope_restriction'})
 cov.append(r)
pd.DataFrame(cov).to_csv(P/'filing_denominator_coverage.csv',index=False);pd.DataFrame(missing).to_csv(P/'remaining_missing_metrics.csv',index=False)
# Quarantine source price defects and incomplete sessions as of 2026-10-05.
price=pd.read_csv(P/'daily_prices_research_only.csv');bad=price[['open','high','low','close','adjusted_close']].isna().any(axis=1)|(price.low>price[['open','close']].min(axis=1))|(price.high<price[['open','close']].max(axis=1))|(price.high<price.low)|(price.close<=0)|(price.adjusted_close<=0)
price.loc[bad].to_csv(S/'quarantined_price_rows.csv',index=False)
# Conservative session cutoff: exclude current client date rather than assume market close.
price['quality_status']=np.where(bad,'quarantined',np.where(price.date=='2026-10-05','current_day_excluded','source_checks_passed_not_independently_verified'))
clean=price[~bad&(price.date<'2026-10-05')].copy();clean.to_csv(P/'daily_prices_screened_research_only.csv',index=False)
issues=pd.read_csv(P/'quality_issues.csv');issues['resolution_status']='open'
for i,x in issues.iterrows():
 if x.ticker=='NVDA' and x.issue=='revenue_period_gap_days':issues.loc[i,'resolution_status']='adjacent_q4_recovered_by_alias_bridge_provisional'
issues.to_csv(P/'quality_issues_enriched.csv',index=False)
stats={'as_of':'2026-10-05','revenue_quarters_recovered':len(fix),'alternative_concept_raw_rows':len(separate),'observed_core_filing_periods':len(base),'four_metric_complete_before':603,'four_metric_complete_after':int(base[['revenue','inventory','operating_income','operating_cash_flow']].notna().all(axis=1).sum()),'four_metric_complete_rate_observed_filings':base[['revenue','inventory','operating_income','operating_cash_flow']].notna().all(axis=1).mean(),'remaining_missing_metric_cells':len(missing),'quarantined_price_rows':int(bad.sum()),'current_day_price_rows_excluded':int(((price.date=='2026-10-05')&~bad).sum()),'screened_price_rows':len(clean),'commercial_readiness':'NOT_READY','repair_semantic_validation':'provisional; original statement crosschecks incomplete'}
(S/'enrichment_summary.json').write_text(json.dumps(stats,indent=2));con=sqlite3.connect(P/'research.sqlite');panel.to_sql('quarter_panel_enriched',con,if_exists='replace',index=False);updated.to_sql('metrics_enriched_with_lineage',con,if_exists='replace',index=False);clean.to_sql('daily_prices_screened_research_only',con,if_exists='replace',index=False);con.close()
assert not updated.duplicated(['ticker','metric','end']).any();assert not clean.duplicated(['ticker','date']).any();assert (clean.date<'2026-10-05').all();assert all(abs(x['value']-(x['current_cumulative']-x['previous_cumulative']))<.01 for x in fix)
print(json.dumps(stats,indent=2));print(pd.DataFrame(fix)[['ticker','end','value','tag','prior_tag']].to_string(index=False));print(price.loc[bad,['ticker','date','open','high','low','close']].to_string(index=False))
