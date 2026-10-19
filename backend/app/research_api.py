"""Versioned research task API; v1 remains a deterministic data API."""
import re
from fastapi import APIRouter,Header,HTTPException
from app.agent_models import ResearchRequest

def research_router(service,store,runner):
    router=APIRouter(prefix='/api/v2/research',tags=['research-workflow'])
    @router.get('/provider')
    def provider():
        return {'ai':runner.provider.describe(),'worker_mode':'single_embedded_local_worker','snapshot_id':service.meta['snapshot_id'],
                'workflow_version':'0.2.0','model_roles':['FilingEvidence','Fundamental','Quality'],
                'deterministic_roles':['Supervisor','Data'],'quant_research_enabled':False,'production_ready':False}
    @router.post('',status_code=202)
    def create(request:ResearchRequest,idempotency_key:str|None=Header(None,min_length=1,max_length=128)):
        service.validate(request.ticker,request.as_of.isoformat())
        if request.period_end and request.period_end>request.as_of:raise HTTPException(422,'Fiscal period cannot exceed cutoff')
        if idempotency_key and not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}',idempotency_key):raise HTTPException(422,'Invalid idempotency key')
        try:ident,created=store.create(request.model_dump(mode='json'),service.meta['snapshot_id'],idempotency_key)
        except ValueError as e:raise HTTPException(429 if str(e)=='queue_full' else 409,str(e)) from None
        return {'job_id':ident,'created':created,'poll_url':f'/api/v2/research/{ident}','snapshot_id':service.meta['snapshot_id']}
    @router.get('/{job_id}')
    def get(job_id:str):
        job=store.get(job_id)
        if not job:raise HTTPException(404,'Research task not found')
        return job
    @router.post('/{job_id}/resume',status_code=202)
    def resume(job_id:str):
        job=store.get(job_id)
        if not job:raise HTTPException(404,'Research task not found')
        if job['snapshot_id']!=service.meta['snapshot_id']:raise HTTPException(409,'Snapshot changed; create a new task')
        if job['state']=='waiting_for_model' and not runner.provider.enabled:raise HTTPException(409,'Configure a model and restart the service before resuming')
        try:store.resume(job_id)
        except ValueError as e:raise HTTPException(429 if str(e)=='queue_full' else 409,str(e)) from None
        return {'job_id':job_id,'state':'queued','poll_url':f'/api/v2/research/{job_id}'}
    return router
