import json,pathlib,urllib.request,hashlib,concurrent.futures
import pandas as pd
P=pathlib.Path(__file__).resolve().parent;(P/'fresh').mkdir(exist_ok=True);R=P.parent.parent/'semiconductor_data_audit';c=pd.read_csv(R/'company_coverage.csv');jobs=[(r.ticker,int(r.cik)) for _,r in c.iterrows()];checks=[]
def get(j):
 t,cik=j;url=f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json';old=R/'raw'/f'{t}_companyfacts.json';dest=P/'fresh'/old.name
 try:
  b=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CapstoneResearch/1.0','Accept-Encoding':'identity'}),timeout=25).read();d=json.loads(b);dest.write_bytes(b);return {'ticker':t,'url':url,'status':'downloaded','changed':hashlib.sha256(b).hexdigest()!=hashlib.sha256(old.read_bytes()).hexdigest(),'sha256':hashlib.sha256(b).hexdigest()}
 except Exception as e:return {'ticker':t,'url':url,'status':'failed','error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:checks=list(ex.map(get,jobs))
(P/'fresh_download_checks.json').write_text(json.dumps(checks,indent=2));print('Refreshed',sum(x['status']=='downloaded' for x in checks),'changed',sum(x.get('changed',False) for x in checks),flush=True)
# Preserve all as-filed facts, all units/taxonomies, not just headline tag aliases.
rows=[]
for t,cik in jobs:
 path=P/'fresh'/f'{t}_companyfacts.json'
 if not path.exists():path=R/'raw'/path.name
 d=json.loads(path.read_text())
 for ns,tags in d['facts'].items():
  for tag,concept in tags.items():
   for unit,vs in concept['units'].items():
    for x in vs:
     if x.get('end','')>='2019-01-01' and x.get('filed','')<='2026-10-05':rows.append({'ticker':t,'taxonomy':ns,'tag':tag,'unit':unit,**x})
pd.DataFrame(rows).to_csv(P/'all_fact_versions.csv',index=False)
# Earnings-related filing candidates; timestamp is SEC dissemination, not issuer release timestamp.
events=[]
for t,cik in jobs:
 s=json.loads((R/'raw'/f'{t}_submissions.json').read_text());chunks=[s['filings']['recent']]
 for ref in s['filings'].get('files',[]):
  path=R/'raw'/ref['name']
  if path.exists():chunks.append(json.loads(path.read_text()))
 for r in chunks:
  for i,form in enumerate(r['form']):
   items=r.get('items',['']*len(r['form']))[i];date=r['filingDate'][i]
   if form=='8-K' and '2.02' in str(items) and '2020-01-01'<=date<='2026-10-05':
    acc=r['accessionNumber'][i];events.append({'ticker':t,'accession':acc,'filed':date,'accepted':r.get('acceptanceDateTime',['']*len(r['form']))[i],'items':items,'document_url':f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-','')}/{r['primaryDocument'][i]}",'timing_status':'SEC_filing_timestamp_not_certified_first_public_release'})
pd.DataFrame(events).drop_duplicates(['ticker','accession']).to_csv(P/'earnings_filing_candidates.csv',index=False);print('All fact rows',len(rows),'earnings candidates',len(events),flush=True)
