"""Classify observed version differences without asserting that every change is a restatement."""
import pathlib,pandas as pd,json
P=pathlib.Path(__file__).resolve().parent;D=P.parent
raw=pd.read_csv(P/'all_fact_versions.csv',low_memory=False).fillna('');f=pd.read_csv(D.parent/'semiconductor_data_audit/filing_index.csv').fillna('');urls=f.set_index('accession').document_url.to_dict();tags=['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet','InventoryNet','OperatingIncomeLoss','NetCashProvidedByUsedInOperatingActivities','NetCashProvidedByUsedInOperatingActivitiesContinuingOperations','PaymentsToAcquirePropertyPlantAndEquipment','PaymentsToAcquireProductiveAssets'];r=raw[(raw.unit=='USD')&raw.tag.isin(tags)];rows=[]
for key,g in r.groupby(['ticker','tag','start','end']):
 if g.val.nunique()<2:continue
 g=g.sort_values(['filed','accn']);first=g.iloc[0];last=g.iloc[-1];delta=last.val-first.val
 rows.append(dict(zip(['ticker','tag','start','end'],key),first_observed_value=first.val,last_observed_value=last.val,delta_usd=delta,relative_change=delta/abs(first.val) if first.val else None,unique_values=g.val.nunique(),first_filed=first.filed,last_filed=last.filed,first_accession=first.accn,last_accession=last.accn,first_source_url=urls.get(first.accn,''),last_source_url=urls.get(last.accn,''),classification='multiple_values_final_equals_initial' if delta==0 else 'rounding_candidate_requires_context' if abs(delta)<=1000 else 'material_value_difference_requires_statement_review',restatement_certified=False))
ledger=pd.DataFrame(rows);ledger.to_csv(P/'revision_review_ledger.csv',index=False)
print('Revision ledger contexts',len(ledger),'classification',ledger.classification.value_counts().to_dict())
# Keep chronology evidence separately from certification of accounting scope.
line=pd.read_csv(D/'quarterly_metrics_current_lineage.csv').fillna('');sessiondates=sorted(pd.read_csv(D/'daily_prices_screened_research_only.csv').query("ticker=='SPY'").date.unique());out=[]
for _,x in line.iterrows():
 accepted=x.accepted;date=pd.Timestamp(accepted).tz_convert('America/New_York').strftime('%Y-%m-%d') if accepted else x.filed
 eligible=next((d for d in sessiondates if d>max(date,x.filed)), '')
 out.append({'ticker':x.ticker,'metric':x.metric,'fiscal_end':x.end,'accession':x.accession,'filed':x.filed,'accepted':accepted,'earliest_supported_session':eligible,'eligibility_rule':'strictly_after_both_filing_date_and_acceptance_local_date','future_session_available':bool(eligible),'accounting_scope_certified':False})
pd.DataFrame(out).to_csv(P/'as_of_eligibility.csv',index=False)
