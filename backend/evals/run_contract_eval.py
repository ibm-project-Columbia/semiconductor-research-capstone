"""Deterministic fixture evaluation. This never measures a real LLM's reasoning accuracy."""
from pathlib import Path
import sys,tempfile,json,datetime
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from app.config import DB_PATH
from app.service import Service
from app.job_store import JobStore
from app.research import ResearchRunner
from app.agent_providers import DisabledProvider
# Reuse explicitly synthetic adversarial fixtures; never register them as an app provider.
from tests.test_research import FakeRoleProvider,REQ

def main():
    cases=json.loads((Path(__file__).parent/'cases.json').read_text());results=[]
    with tempfile.TemporaryDirectory() as directory:
        service=Service(DB_PATH)
        for case in cases:
            store=JobStore(Path(directory)/(case['id']+'.sqlite'))
            p=DisabledProvider() if case['mode']=='disabled' else FakeRoleProvider(attack=case.get('attack'),fail_role=case.get('fail_role'))
            request={**REQ,**case.get('request',{})};ident,_=store.create(request,service.meta['snapshot_id']);store.claim();ResearchRunner(service,store,p).execute(ident);job=store.get(ident)
            ok=job['state']==case['expected_state'] and (not case.get('expected_error') or job['error_code']==case['expected_error'])
            if request['as_of']=='2021-01-15':ok=ok and '5373000000' not in json.dumps(job) and job['result']['data']['coverage']['expected_periods']==4
            results.append({'case':case['id'],'pass':ok,'actual_state':job['state'],'error_code':job['error_code']})
    report={'evaluated_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'mode':'synthetic_contract_and_gate_tests','real_model_calls':0,
            'snapshot_id':service.meta['snapshot_id'],'cases':results,'passed':sum(r['pass'] for r in results),'total':len(results),
            'real_model_reasoning_accuracy':None,'semantic_grounding_accuracy':None,'commercial_readiness_certified':False}
    target=Path(__file__).parent/'contract_results.json';target.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    if not all(r['pass'] for r in results):raise SystemExit(1)
if __name__=='__main__':main()
