import urllib.request,pathlib,json,re,time
from bs4 import BeautifulSoup
P=pathlib.Path(__file__).resolve().parent;mf=json.loads((P/'document_manifest.json').read_text());new=[]
pages={'SLAB':'https://investor.silabs.com/financials/annual-reports-proxies','NVDA':'https://investor.nvidia.com/financial-info/financial-reports/default.aspx','QCOM':'https://investor.qualcomm.com/financial-info-sec-filings/proxy-annual-meeting/default.aspx'}
jobs=[('SYNA','2020','https://investor.synaptics.com/static-files/8c5f5d59-70c8-4484-a2ce-fc314844b7df'),('NVDA','2025','https://s201.q4cdn.com/141608511/files/doc_financials/2025/annual/NVIDIA-2025-Annual-Report.pdf')]
for t,u in pages.items():
 try:
  b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'CapstoneResearch/1.0'}),timeout=20).read();(P/'evidence'/f'{t}_annual_index.html').write_bytes(b);s=BeautifulSoup(b,'lxml')
  for x in s.find_all('a',href=True):
   h=x['href'];label=x.get_text(' ',strip=True);combo=h+' '+label
   if any(str(y) in combo for y in range(2020,2027)) and ('Annual Report' in label or 'annual-report' in h.lower() or ('annual' in h.lower() and '.pdf' in h.lower())):
    if h.startswith('//'):h='https:'+h
    elif h.startswith('/'):h=urllib.parse.urljoin(u,h)
    year=next((str(y) for y in range(2020,2027) if str(y) in combo),'unknown');jobs.append((t,year,h))
 except Exception as e:new.append({'ticker':t,'url':u,'status':'index_failed','error':str(e)})
seen=set()
for t,year,u in jobs:
 if (t,u) in seen:continue
 seen.add((t,u));name=f'{t}_{year}_issuer_'+str(len(seen))+'.pdf';p=P/'documents'/name;j={'ticker':t,'url':u,'filename':name,'local_path':str(p),'form':'annual_report','report_date':year,'filed':'verify_document','source_type':'issuer_annual_report'}
 try:
  b=p.read_bytes() if p.exists() else urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'CapstoneResearch/1.0'}),timeout=20).read()
  if not b.startswith(b'%PDF'):raise ValueError('not PDF')
  p.write_bytes(b);j.update(status='downloaded',bytes=len(b));print(t,year,'OK',flush=True)
 except Exception as e:j.update(status='failed',error=str(e));print(t,year,'FAILED',str(e),flush=True)
 new.append(j);time.sleep(.5)
mf.extend(new);(P/'document_manifest.json').write_text(json.dumps(mf,indent=2));print('new primary PDF documents',sum(j.get('status')=='downloaded' for j in new),flush=True)
