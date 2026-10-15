import pathlib,pandas as pd,json,urllib.request,hashlib,concurrent.futures,threading,time
P=pathlib.Path(__file__).resolve().parent;f=pd.read_csv(P.parent.parent/'semiconductor_data_audit/filing_index.csv').fillna('');c=pd.read_csv(P.parent.parent/'semiconductor_data_audit/company_coverage.csv');ciks=c.set_index('ticker').cik.to_dict();stop=threading.Event();progress=0;lock=threading.Lock();results=[]
def get(pair):
 global progress
 _,r=pair;name=r.accession+'.html';p=P/'documents'/name;u=f"https://cdn.yahoofinance.com/prod/sec-filings/{int(ciks[r.ticker]):010d}/{r.accession.replace('-','')}/{r.document_url.split('/')[-1]}";j={'ticker':r.ticker,'accession':r.accession,'form':r.form,'report_date':r.report_date,'filed':r.filed,'url':u,'filename':name,'local_path':str(p),'source_type':'public_SEC_document_mirror_unlicensed_for_redistribution'}
 try:
  if stop.is_set() and not p.exists():raise ValueError('host circuit breaker after 429; not requested')
  b=p.read_bytes() if p.exists() else urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'CapstoneResearch/1.0','Accept-Encoding':'identity'}),timeout=15).read()
  if b'ix:nonFraction' not in b and b'ix:nonfraction' not in b:raise ValueError('not validated inline-XBRL document')
  p.write_bytes(b);j.update(status='downloaded',bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
 except Exception as e:
  if '429' in str(e):stop.set()
  j.update(status='failed',error=str(e))
 with lock:
  progress+=1
  if progress%25==0:print('Document requests processed',progress,'of',len(f),flush=True)
 time.sleep(.15);return j
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
 for j in ex.map(get,list(f.iterrows())):
  results.append(j)
  if len(results)%50==0:(P/'mirror_document_checks.json').write_text(json.dumps(results,indent=2))
(P/'mirror_document_checks.json').write_text(json.dumps(results,indent=2));m=json.loads((P/'document_manifest.json').read_text());keys={x.get('filename') for x in m if x.get('status')=='downloaded'};m.extend(x for x in results if x['filename'] not in keys);(P/'document_manifest.json').write_text(json.dumps(m,indent=2));print('Mirror corpus',sum(x['status']=='downloaded' for x in results),'of',len(results),flush=True)
