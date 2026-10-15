import pathlib,json,pandas as pd,numpy as np,sqlite3
P=pathlib.Path(__file__).resolve().parent;D=P.parent;R=D.parent/'semiconductor_data_audit'
a=pd.read_csv(P/'all_fact_versions.csv',low_memory=False).fillna('');f=pd.read_csv(R/'filing_index.csv').fillna('');sourcechecks=[];deriv=[]
s=pd.read_csv(P/'kla_income_statement_cells.csv').fillna('')
# KLA operating profit: explicit statement operating cost components; require pre-tax reconciliation.
for (acc,start,end),g in s.groupby(['accession','start','end']):
 vals={k:float(v.iloc[0].value_display) for k,v in g.groupby('tag') if v.value_display.nunique()==1}
 rev=vals.get('us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax');cost=vals.get('us-gaap:CostOfRevenue');rd=vals.get('us-gaap:ResearchAndDevelopmentExpense');sg=vals.get('us-gaap:SellingGeneralAndAdministrativeExpense')
 if any(x is None for x in [rev,cost,rd,sg]):continue
 impairment=sum(vals.get('us-gaap:'+k,0) for k in ['AssetImpairmentCharges','GoodwillImpairmentLoss']);op=rev-cost-rd-sg-impairment
 pretax=next((vals[k] for k in vals if 'IncomeLossFromContinuingOperationsBeforeIncomeTaxes' in k),None)
 interest=vals.get('us-gaap:InterestExpenseNonoperating',vals.get('us-gaap:InterestExpense',0));other=vals.get('us-gaap:OtherNonoperatingIncomeExpense',0);otherincome=vals.get('us-gaap:InterestAndOtherIncome',0);ext=vals.get('us-gaap:GainsLossesOnExtinguishmentOfDebt',0)
 residual=None if pretax is None else op-interest-other+otherincome-ext-pretax
 verified=residual is not None and abs(residual)<=1000
 deriv.append({'ticker':'KLAC','accession':acc,'start':start,'end':end,'derived_operating_income':op,'reported_pretax':pretax,'pretax_residual':residual,'identity_pass':verified,'source_url':g.iloc[0].source_url})
 if verified:
  fil=f[f.accession==acc]
  if fil.empty:continue
  z=fil.iloc[0];a=pd.concat([a,pd.DataFrame([{'ticker':'KLAC','taxonomy':'derived','tag':'OperatingProfitFromStatementComponents','unit':'USD','start':start,'end':end,'val':op,'accn':acc,'filed':z.filed,'form':z.form,'fy':'','fp':'','frame':''}])],ignore_index=True)
# SLAB sum total cash flow from continuing + discontinued ONLY matching filing/duration.
b=a[(a.ticker=='SLAB')&a.tag.isin(['NetCashProvidedByUsedInOperatingActivitiesContinuingOperations','CashProvidedByUsedInOperatingActivitiesDiscontinuedOperations'])&(a.unit=='USD')]
for (acc,start,end),g in b.groupby(['accn','start','end']):
 v=g.groupby('tag').val.agg(['nunique','first'])
 if len(v)==2 and (v['nunique']==1).all():
  z=g.iloc[0].to_dict();z.update(tag='OperatingCashFlowTotalFromBothComponents',taxonomy='derived',val=v['first'].sum());a=pd.concat([a,pd.DataFrame([z])],ignore_index=True)
# Independent format comparison of issuer iXBRL and SEC companyfacts for identical accession/context.
ix=pd.read_csv(P/'issuer_ixbrl_facts.csv').fillna('')
lookup={k:g.val.unique() for k,g in a[a.unit=='USD'].groupby(['ticker','accn','tag','start','end'])}
for _,x in ix.iterrows():
 tag=x.tag.split(':')[-1];values=lookup.get((x.ticker,x.accession,tag,x.start,x.end),[])
 if len(values):sourcechecks.append({'accession':x.accession,'tag':tag,'start':x.start,'end':x.end,'issuer_value':x.value,'sec_values':';'.join(map(str,values)),'pass':bool(any(abs(v-x.value)<=max(1000, (10**(-int(float(x.decimals))))/2 if str(x.decimals).replace('.','').lstrip('-').isdigit() else 0,abs(x.value)*1e-10) for v in values)),'source_url':x.source_url})
