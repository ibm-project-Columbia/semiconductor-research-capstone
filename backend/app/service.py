import sqlite3, json, re, hashlib
from datetime import datetime
from contextlib import contextmanager
from zoneinfo import ZoneInfo
from fastapi import HTTPException

CORE_METRICS = ['revenue','inventory','operating_income','operating_cash_flow','capex_strict']
class Service:
    def __init__(self, path):
        self.path = str(path)
        with self.db() as c:
            self.meta = {r['key']:json.loads(r['value']) for r in c.execute('SELECT * FROM metadata')}
    @contextmanager
    def db(self):
        c=sqlite3.connect('file:'+self.path+'?mode=ro',uri=True)
        c.row_factory=sqlite3.Row
        try:
            if hasattr(self,'meta'):
                row=c.execute("SELECT value FROM metadata WHERE key='snapshot_id'").fetchone()
                if not row or json.loads(row['value'])!=self.meta['snapshot_id']:
                    raise HTTPException(409,'Snapshot changed; restart the service before querying or creating tasks')
            yield c
        finally:
            c.close()
    def validate(self,ticker,asof):
        ticker=ticker.upper()
        if asof>self.meta['cutoff']: raise HTTPException(422,'Date exceeds frozen snapshot cutoff '+self.meta['cutoff'])
        with self.db() as c: r=c.execute('SELECT * FROM companies WHERE ticker=?',(ticker,)).fetchone()
        if not r: raise HTTPException(404,'Unknown company')
        if not r['core']: raise HTTPException(422,'Company excluded from comparable US-GAAP core sample')
        return ticker
    def eligible(self,c,acc,asof,fallback=None):
        f=c.execute('SELECT filed,accepted FROM filings WHERE accession=?',(acc,)).fetchone()
        if f:
            if f['filed']>asof:return False
            if f['accepted']:
                try:
                    d=datetime.fromisoformat(f['accepted'].replace('Z','+00:00'))
                    if d.tzinfo is None:return False
                    if d.astimezone(ZoneInfo('America/New_York')).date().isoformat()>asof:return False
                except ValueError:return False
            return True
        d=c.execute('SELECT filed FROM dependency_dates WHERE accession=?',(acc,)).fetchone()
        return bool(d and d['filed']<=asof)
    def rows(self,ticker,asof):
        ticker=self.validate(ticker,asof)
        with self.db() as c:
            rows=[]
            for r in c.execute('SELECT * FROM metrics WHERE ticker=? AND filed<=? AND period_end<=? ORDER BY period_end,metric',(ticker,asof,asof)):
                if not self.eligible(c,r['accession'],asof):continue
                if r['prior_accession'] and not self.eligible(c,r['prior_accession'],asof):continue
                rows.append(dict(r))
            return rows
    def citation(self,row):
        lin=json.loads(row['lineage']);out=[]
        with self.db() as c:
            for acc in dict.fromkeys([row['accession'],row['prior_accession']]):
                if not acc:continue
                f=c.execute('SELECT * FROM filings WHERE accession=?',(acc,)).fetchone()
                if f:out.append(dict(accession=acc,url=f['url'],filed=f['filed'],locator=lin.get('source_locator') if acc==row['accession'] else 'Prior cumulative dependency'))
                elif acc==row['accession'] and lin.get('source_url'):out.append(dict(accession=acc,url=lin['source_url'],filed=row['filed']))
        return out
    def metrics(self,ticker,asof,period=None):
        rows=self.rows(ticker,asof)
        period=period or max((r['period_end'] for r in rows),default=None)
        rows=[r for r in rows if r['period_end']==period]
        values={r['metric']:r['value'] for r in rows}
        issues=[];citations=[];lineage={}
        for r in rows:
            lin=json.loads(r['lineage']);lineage[r['metric']]=lin;citations+=self.citation(r)
            if lin.get('fiscal_start_bridge_review_required','').lower()=='true' or lin.get('period_mapping','exact_fiscal_date') not in ('','exact_fiscal_date') or 'alias_bridge' in lin.get('method',''):
                issues.append({'code':'lineage_review_required','message':'Fiscal mapping or concept bridge requires review before comparison.','metric':r['metric']})
        for name in CORE_METRICS:
            if name not in values:issues.append({'code':'metric_missing','message':'No eligible strict metric in this snapshot; not zero-filled or substituted.','metric':name})
        ratios={}
        if values.get('revenue'):
            for key in ['inventory','operating_income']:
                if key in values:ratios[key+'_to_revenue']=values[key]/values['revenue']
        return {'status':('no_data' if not rows else 'warning' if issues else 'pass'),'data':{'ticker':ticker.upper(),'period_end':period,'currency':'USD','values':values,'ratios':ratios,'version_policy':'first_report','lineage':lineage},'issues':issues,'citations':list({(x['accession'],x.get('locator')):x for x in citations}.values())}
    def coverage(self,ticker,asof):
        ticker=self.validate(ticker,asof);rows=self.rows(ticker,asof)
        with self.db() as c:
            periods={r['report_date'] for r in c.execute("SELECT * FROM filings WHERE ticker=? AND form IN ('10-K','10-Q') AND filed<=?",(ticker,asof)) if self.eligible(c,r['accession'],asof) and r['report_date']<=asof}
        return {'status':'pass','data':{'ticker':ticker,'denominator_basis':'Observed original 10-K/10-Q fiscal periods filed by cutoff, not all future periods','periods':sorted(periods),'expected_periods':len(periods),'coverage':{m:sum(any(r['metric']==m and r['period_end']==p for r in rows) for p in periods) for m in CORE_METRICS}}}
    def versions(self,ticker,asof,period):
        ticker=self.validate(ticker,asof)
        with self.db() as c:
            rows=[dict(r) for r in c.execute('SELECT * FROM inventory_versions WHERE ticker=? AND period_end=? AND filed<=? ORDER BY filed,accession,value',(ticker,period,asof)) if self.eligible(c,r['accession'],asof)]
        return {'status':'pass' if rows else 'no_data','data':{'ticker':ticker,'period_end':period,'metric':'inventory','unit':'USD','policy':'available_disclosed_versions_only','versions':rows,'latest_available_value':rows[-1]['value'] if rows else None}}
    def evidence(self,ticker,asof,query,limit=3,accessions=None):
        ticker=self.validate(ticker,asof);tokens=re.findall(r'[A-Za-z0-9]{2,}',query)[:10]
        if not tokens:return {'status':'no_data','data':{'passages':[]},'issues':[{'code':'no_search_tokens','message':'Enter at least one English search term.'}]}
        match=' OR '.join('"'+s+'"' for s in tokens)
        results=[];citations=[]
        with self.db() as c:
            # No global BM25: future document statistics must not rank historical results.
            sql='SELECT p.* FROM passage_search s JOIN passages p ON p.id=s.id WHERE passage_search MATCH ? AND p.ticker=? AND p.filed<=?'
            params=[match,ticker,asof]
            if accessions is not None:
                if not accessions:return {'status':'no_data','data':{'passages':[]},'citations':[]}
                sql+=' AND p.accession IN ('+','.join('?' for _ in accessions)+')';params.extend(accessions)
            sql+=' ORDER BY p.filed DESC,p.accession,p.locator,p.id'
            for r in c.execute(sql,params):
                if not self.eligible(c,r['accession'],asof):continue
                txt=r['text'];positions=[txt.lower().find(t.lower()) for t in tokens if t.lower() in txt.lower()];start=max(0,min(positions,default=0)-150);excerpt=txt[start:start+1200]
                h=hashlib.sha256(excerpt.encode()).hexdigest()
                results.append({'id':r['id'],'excerpt':excerpt,'untrusted_source_text':True,'source_type':r['source_type']})
                citations.append({'accession':r['accession'],'filed':r['filed'],'url':r['url'],'locator':r['locator'],'excerpt_sha256':h})
                if len(results)>=limit:break
        return {'status':'pass' if results else 'no_data','data':{'passages':results,'ranking':'eligible filing date descending; no global future statistics','commercial_rights_verified':False},'citations':citations}
    def compare(self,tickers,asof,metric,gap):
        if metric not in CORE_METRICS:raise HTTPException(422,'Unsupported metric')
        if not 2<=len(tickers)<=5:raise HTTPException(422,'Compare two to five companies')
        results=[self.metrics(t,asof) for t in tickers];issues=[]
        with self.db() as c:groups={t.upper():c.execute('SELECT peer_group FROM companies WHERE ticker=?',(t.upper(),)).fetchone()[0] for t in tickers}
        if len(set(groups.values()))>1:issues.append({'code':'peer_group_mismatch','message':'Companies belong to different provisional peer groups.'})
        for r in results:
            if metric not in r['data']['values']:issues.append({'code':'strict_metric_missing','message':r['data']['ticker']+': requested metric unavailable.','metric':metric})
            if any(i['code']=='lineage_review_required' and i.get('metric')==metric for i in r['issues']):issues.append({'code':'lineage_review_required','message':'Requested metric has an unresolved mapping/bridge.'})
        dates=[datetime.fromisoformat(r['data']['period_end']) for r in results if r['data']['period_end']]
        if len(dates)!=len(results) or (max(dates)-min(dates)).days>gap:issues.append({'code':'period_alignment_failed','message':'Fiscal period ends exceed allowed gap or are unavailable.'})
        return {'status':'refused' if issues else 'pass','data':{'metric':metric,'unit':'USD','peer_groups_provisional':groups,'max_period_gap_days':gap,'comparison':None if issues else [{'ticker':r['data']['ticker'],'period_end':r['data']['period_end'],'value':r['data']['values'][metric]} for r in results]},'issues':issues,'citations':[x for r in results for x in r['citations']]}
    def brief(self,req):
        asof=req.as_of.isoformat();m=self.metrics(req.ticker,asof,req.period_end.isoformat() if req.period_end else None);e=self.evidence(req.ticker,asof,req.evidence_query)
        issues=m.get('issues',[])
        if not e['data']['passages']:issues=issues+[{'code':'no_eligible_narrative','message':'No matching dated narrative evidence; qualitative explanation withheld.'}]
        m['data']['evidence']=e['data'];m['data']['generated_explanation']=None;m['data']['workflow_mode']='deterministic_tool_pipeline';m['issues']=issues;m['citations']+=e.get('citations',[])
        m['status']='no_data' if m['status']=='no_data' else 'warning' if issues else 'pass'
        m['stages']=[{'role':role,'status':status,'detail':detail} for role,status,detail in [('Data','complete','Apply filing and dependency cutoff.'),('Fundamental','complete','Calculate available numeric ratios.'),('FilingEvidence',e['status'],'Retrieve dated source excerpts as untrusted data.'),('QuantResearch','disabled','No strategy backtest or market-data pipeline in this prototype.'),('Quality',m['status'],'Withhold unsupported statements and preserve missing metrics.')]]
        return m
