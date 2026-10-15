import urllib.request,json,time,csv,pathlib,datetime
P=pathlib.Path(__file__).resolve().parent
companies=[('MU',723125,'Memory'),('SNDK',2023554,'Memory-short-history'),('NVDA',1045810,'Fabless'),('AMD',2488,'Fabless'),('AVGO',1730168,'Diversified'),('QCOM',804328,'Fabless'),('MRVL',1835632,'Fabless'),('MPWR',1280452,'Analog'),('SWKS',4127,'RF'),('QRVO',1604778,'RF'),('SLAB',1038074,'Analog'),('SYNA',817720,'Fabless'),('CRUS',772406,'Fabless'),('TXN',97476,'Analog'),('ADI',6281,'Analog'),('MCHP',827054,'MCU'),('ON',1097864,'Integrated'),('INTC',50863,'Integrated'),('GFS',1709048,'Foundry-review'),('AMAT',6951,'Equipment'),('LRCX',707549,'Equipment'),('KLAC',319201,'Equipment'),('TER',97210,'Test-equipment'),('ONTO',704532,'Equipment'),('ACLS',1113232,'Equipment'),('COHU',21535,'Test-equipment'),('AMKR',1047127,'Packaging')]
metrics={'revenue':['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet','RevenueFromContractWithCustomerIncludingAssessedTax'],'inventory':['InventoryNet'],'operating_income':['OperatingIncomeLoss'],'gross_profit':['GrossProfit'],'operating_cash_flow':['NetCashProvidedByUsedInOperatingActivities'],'capex':['PaymentsToAcquirePropertyPlantAndEquipment']}
errors=[]; rows=[]; factsrows=[]; filings=[]
def fetch(url,path):
 if path.exists():return json.loads(path.read_text())
 req=urllib.request.Request(url,headers={'User-Agent':'CapstoneDataFeasibilityResearch/1.0','Accept-Encoding':'identity'})
 for attempt in range(3):
  try:
   b=urllib.request.urlopen(req,timeout=20).read();d=json.loads(b);path.write_bytes(b);time.sleep(.3);return d
  except Exception:
   if attempt==2:raise
   time.sleep(2)
for ticker,cik,group in companies:
 try:
  s=fetch(f'https://data.sec.gov/submissions/CIK{cik:010d}.json',P/'raw'/f'{ticker}_submissions.json')
  d=fetch(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json',P/'raw'/f'{ticker}_companyfacts.json')
  r=s['filings']['recent']; chunks=[r]
  for a in s['filings'].get('files',[]):
   if a.get('filingTo','')>='2020-01-01': chunks.append(fetch('https://data.sec.gov/submissions/'+a['name'],P/'raw'/a['name']))
  fs={}
  for chunk in chunks:
   for i,form in enumerate(chunk['form']):
    date=chunk['filingDate'][i]
    if form in ['10-K','10-Q','10-K/A','10-Q/A','20-F','20-F/A'] and '2020-01-01'<=date<='2026-10-05':
     acc=chunk['accessionNumber'][i];fs[acc]={'ticker':ticker,'accession':acc,'form':form,'filed':date,'report_date':chunk['reportDate'][i],'accepted':chunk.get('acceptanceDateTime',['']*len(chunk['form']))[i],'document_url':f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-','')}/{chunk['primaryDocument'][i]}"}
  filings.extend(fs.values()); tags=d['facts'].get('us-gaap',{});row={'ticker':ticker,'name':s['name'],'group_provisional':group,'cik':cik,'sec_tickers':';'.join(s.get('tickers',[])),'sic':s.get('sic'),'sic_description':s.get('sicDescription'),'annual_quarterly_filings':len(fs),'latest_filing':max([x['filed'] for x in fs.values()],default=''),'us_gaap_concepts':len(tags)}
  for metric,candidates in metrics.items():
   rr=[]
   for tag in candidates:
    for unit,values in tags.get(tag,{}).get('units',{}).items():
     for f in values:
      if unit=='USD' and f.get('end','')>='2020-01-01' and f.get('filed','')<='2026-10-05' and f.get('form') in ['10-K','10-Q','10-K/A','10-Q/A']:
       v={'ticker':ticker,'metric':metric,'tag':tag,'unit':unit,**f};rr.append(v);factsrows.append(v)
   row[metric+'_period_ends']=len(set(x['end'] for x in rr));row[metric+'_latest_end']=max([x['end'] for x in rr],default='')
  rows.append(row);print(ticker,'OK',len(fs),row['revenue_period_ends'],flush=True)
 except Exception as e:errors.append({'ticker':ticker,'error':str(e)});print(ticker,'FAILED',str(e),flush=True)
def write(name,records):
 if not records:return
 fields=list(dict.fromkeys(k for r in records for k in r))
 with (P/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(records)
write('company_coverage.csv',rows);write('filing_index.csv',filings);write('financial_facts_raw.csv',factsrows)
(P/'audit_summary.json').write_text(json.dumps({'as_of':'2026-10-05','companies_downloaded':len(rows),'filings':len(filings),'raw_fact_rows':len(factsrows),'errors':errors,'limitations':['Coverage counts distinct period ends, not validated standalone quarterly observations.','Metric aliases require manual review; YTD cash flow must be converted to standalone quarters.','Subsector classification provisional. Current-company universe has survivorship bias.','Raw filing document URLs collected, bodies not downloaded. Market prices not yet validated.']},indent=2))