pd.DataFrame(sourcechecks).to_csv(P/'issuer_vs_sec_checks.csv',index=False);pd.DataFrame(deriv).to_csv(P/'kla_statement_identities.csv',index=False)
M={'revenue':['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet','RevenueFromContractWithCustomerIncludingAssessedTax'],'inventory':['InventoryNet'],'operating_income':['OperatingIncomeLoss','OperatingProfitFromStatementComponents'],'gross_profit':['GrossProfit'],'cost_of_revenue':['CostOfRevenue','CostOfGoodsAndServicesSold','CostOfGoodsSold'],'operating_cash_flow':['NetCashProvidedByUsedInOperatingActivities','OperatingCashFlowTotalFromBothComponents'],'capex_strict':['PaymentsToAcquirePropertyPlantAndEquipment'],'productive_assets_proxy':['PaymentsToAcquireProductiveAssets']}
rows=[];fails=[]
a['duration']=a.apply(lambda x:(pd.Timestamp(x.end)-pd.Timestamp(x.start)).days+1 if x.start else 0,axis=1)
a=a[a.tag.isin(sum(M.values(),[]))].copy()
for _,z in f[f.form.isin(['10-Q','10-K'])].sort_values(['filed','accepted','accession']).iterrows():
 own=a[(a.ticker==z.ticker)&(a.accn==z.accession)&(a.unit=='USD')]
 source_end=z.report_date;norm='exact_fiscal_date'
 if z.ticker=='SYNA' and source_end<'2021-01-01':
  candidates=own[own.tag.isin(M['revenue'])].end.unique();close=[e for e in candidates if abs((pd.Timestamp(e)-pd.Timestamp(source_end)).days)<=7]
  if len(close)==1:source_end=close[0];norm='issuer_calendar_context_matches_fiscal_date_within_7_days_provisional_pattern'
 own=own[own.end==source_end]
 for metric,tags in M.items():
  v=own[own.tag.isin(tags)].copy()
  if v.empty:continue
  v['rank']=v.tag.map({t:i for i,t in enumerate(tags)});v=v.sort_values(['rank','duration'])
  base={'ticker':z.ticker,'metric':metric,'end':z.report_date,'source_context_end':source_end,'period_mapping':norm,'filed':z.filed,'accepted':z.accepted,'accession':z.accession,'prior_accession':'','prior_tag':''}
  if metric=='inventory':x=v.iloc[0];value=x.val;method='reported_instant';start=''
  else:
   direct=v[v.duration.between(70,110)]
   if len(direct):x=direct.iloc[0];value=x.val;method='reported_quarter';start=x.start
   else:
    cum=v[v.duration.between(150,380)].sort_values(['rank','duration'],ascending=[True,False])
    if cum.empty:continue
    x=cum.iloc[0];prev=a[(a.ticker==z.ticker)&a.tag.isin(tags)&(a.unit=='USD')&(a.end<x.end)&(a.filed<=z.filed)]
    prev=prev[prev.start!=''].copy()
    prev=prev[(pd.Timestamp(x.start)-pd.to_datetime(prev.start)).dt.days.abs()<= (7 if z.ticker=='SYNA' else 0)]
    prev=prev[(pd.Timestamp(x.end)-pd.to_datetime(prev.end)).dt.days.between(70,110)].copy();prev['rank']=prev.tag.map({t:i for i,t in enumerate(tags)})
    # Prefer same reporting document when it discloses the previous cumulative period.
    same=prev[prev.accn==z.accession];prev=(same if len(same) else prev).sort_values(['end','filed','rank'],ascending=[False,False,True])
    if prev.empty:continue
    y=prev.iloc[0];value=x.val-y.val;method='same_document_cumulative_difference' if x.accn==y.accn else 'cross_document_cumulative_difference'
    if x.tag!=y.tag:method+='_alias_bridge'
    start=(pd.Timestamp(y.end)+pd.Timedelta(days=1)).strftime('%Y-%m-%d');base.update(prior_accession=y.accn,prior_tag=y.tag,prior_value=y.val,current_cumulative=x.val,prior_start=y.start,current_cumulative_start=x.start,fiscal_start_bridge_review_required=y.start!=x.start)
  base.update(value=value,method=method,tag=x.tag,start=start,validation_scope='source_component_identity_verified' if x.tag=='OperatingProfitFromStatementComponents' else 'matched_total_components_not_original_statement_reviewed' if x.tag=='OperatingCashFlowTotalFromBothComponents' else 'SEC_structured_fact_not_statement_certified');rows.append(base)
q=pd.DataFrame(rows).sort_values(['filed','accepted','accession']).drop_duplicates(['ticker','metric','end']);q=q[q.end>='2020-01-01'];q.to_csv(D/'quarterly_metrics_verified_lineage.csv',index=False)
panel=q.pivot(index=['ticker','end'],columns='metric',values='value').reset_index().sort_values(['ticker','end'])
for col in M:
 if col not in panel:panel[col]=np.nan
