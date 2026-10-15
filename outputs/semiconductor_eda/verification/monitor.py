"""One-shot public SEC monitor. Does not schedule itself or send external messages."""
import pathlib,json,urllib.request,hashlib,datetime,time,argparse
P=pathlib.Path(__file__).resolve().parent;R=P.parent.parent/'semiconductor_data_audit';state=P/'monitor_state.json';history=P/'monitor_runs';history.mkdir(exist_ok=True);snapshot=P/'monitor_snapshots';snapshot.mkdir(exist_ok=True)
prior=json.loads(state.read_text()) if state.exists() else {};companies=json.loads((R/'audit_summary.json').read_text());import csv
coverage=list(csv.DictReader((R/'company_coverage.csv').open()));results=[];nextstate=dict(prior)
for r in coverage:
 t=r['ticker'];cik=int(r['cik']);url=f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json'
 try:
  b=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CapstoneResearch/1.0'}),timeout=15).read();d=json.loads(b)
  if 'facts' not in d or int(d['cik'])!=cik:raise ValueError('schema/issuer validation failed')
  sha=hashlib.sha256(b).hexdigest();old=prior.get(t,{}).get('sha256');baseline=P/'fresh'/f'{t}_companyfacts.json'
  if old is None and baseline.exists():old=hashlib.sha256(baseline.read_bytes()).hexdigest()
  changed=old!=sha;counts={k:len(v) for k,v in d['facts'].items()};last=max((x.get('filed','') for ns in d['facts'].values() for tag in ns.values() for vs in tag['units'].values() for x in vs),default='')
  if changed or old is None:(snapshot/f'{t}_{sha}.json').write_bytes(b)
  nextstate[t]={'sha256':sha,'last_filed':last,'concept_counts':counts};results.append({'ticker':t,'status':'changed' if changed else 'unchanged','sha256':sha,'last_filed':last,'schema_check':'pass'})
 except Exception as e:results.append({'ticker':t,'status':'failed','error':str(e)})
 time.sleep(.15)
now=datetime.datetime.now(datetime.timezone.utc).isoformat();run={'executed_at_utc':now,'scheduled':False,'notifications_sent':False,'results':results,'changes':sum(x['status']=='changed' for x in results),'failures':sum(x['status']=='failed' for x in results)};state.write_text(json.dumps(nextstate,indent=2));(history/(now.replace(':','-')+'.json')).write_text(json.dumps(run,indent=2));(P/'monitor_latest_run.json').write_text(json.dumps(run,indent=2));print(json.dumps({'changes':run['changes'],'failures':run['failures'],'issuers':len(results),'scheduled':False},indent=2))
