import pathlib,urllib.request,json,time,hashlib,concurrent.futures
import pandas as pd
P=pathlib.Path(__file__).resolve().parent;R=P.parent.parent/'semiconductor_data_audit';jobs=[]
f=pd.read_csv(R/'filing_index.csv').fillna('')
for _,r in f[(f.ticker=='KLAC')&(f.form.isin(['10-Q','10-K']))].iterrows():jobs.append({'ticker':r.ticker,'accession':r.accession,'form':r.form,'report_date':r.report_date,'filed':r.filed,'url':f'https://ir.kla.com/sec-filings/all-sec-filings/content/{r.accession}/{r.document_url.split("/")[-1]}','filename':r.accession+'.html','source_type':'issuer_sec_copy'})
coverage=pd.read_csv(R/'company_coverage.csv');exchange={'MU':'NASDAQ','SNDK':'NASDAQ','NVDA':'NASDAQ','AMD':'NASDAQ','AVGO':'NASDAQ','QCOM':'NASDAQ','MRVL':'NASDAQ','MPWR':'NASDAQ','SWKS':'NASDAQ','QRVO':'NASDAQ','SLAB':'NASDAQ','SYNA':'NASDAQ','CRUS':'NASDAQ','TXN':'NASDAQ','ADI':'NASDAQ','MCHP':'NASDAQ','ON':'NASDAQ','INTC':'NASDAQ','AMAT':'NASDAQ','LRCX':'NASDAQ','KLAC':'NASDAQ','TER':'NASDAQ','ONTO':'NYSE','ACLS':'NASDAQ','COHU':'NASDAQ','AMKR':'NASDAQ','GFS':'NASDAQ'}
for t in coverage.ticker:
 years=[2025]
 if t in ['SLAB','NVDA','QCOM','LRCX']:years=list(range(2020,2026))
 if t=='SYNA':years=[2020,2025]
 for year in years:jobs.append({'ticker':t,'form':'annual_report','report_date':str(year),'filed':'unknown_until_document_verified','url':f'https://www.annualreports.com/HostedData/AnnualReportArchive/{t[0].lower()}/{exchange[t]}_{t}_{year}.pdf','filename':f'{t}_{year}_annual.pdf','source_type':'public_secondary_filing_copy'})
# Primary issuer filing PDFs found in official investor resources.
jobs.append({'ticker':'LRCX','form':'10-K','report_date':'2025-06-29','filed':'2025-08-11','url':'https://filecache.investorroom.com/mr5ir_lamresearch2/1461/download/LAM%2BRESEARCH%2BCORP_BOOKMARKS_2025_V1.pdf','filename':'LRCX_2025_issuer.pdf','source_type':'issuer_annual_report'})
results=[]
def get(j):
 path=P/'documents'/j['filename'];r=dict(j)
 try:
  b=path.read_bytes() if path.exists() else urllib.request.urlopen(urllib.request.Request(j['url'],headers={'User-Agent':'CapstoneResearch/1.0','Accept-Encoding':'identity'}),timeout=25).read()
  valid=b.startswith(b'%PDF') if path.suffix=='.pdf' else (b'ix:nonFraction' in b or b'ix:nonfraction' in b)
  if not valid:raise ValueError('response not expected PDF/inline-XBRL filing')
  path.write_bytes(b);r.update(status='downloaded',bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),local_path=str(path));print(j['ticker'],j['filename'],'OK',flush=True)
 except Exception as e:r.update(status='failed',error=str(e));print(j['ticker'],j['filename'],'FAILED',str(e),flush=True)
 return r
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
 for r in ex.map(get,jobs):results.append(r)
(P/'document_manifest.json').write_text(json.dumps(results,indent=2));print('Downloaded',sum(x['status']=='downloaded' for x in results),'of',len(results),flush=True)
