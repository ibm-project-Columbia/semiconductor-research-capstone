import pathlib,json,urllib.request,hashlib,time
P=pathlib.Path(__file__).resolve().parent;m=json.loads((P/'document_manifest.json').read_text());jobs=[('SLAB','2022','https://investor.silabs.com/static-files/92ed5d3b-23d0-4c07-8804-6a4f2119efad'),('SLAB','2021','https://investor.silabs.com/static-files/17654a3e-73d5-43d5-b118-5006e906dfdc'),('SYNA','2020','https://investor.synaptics.com/static-files/8c5f5d59-70c8-4484-a2ce-fc314844b7df')]
for t,y,u in jobs:
 p=P/'documents'/f'{t}_{y}_official.pdf';j={'ticker':t,'report_date':y,'form':'annual_report','filed':'verify_document','url':u,'local_path':str(p),'filename':p.name,'source_type':'issuer_annual_report'}
 try:
  b=p.read_bytes() if p.exists() else urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'CapstoneResearch/1.0'}),timeout=30).read()
  if not b.startswith(b'%PDF'):raise ValueError('not PDF')
  p.write_bytes(b);j.update(status='downloaded',bytes=len(b),sha256=hashlib.sha256(b).hexdigest());print(t,y,'OK',flush=True)
 except Exception as e:j.update(status='failed',error=str(e));print(t,y,str(e),flush=True)
 m.append(j);time.sleep(.4)
(P/'document_manifest.json').write_text(json.dumps(m,indent=2))