panel['gross_profit_method']=np.where(panel.gross_profit.notna(),'reported','unavailable');mask=panel.gross_profit.isna()&panel.revenue.notna()&panel.cost_of_revenue.notna();panel.loc[mask,'gross_profit']=panel.loc[mask,'revenue']-panel.loc[mask,'cost_of_revenue'];panel.loc[mask,'gross_profit_method']='derived_revenue_minus_cost_mapping_provisional'
for m,n in [('gross_margin','gross_profit'),('operating_margin','operating_income'),('ocf_to_revenue','operating_cash_flow'),('inventory_to_quarter_revenue','inventory')]:panel[m]=panel[n]/panel.revenue.where(panel.revenue>0)
for col in ['revenue','inventory','operating_cash_flow']:
 panel[col+'_yoy']=np.nan
 for t,g in panel.groupby('ticker'):
  for i,x in g.iterrows():
   delta=(pd.Timestamp(x.end)-pd.to_datetime(g.end)).dt.days;old=g[delta.between(350,380)]
   if len(old)==1 and pd.notna(x[col]) and pd.notna(old.iloc[0][col]) and old.iloc[0][col]>0:panel.loc[i,col+'_yoy']=x[col]/old.iloc[0][col]-1
panel.to_csv(D/'company_quarter_panel_current.csv',index=False)
expected=f[f.form.isin(['10-Q','10-K'])&(~f.ticker.isin(['GFS','SNDK']))&(f.report_date>='2020-01-01')].sort_values('filed').drop_duplicates(['ticker','report_date'])[['ticker','report_date']].rename(columns={'report_date':'end'})
e=expected.merge(panel,on=['ticker','end'],how='left',validate='one_to_one');missing=[];cov=[]
for t,g in e.groupby('ticker'):
 row={'ticker':t,'expected_observed_filings':len(g)}
 for m in ['revenue','inventory','operating_income','operating_cash_flow','capex_strict']:
  row[m+'_available']=int(g[m].notna().sum());row[m+'_coverage']=g[m].notna().mean()
  for _,x in g[g[m].isna()].iterrows():missing.append({'ticker':t,'end':x.end,'metric':m,'status':'open_public_source_or_accounting_scope','action':'original_statement_needed_or_incomparable_scope'})
 cov.append(row)
pd.DataFrame(cov).to_csv(D/'filing_denominator_coverage_current.csv',index=False);pd.DataFrame(missing).to_csv(D/'remaining_missing_metrics_current.csv',index=False)
# Audit every retained cumulative difference arithmetically, not just 20 samples.
calc=q[q.method.str.contains('difference')].copy();calc['arithmetic_pass']=abs(calc.value-(calc.current_cumulative-calc.prior_value))<.01;raw_filing_dates=a.groupby('accn').filed.max().to_dict();raw_filing_dates.update(f.set_index('accession').filed.to_dict());calc['prior_source_filed_date']=calc.prior_accession.map(raw_filing_dates).fillna('9999');calc['prior_disclosure_time_valid']=calc.prior_source_filed_date<=calc.filed;calc['timing_check_scope']='SEC-source filing date; intraday not independently certified'
calc.to_csv(P/'all_quarter_difference_checks.csv',index=False)
versions=a[a.tag.isin(sum(M.values(),[]))&(a.unit=='USD')].groupby(['ticker','tag','start','end']).agg(distinct_values=('val','nunique'),versions=('val','size')).reset_index();versions[versions.distinct_values>1].to_csv(P/'revision_candidates_full.csv',index=False)
status={'core_filing_periods':len(e),'four_metric_complete':int(e[['revenue','inventory','operating_income','operating_cash_flow']].notna().all(axis=1).sum()),'five_metric_complete':int(e[['revenue','inventory','operating_income','operating_cash_flow','capex_strict']].notna().all(axis=1).sum()),'missing_cells':len(missing),'issuer_sec_context_checks':len(sourcechecks),'issuer_sec_matches':sum(x['pass'] for x in sourcechecks),'kla_identity_periods':len(deriv),'kla_identity_passes':sum(x['identity_pass'] for x in deriv),'cumulative_arithmetic_checks':len(calc),'cumulative_arithmetic_passes':int(calc.arithmetic_pass.sum()),'quarters_by_method':q.method.value_counts().to_dict()}
(P/'financial_validation_summary.json').write_text(json.dumps(status,indent=2));assert not q.duplicated(['ticker','metric','end']).any();assert calc.arithmetic_pass.all();assert (q.filed<='2026-10-05').all();con=sqlite3.connect(D/'research.sqlite');panel.to_sql('quarter_panel_current',con,if_exists='replace',index=False);q.to_sql('metrics_current_lineage',con,if_exists='replace',index=False);con.close();print(json.dumps(status,indent=2));print(pd.DataFrame(missing).groupby(['ticker','metric']).size().to_string())
