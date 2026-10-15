import pathlib,pandas as pd,json
P=pathlib.Path(__file__).resolve().parent.parent;a=pd.read_csv(P/'selected_facts_all_versions.csv');url='https://www.sec.gov/Archives/edgar/data/723125/000072312525000028/mu-20250828.htm';checks=[]
for metric,value in [('revenue',37378000000),('gross_profit',14873000000),('operating_income',9770000000)]:
 z=a[(a.ticker=='MU')&(a.metric==metric)&(a.end=='2025-08-28')&(a.accn=='0000723125-25-000028')&(a.duration.between(330,380))]
 checks.append({'ticker':'MU','period_end':'2025-08-28','metric':metric,'statement_value_usd':value,'raw_matched_values':';'.join(str(x) for x in z.val.unique()),'pass':bool((z.val==value).any()),'source_url':url,'method':'manual comparison against official SEC HTML retrieved through web tool; USD millions converted to USD','scope':'annual source spot-check, not quarterly certification'})
pd.DataFrame(checks).to_csv(P/'supplement/statement_spotchecks.csv',index=False);assert all(x['pass'] for x in checks);print('3 Micron annual statement spot-checks passed')
