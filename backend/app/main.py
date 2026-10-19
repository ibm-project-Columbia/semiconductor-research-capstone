from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from uuid import uuid4
import json, threading
from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from app.config import DB_PATH,AUDIT_PATH
from app.models import Envelope,BriefRequest
from app.service import Service
from app.agent_providers import provider_from_env
from app.job_store import JobStore
from app.research import ResearchRunner
from app.research_api import research_router

def create_app(db_path=DB_PATH,audit_path=AUDIT_PATH,job_path=None,provider=None):
    service=Service(db_path);lock=threading.Lock();audit_path=Path(audit_path)
    store=JobStore(job_path or audit_path.parent/'research_jobs.sqlite')
    runner=ResearchRunner(service,store,provider if provider is not None else provider_from_env())
    @asynccontextmanager
    async def lifespan(app):
        runner.start()
        try:yield
        finally:runner.close()
    app=FastAPI(lifespan=lifespan,title='Semiconductor Research Backend — offline prototype',version='0.2.0',description='Frozen SEC snapshot. Deterministic v1 tools and optional bounded v2 model workflow; AI disabled by default. Research prototype.')
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1','testserver'])
    app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:3000','http://127.0.0.1:3000'],allow_methods=['GET','POST'],allow_headers=['Content-Type'])
    def wrap(result,asof=None,persist=False):
        envelope=Envelope(request_id=str(uuid4()),snapshot_id=service.meta['snapshot_id'],as_of=asof,**result)
        if persist:
            audit_path.parent.mkdir(parents=True,exist_ok=True)
            with lock,audit_path.open('a') as f:f.write(envelope.model_dump_json()+'\n')
        return envelope
    @app.get('/',include_in_schema=False)
    def index():return FileResponse(Path(__file__).resolve().parents[1]/'static/index.html')
    @app.get('/research',include_in_schema=False)
    def research_page():return FileResponse(Path(__file__).resolve().parents[1]/'static/research.html')
    app.include_router(research_router(service,store,runner))
    app.state.research_runner=runner
    @app.get('/health')
    def health():return {'status':'ok','ai_enabled':runner.provider.enabled,'legacy_brief_ai_enabled':False,'snapshot_id':service.meta['snapshot_id']}
    @app.get('/api/v1/snapshot',response_model=Envelope)
    def snapshot():return wrap({'status':'pass','data':service.meta})
    @app.get('/api/v1/companies',response_model=Envelope)
    def companies():
        with service.db() as c:rows=[dict(r) for r in c.execute('SELECT * FROM companies WHERE core=1 ORDER BY ticker')]
        return wrap({'status':'pass','data':{'companies':rows,'peer_groups_are_provisional':True}})
    @app.get('/api/v1/companies/{ticker}/metrics',response_model=Envelope)
    def metrics(ticker:str,as_of:date,period_end:date|None=None):return wrap(service.metrics(ticker,as_of.isoformat(),period_end.isoformat() if period_end else None),as_of.isoformat())
    @app.get('/api/v1/companies/{ticker}/coverage',response_model=Envelope)
    def coverage(ticker:str,as_of:date):return wrap(service.coverage(ticker,as_of.isoformat()),as_of.isoformat())
    @app.get('/api/v1/companies/{ticker}/history',response_model=Envelope)
    def history(ticker:str,as_of:date,limit:int=Query(8,ge=1,le=50)):
        rows=service.rows(ticker,as_of.isoformat());periods=sorted({r['period_end'] for r in rows},reverse=True)[:limit]
        return wrap({'status':'pass' if rows else 'no_data','data':{'periods':[service.metrics(ticker,as_of.isoformat(),p) for p in periods]}},as_of.isoformat())
    @app.get('/api/v1/companies/{ticker}/inventory-versions',response_model=Envelope)
    def versions(ticker:str,as_of:date,period_end:date):return wrap(service.versions(ticker,as_of.isoformat(),period_end.isoformat()),as_of.isoformat())
    @app.get('/api/v1/companies/{ticker}/evidence',response_model=Envelope)
    def evidence(ticker:str,as_of:date,query:str=Query('inventory',min_length=2,max_length=200),limit:int=Query(3,ge=1,le=5)):return wrap(service.evidence(ticker,as_of.isoformat(),query,limit),as_of.isoformat())
    @app.get('/api/v1/compare',response_model=Envelope)
    def compare(as_of:date,tickers:str=Query(min_length=3,max_length=60),metric:str='revenue',max_period_gap_days:int=Query(14,ge=0,le=31)):
        names=[t.strip().upper() for t in tickers.split(',')]
        if len(set(names))!=len(names):raise HTTPException(422,'Duplicate companies')
        return wrap(service.compare(names,as_of.isoformat(),metric,max_period_gap_days),as_of.isoformat())
    @app.post('/api/v1/brief',response_model=Envelope)
    def brief(req:BriefRequest):return wrap(service.brief(req),req.as_of.isoformat(),persist=True)
    @app.get('/api/v1/runs/{request_id}',response_model=Envelope)
    def run(request_id:str):
        if audit_path.exists():
            with lock,audit_path.open() as f:
                for line in f:
                    r=json.loads(line)
                    if r['request_id']==request_id:return r
        raise HTTPException(404,'Run not found')
    return app
app=create_app()
