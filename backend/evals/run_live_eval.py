"""One real-provider acceptance run. Requires an explicitly enabled model in the environment."""
from pathlib import Path
import sys,json,datetime,tempfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from app.agent_providers import provider_from_env
from app.config import DB_PATH
from app.service import Service
from app.job_store import JobStore
from app.research import ResearchRunner

def main():
    provider=provider_from_env()
    if not provider.enabled:raise SystemExit('No model enabled. No inference requests were sent; live model quality remains unmeasured.')
    request={'ticker':'MU','as_of':'2026-10-05','focus':'inventory','question':'Explain only what the selected fiscal-period inventory and revenue evidence supports. Identify uncertainty without inventing trends.'}
    service=Service(DB_PATH)
    with tempfile.TemporaryDirectory() as d:
        store=JobStore(Path(d)/'live-eval.sqlite');ident,_=store.create(request,service.meta['snapshot_id']);store.claim();ResearchRunner(service,store,provider).execute(ident);job=store.get(ident)
    result=job.get('result') or {};analysis=result.get('analysis');data=result.get('data') or {};passages={p['id']:p['excerpt'] for p in data.get('evidence',{}).get('data',{}).get('passages',[])}
    report={'mode':'real_provider_acceptance_attempt','evaluated_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'provider':provider.describe(),'snapshot_id':service.meta['snapshot_id'],'job_state':job['state'],'error_code':job['error_code'],
            'released_analysis':bool(analysis),'quote_span_check':all(q['quote'] in passages.get(q['passage_id'],'') for q in analysis['quotes']) if analysis else None,
            'semantic_correctness_human_review':None,'real_model_accuracy_score':None,'commercial_readiness_certified':False,
            'human_review_required':True,'job':job}
    out=ROOT/'evals/live_runs';out.mkdir(parents=True,exist_ok=True);path=out/(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json');path.write_text(json.dumps(report,indent=2))
    print(json.dumps({'job_state':job['state'],'error_code':job['error_code'],'report':str(path),'human_review_required':True},indent=2))
    if job['state']!='completed':raise SystemExit(2)
if __name__=='__main__':main()
