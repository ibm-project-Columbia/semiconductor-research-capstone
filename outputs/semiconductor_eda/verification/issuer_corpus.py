import pathlib,pandas as pd,json,urllib.request,hashlib,time,concurrent.futures
P=pathlib.Path(__file__).resolve().parent;f=pd.read_csv(P.parent.parent/'semiconductor_data_audit/filing_index.csv').fillna('');domains={'AMD':'ir.amd.com','INTC':'www.intc.com','MCHP':'ir.microchip.com','ACLS':'ir.axcelis.com','ONTO':'investors.ontoinnovation.com','COHU':'ir.cohu.com','AMAT':'ir.appliedmaterials.com','TXN':'investor.ti.com','ADI':'investor.analog.com','TER':'investors.teradyne.com','MU':'investors.micron.com','QCOM':'investor.qualcomm.com','NVDA':'investor.nvidia.com','LRCX':'investor.lamresearch.com','AVGO':'investors.broadcom.com','MRVL':'investor.marvell.com','MPWR':'ir.monolithicpower.com','SWKS':'investors.skyworksinc.com','QRVO':'ir.qorvo.com','SLAB':'investor.silabs.com','SYNA':'investor.synaptics.com','AMKR':'ir.amkor.com','ON':'investor.onsemi.com','CRUS':'investor.cirrus.com','SNDK':'investor.sandisk.com','GFS':'investors.gf.com'}
jobs=[]
for t,domain in domains.items():
 z=f[(f.ticker==t)&f.form.isin(['10-K','20-F'])].sort_values('filed',ascending=False)
 if z.empty:continue
 r=z.iloc[0];url=f'https://{domain}/sec-filings/all-sec-filings/content/{r.accession}/{r.document_url.split("/")[-1]}'
 jobs.append({'ticker':t,'url':url,'accession':r.accession,'form':r.form,'report_date':r.report_date,'filed':r.filed,'filename':r.accession+'.html','source_type':'issuer_sec_copy_candidate'})
results=[]
def get(j):
 p=P/'documents'/j['filename'];j=dict(j);j['local_path']=str(p)
 try:
  b=p.read_bytes() if p.exists() else urllib.request.urlopen(urllib.request.Request(j['url'],headers={'User-Agent':'CapstoneResearch/1.0'}),timeout=12).read()
  if b'ix:nonFraction' not in b and b'ix:nonfraction' not in b:raise ValueError('not verified inline-XBRL body; template not supported')
  p.write_bytes(b);j.update(status='downloaded',bytes=len(b),sha256=hashlib.sha256(b).hexdigest());print(j['ticker'],'BODY_OK',flush=True)
 except Exception as e:j.update(status='failed',error=str(e));print(j['ticker'],'body unavailable',flush=True)
 return j
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:results=list(ex.map(get,jobs))
m=json.loads((P/'document_manifest.json').read_text());m.extend(results);(P/'document_manifest.json').write_text(json.dumps(m,indent=2));print('Additional bodies',sum(x['status']=='downloaded' for x in results),flush=True)
