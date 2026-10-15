import pathlib,json,csv,hashlib,urllib.request,datetime,sqlite3
import pandas as pd,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=pathlib.Path(__file__).resolve().parent; R=P.parent/'semiconductor_data_audit';ASOF='2026-10-05'
M={'revenue':['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet','RevenueFromContractWithCustomerIncludingAssessedTax'],'inventory':['InventoryNet'],'operating_income':['OperatingIncomeLoss'],'gross_profit':['GrossProfit'],'cost_of_revenue':['CostOfRevenue','CostOfGoodsAndServicesSold','CostOfGoodsSold'],'operating_cash_flow':['NetCashProvidedByUsedInOperatingActivities'],'capex_strict':['PaymentsToAcquirePropertyPlantAndEquipment'],'productive_assets_proxy':['PaymentsToAcquireProductiveAssets']}
raw=[];manifest=[];issues=[];annual=[];quarter=[]
filings=pd.read_csv(R/'filing_index.csv').fillna('');coverage=pd.read_csv(R/'company_coverage.csv')
for file in sorted((R/'raw').glob('*_companyfacts.json')):
 t=file.name.split('_')[0]; b=file.read_bytes();d=json.loads(b);manifest.append({'file':str(file),'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)})
 for metric,tags in M.items():
  for rank,tag in enumerate(tags):
   for f in d['facts'].get('us-gaap',{}).get(tag,{}).get('units',{}).get('USD',[]):
    if f.get('end','')>='2019-01-01' and f.get('filed','')<=ASOF and f.get('form') in ['10-Q','10-K','10-Q/A','10-K/A']:
     raw.append(dict(ticker=t,metric=metric,tag=tag,rank=rank,**f))
a=pd.DataFrame(raw).fillna('');a['duration']=a.apply(lambda r:(pd.Timestamp(r.end)-pd.Timestamp(r.start)).days+1 if r.start else 0,axis=1)
a.to_csv(P/'selected_facts_all_versions.csv',index=False)
# Only own reporting-period facts from the corresponding filing; comparative restatements stay in raw data.
for _,f in filings.sort_values(['filed','accepted','accession']).iterrows():
 if f['form'] not in ['10-K','10-Q']:continue
 own=a[(a.ticker==f.ticker)&(a.accn==f.accession)&(a.end==f.report_date)]
 for metric in M:
  v=own[own.metric==metric].sort_values(['rank','duration'])
  if v.empty:continue
  base={'ticker':f.ticker,'metric':metric,'end':f.report_date,'filed':f.filed,'accepted':f.accepted,'accession':f.accession}
  if metric=='inventory':
   x=v.iloc[0];quarter.append(dict(base,value=x.val,method='reported_instant',tag=x.tag,start='',prior_accession=''));continue
  direct=v[v.duration.between(70,110)]
  if not direct.empty:
   x=direct.iloc[0];quarter.append(dict(base,value=x.val,method='reported_quarter',tag=x.tag,start=x.start,prior_accession=''))
  else:
   cumulative=v[v.duration.between(150,380)]
   if cumulative.empty:continue
   x=cumulative.sort_values(['rank','duration'],ascending=[True,False]).iloc[0]
   if x.duration>=330:annual.append(dict(base,value=x.val,tag=x.tag,start=x.start))
   prev=a[(a.ticker==f.ticker)&(a.metric==metric)&(a.tag==x.tag)&(a.start==x.start)&(a.end<x.end)&(a.filed<=f.filed)]
   prev=prev[(pd.Timestamp(x.end)-pd.to_datetime(prev.end)).dt.days.between(70,110)].sort_values(['end','filed'],ascending=[False,False])
   if not prev.empty:
    y=prev.iloc[0];quarter.append(dict(base,value=x.val-y.val,method='cumulative_difference_mixed_filings',tag=x.tag,start=(pd.Timestamp(y.end)+pd.Timedelta(days=1)).strftime('%Y-%m-%d'),prior_accession=y.accn))
q=pd.DataFrame(quarter).sort_values(['filed','accepted','accession']).drop_duplicates(['ticker','metric','end'],keep='first')
q.to_csv(P/'quarterly_metrics_provisional.csv',index=False);pd.DataFrame(annual).to_csv(P/'annual_metrics.csv',index=False)
panel=q.pivot(index=['ticker','end'],columns='metric',values='value').reset_index().sort_values(['ticker','end'])
for col in M:
 if col not in panel:panel[col]=np.nan
# Gross profit fallback uses separately reported revenues and costs, explicitly marked.
panel['gross_profit_method']=np.where(panel.gross_profit.notna(),'reported','unavailable')
mask=panel.gross_profit.isna()&panel.revenue.notna()&panel.cost_of_revenue.notna();panel.loc[mask,'gross_profit']=panel.loc[mask,'revenue']-panel.loc[mask,'cost_of_revenue'];panel.loc[mask,'gross_profit_method']='revenue_minus_cost_provisional'
for name,num in [('gross_margin','gross_profit'),('operating_margin','operating_income'),('ocf_to_revenue','operating_cash_flow'),('inventory_to_quarter_revenue','inventory')]:panel[name]=panel[num]/panel.revenue.where(panel.revenue>0)
for col in ['revenue','inventory','operating_cash_flow']:
 panel[col+'_yoy']=np.nan
 for t,g in panel.groupby('ticker'):
  for i,x in g.iterrows():
   days=(pd.Timestamp(x.end)-pd.to_datetime(g.end)).dt.days;old=g[days.between(350,380)].copy()
   if len(old)==1 and pd.notna(x[col]) and pd.notna(old.iloc[0][col]) and old.iloc[0][col]>0:panel.loc[i,col+'_yoy']=x[col]/old.iloc[0][col]-1
panel=panel[panel.end>='2020-01-01'];panel.to_csv(P/'company_quarter_panel_provisional.csv',index=False)
longcov=q[q.end>='2020-01-01'].groupby(['ticker','metric']).end.nunique().unstack(fill_value=0).reindex(coverage.ticker,fill_value=0)
longcov.to_csv(P/'quarterly_coverage.csv')
# Detect changed historical disclosures, alias disagreements and irregular fiscal date gaps.
rev=a.groupby(['ticker','metric','tag','start','end']).agg(versions=('val','size'),distinct_values=('val','nunique')).reset_index();rev=rev[rev.distinct_values>1];rev.to_csv(P/'revision_candidates.csv',index=False)
for _,x in panel.iterrows():
 for field in ['gross_margin','operating_margin']:
  if pd.notna(x[field]) and (x[field]>1 or x[field]<-1):issues.append({'ticker':x.ticker,'end':x.end,'issue':'extreme_'+field,'value':x[field],'resolution':'retain and review original statement; no winsorization'})
for t,g in panel[panel.revenue.notna()].groupby('ticker'):
 ds=pd.to_datetime(g.end).diff().dt.days
 for i in ds[ds>120].index:issues.append({'ticker':t,'end':panel.loc[i,'end'],'issue':'revenue_period_gap_days','value':ds[i],'resolution':'missing/inconsistent source quarter; do not interpolate'})
pd.DataFrame(issues,columns=['ticker','end','issue','value','resolution']).to_csv(P/'quality_issues.csv',index=False)
# IFRS recovery: separate annual series, deliberately not mixed into US-GAAP quarterly panel.
g=json.loads((R/'raw/GFS_companyfacts.json').read_text());ifr=[]
for metric,tag in {'revenue':'Revenue','inventory':'Inventories','operating_income':'ProfitLossFromOperatingActivities','operating_cash_flow':'CashFlowsFromUsedInOperatingActivities','capex':'PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities'}.items():
 for f in g['facts'].get('ifrs-full',{}).get(tag,{}).get('units',{}).get('USD',[]):
  if f.get('end','')>='2020-01-01' and f.get('filed','')<=ASOF:ifr.append(dict(ticker='GFS',metric=metric,tag=tag,**f))
pd.DataFrame(ifr).to_csv(P/'gfs_ifrs_separate.csv',index=False)
plt.figure(figsize=(12,9));plt.imshow(longcov[[x for x in M if x in longcov]].values,aspect='auto',cmap='YlGnBu');plt.yticks(range(len(longcov)),longcov.index);plt.xticks(range(len([x for x in M if x in longcov])),[x for x in M if x in longcov],rotation=45,ha='right');plt.colorbar(label='Distinct provisional quarter ends');plt.title('Coverage after quarter extraction — not source verification');plt.tight_layout();plt.savefig(P/'coverage.png',dpi=150);plt.close()
for metric in ['operating_margin','inventory_to_quarter_revenue']:
 plt.figure(figsize=(11,5))
 for t in ['MU','NVDA','AMD','INTC']:
  z=panel[panel.ticker==t];plt.plot(pd.to_datetime(z.end),z[metric],label=t)
 plt.legend();plt.title(metric+' — provisional descriptive series');plt.grid(alpha=.2);plt.tight_layout();plt.savefig(P/(metric+'.png'),dpi=150);plt.close()
core=panel[~panel.ticker.isin(['SNDK','GFS'])];complete=core[['revenue','inventory','operating_income','operating_cash_flow']].notna().all(axis=1)
stats={'as_of':ASOF,'raw_selected_rows':len(a),'provisional_quarter_metric_rows':len(q),'panel_rows_since_2020':len(panel),'core_panel_rows':len(core),'core_rows_with_four_metrics':int(complete.sum()),'quarter_methods':q.method.value_counts().to_dict(),'revision_candidate_groups':len(rev),'quality_flags':len(issues),'gfs_ifrs_rows_recovered':len(ifr),'gross_profit_fallback_rows':int(mask.sum())}
(P/'summary.json').write_text(json.dumps(stats,indent=2));(P/'source_manifest.json').write_text(json.dumps(manifest,indent=2))
con=sqlite3.connect(P/'research.sqlite');panel.to_sql('quarter_panel_provisional',con,if_exists='replace',index=False);q.to_sql('metrics_with_lineage',con,if_exists='replace',index=False);filings.to_sql('filing_index',con,if_exists='replace',index=False);con.close()
assert not q.duplicated(['ticker','metric','end']).any();assert (q.filed<=ASOF).all();assert (a.filed<=ASOF).all();assert all(q.accession.isin(filings.accession))
print(json.dumps(stats,indent=2))
