import urllib.request,json,pathlib
P=pathlib.Path(__file__).resolve().parent;out=[]
urls={'edgartools':'https://api.github.com/repos/dgunning/edgartools','qlib':'https://api.github.com/repos/microsoft/qlib','lean':'https://api.github.com/repos/QuantConnect/Lean','micron_ir_annual':'https://investors.micron.com/static-files/7a1f8c6f-1ce9-4efe-bc6e-722b6b9c4550','yahoo_mu_chart_probe':'https://query1.finance.yahoo.com/v8/finance/chart/MU?period1=1577836800&period2=1791244800&interval=1d&events=div%2Csplits'}
for name,url in urls.items():
 try:
  b=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CapstoneResearch/1.0'}),timeout=20).read()
  if name in ['edgartools','qlib','lean']:
   d=json.loads(b); rec={'name':name,'url':d['html_url'],'license':d.get('license'),'default_branch':d['default_branch'],'pushed_at':d['pushed_at'],'bytes':len(b)};(P/(name+'_github_metadata.json')).write_bytes(b)
   u='https://raw.githubusercontent.com/'+d['full_name']+'/'+d['default_branch']+'/README.md'
   readme=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'CapstoneResearch/1.0'}),timeout=20).read();(P/(name+'_README_reference.md')).write_bytes(readme)
  elif name=='micron_ir_annual':
   if not b.startswith(b'%PDF'):raise ValueError('not PDF')
   (P/'MU_2025_10K_issuer.pdf').write_bytes(b);rec={'name':name,'url':url,'status':'downloaded_pdf','bytes':len(b)}
  else:
   d=json.loads(b);x=d['chart']['result'][0];(P/'MU_price_probe.json').write_bytes(b);rec={'name':name,'url':url,'status':'downloaded_unvalidated','bars':len(x['timestamp']),'note':'Research probe only; license, adjustments and event alignment not validated.'}
  out.append(rec)
 except Exception as e:out.append({'name':name,'url':url,'error':str(e)})
(P/'external_source_checks.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
