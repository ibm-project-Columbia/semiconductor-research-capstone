import pathlib,urllib.request,json,time,datetime
import pandas as pd,numpy as np
P=pathlib.Path(__file__).resolve().parent;(P/'price_raw').mkdir(exist_ok=True)
tickers=pd.read_csv(P.parent/'semiconductor_data_audit/company_coverage.csv').ticker.tolist()+['SOXX','SPY'];bars=[];events=[];checks=[]
end=int(datetime.datetime(2026,10,6,tzinfo=datetime.timezone.utc).timestamp())
for t in tickers:
 u=f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1577836800&period2={end}&interval=1d&events=div%2Csplits';path=P/'price_raw'/f'{t}.json'
 try:
  b=path.read_bytes() if path.exists() else urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'CapstoneResearch/1.0'}),timeout=15).read();d=json.loads(b);x=d['chart']['result'][0];path.write_bytes(b);quotes=x['indicators']['quote'][0];adj=x['indicators'].get('adjclose',[{}])[0].get('adjclose',[]);bad=0;future=0
  for i,ts in enumerate(x['timestamp']):
   date=datetime.datetime.fromtimestamp(ts,datetime.timezone.utc).strftime('%Y-%m-%d')
   if date>'2026-10-05':future+=1;continue
   z={'ticker':t,'date':date,**{k:v[i] for k,v in quotes.items()},'adjusted_close':adj[i] if len(adj)>i else None};bars.append(z)
   if any(z.get(k) is None for k in ['open','high','low','close']):bad+=1
   elif z['low']>min(z['open'],z['close']) or z['high']<max(z['open'],z['close']) or z['high']<z['low']:bad+=1
  for typ,ev in x.get('events',{}).items():
   for e in ev.values():events.append(dict(ticker=t,event_type=typ,**e))
  dates=[z['date'] for z in bars if z['ticker']==t];checks.append({'ticker':t,'bars':len(dates),'first':min(dates),'last':max(dates),'null_or_ohlc_flags':bad,'future_rows_excluded':future,'events':sum(z['ticker']==t for z in events),'status':'research_only_license_unverified'});print(t,len(dates),bad,flush=True);time.sleep(.2)
 except Exception as e:checks.append({'ticker':t,'status':'failed','error':str(e)});print(t,str(e),flush=True)
pd.DataFrame(bars).to_csv(P/'daily_prices_research_only.csv',index=False);pd.DataFrame(events).to_csv(P/'corporate_actions_research_only.csv',index=False);pd.DataFrame(checks).to_csv(P/'price_quality.csv',index=False)
