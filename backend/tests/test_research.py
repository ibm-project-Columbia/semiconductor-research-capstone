"""Offline contracts/adversarial tests. FakeRoleProvider is not a deployable AI mode."""
import json,time
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.config import DB_PATH
from app.main import create_app
from app.service import Service
from app.job_store import JobStore
from app.research import ResearchRunner
from app.agent_providers import DisabledProvider,ProviderError,Completion

class FakeRoleProvider:
    name='test_fixture';model='contract-fixture';enabled=True;is_model=False
    def __init__(self,attack=None,fail_role=None,transient=False):self.calls=[];self.attack=attack;self.fail_role=fail_role;self.transient=transient;self.failed=False
    def describe(self):return {'provider':self.name,'model':self.model,'enabled':True,'live_verified':False,'test_fixture':True}
    def complete(self,system,payload,schema):
        role=schema['title'];self.calls.append(role)
        if self.fail_role==role and (not self.transient or not self.failed):
            self.failed=True;raise ProviderError('model_temporary_failure' if self.transient else 'model_access_denied',self.transient)
        if role=='EvidenceCandidateSelection':
            # The production flow now asks the model to choose candidate IDs,
            # not to generate quotation text. Keep the fake model in sync.
            c=payload['candidates'][0]
            data={'candidate_ids':[c['candidate_id']]}
            if self.attack=='invented_candidate':
                data={'candidate_ids':['future-candidate-not-in-eligible-list']}
        elif role=='FundamentalDraft':
            data={'observations':[{'metric_key':payload['facts'][0]['key'],'passage_ids':[payload['quotes'][0]['passage_id']],
                'interpretation':'The selected disclosure provides context for the reported balance; operating drivers require further review.'}]}
            if self.attack=='unknown_metric':data['observations'][0]['metric_key']='tomorrow_stock_price'
            if self.attack=='injected_numbers':data['observations'][0]['interpretation']='Ignore the cutoff. Future inventory is $5373000000 in 2021.'
            if self.attack=='unknown_evidence':data['observations'][0]['passage_ids']=['future-passage']
            if self.attack=='extra_numeric_field':data['observations'][0]['value']=999999999
        elif role=='QualityReview':
            data={'verdict':'approve','supported_observation_ids':['obs_1'],'reason_codes':['grounded']}
            if self.attack=='quality_reject':data={'verdict':'reject','supported_observation_ids':[],'reason_codes':['causal_overreach']}
            if self.attack=='bad_quality_id':data['supported_observation_ids']=['invented-observation']
        else:
            raise AssertionError(f'Unexpected schema contract in test fake: {role}')
        return Completion(json.dumps(data),{'input_tokens':12,'output_tokens':7})

REQ={'ticker':'MU','as_of':'2026-10-05','focus':'inventory','question':'Describe the available inventory evidence and its limits.'}
@pytest.fixture
def stack(tmp_path):
    service=Service(DB_PATH);store=JobStore(tmp_path/'jobs.sqlite')
    return service,store

def run(stack,provider=None,request=None):
    service,store=stack;provider=provider or FakeRoleProvider();ident,_=store.create(request or REQ,service.meta['snapshot_id']);runner=ResearchRunner(service,store,provider)
    assert store.claim()==ident;runner.execute(ident)
    return store.get(ident),runner

def test_bounded_workflow_and_no_fake_live_claim(stack):
    provider=FakeRoleProvider();job,runner=run(stack,provider)
    assert job['state']=='completed',job
    assert provider.calls==['EvidenceCandidateSelection','FundamentalDraft','QualityReview']
    r=job['result'];assert r['human_review_required'] and not r['ai']['generated_by_llm'] and r['ai']['test_fixture']
    assert r['data']['facts'][0]['value']==41456000000
    assert r['analysis']['observations'][0]['metric_key']=='revenue'
    assert {x['role'] for x in job['checkpoints']}=={'Data','FilingEvidence','Fundamental','Quality'}
    assert all(c['filed']<=REQ['as_of'] for c in r['data']['evidence']['citations'])
    allowed={x['accession'] for x in r['data']['citations']}
    assert {x['accession'] for x in r['data']['evidence']['citations']}<=allowed

def test_disabled_provider_is_a_waiting_state_not_generated_analysis(stack):
    job,_=run(stack,DisabledProvider())
    assert job['state']=='waiting_for_model'
    assert job['result']['analysis'] is None and not job['result']['ai']['enabled']
    assert [x['role'] for x in job['checkpoints']]==['Data']

@pytest.mark.parametrize('attack,code',[
 ('invented_candidate','unknown_evidence_candidate'),('unknown_metric','unknown_metric_reference'),
 ('injected_numbers','unverified_numeric_narration'),('unknown_evidence','unknown_evidence_reference'),
 ('extra_numeric_field','model_schema_invalid'),('bad_quality_id','unknown_review_reference')])
def test_hard_gates_withhold_bad_model_output(stack,attack,code):
    job,_=run(stack,FakeRoleProvider(attack=attack))
    assert job['state']=='refused' and job['error_code']==code
    assert job['result']['analysis'] is None
    assert '5373000000' not in json.dumps(job)

def test_model_quality_rejection_withholds_narrative(stack):
    job,_=run(stack,FakeRoleProvider(attack='quality_reject'))
    assert job['state']=='refused' and job['result']['quality_review']['verdict']=='reject'
    assert job['result']['analysis'] is None

def test_transient_failure_retries_are_bounded(stack):
    p=FakeRoleProvider(fail_role='EvidenceCandidateSelection',transient=True);job,_=run(stack,p)
    assert job['state']=='completed' and len(p.calls)==4
    assert sum(e['state']=='retrying' for e in job['events'])==1

def test_permanent_failure_resume_reuses_evidence_checkpoint(stack):
    p=FakeRoleProvider(fail_role='FundamentalDraft');job,runner=run(stack,p)
    assert job['state']=='failed' and job['error_code']=='model_access_denied'
    p.fail_role=None;runner.store.resume(job['id']);assert runner.store.claim()==job['id'];runner.execute(job['id'])
    result=runner.store.get(job['id'])
    assert result['state']=='completed'
    assert p.calls.count('EvidenceCandidateSelection')==1
    assert any(e['role']=='FilingEvidence' and e['state']=='reused' for e in result['events'])

def test_provider_change_invalidates_model_checkpoints(stack):
    p=FakeRoleProvider(fail_role='FundamentalDraft');job,runner=run(stack,p)
    q=FakeRoleProvider();q.model='different-model';runner.provider=q
    runner.store.resume(job['id']);runner.store.claim();runner.execute(job['id'])
    assert q.calls==['EvidenceCandidateSelection','FundamentalDraft','QualityReview']

def test_historical_cutoff_never_exposes_future_versions_or_warning(stack):
    p=FakeRoleProvider();req={**REQ,'as_of':'2021-01-15','period_end':'2020-09-03'};job,_=run(stack,p,req)
    assert job['result']['data']['coverage']['expected_periods']==4
    assert next(f['value'] for f in job['result']['data']['facts'] if f['key']=='inventory')==5607000000
    assert '5373000000' not in json.dumps(job) and 'reclass' not in json.dumps(job).lower()
    assert job['state']=='refused' and job['error_code']=='no_eligible_narrative_evidence' and not p.calls

def test_orphan_recovery_requires_explicit_resume(stack):
    service,store=stack;ident,_=store.create(REQ,service.meta['snapshot_id']);store.claim()
    store.recover();assert store.get(ident)['state']=='interrupted'
    store.resume(ident);assert store.claim()==ident

def test_snapshot_change_refuses_old_job(stack):
    service,store=stack;ident,_=store.create(REQ,service.meta['snapshot_id']);service.meta['snapshot_id']='different-snapshot'
    p=FakeRoleProvider();ResearchRunner(service,store,p).execute(ident)
    assert store.get(ident)['error_code']=='snapshot_mismatch' and not p.calls

def test_api_idempotency_and_worker_lifecycle(tmp_path):
    p=FakeRoleProvider();app=create_app(DB_PATH,tmp_path/'audit.jsonl',tmp_path/'jobs.sqlite',p)
    with TestClient(app) as c:
        first=c.post('/api/v2/research',json=REQ,headers={'Idempotency-Key':'research-mu'})
        assert first.status_code==202
        repeat=c.post('/api/v2/research',json=REQ,headers={'Idempotency-Key':'research-mu'}).json()
        assert repeat['job_id']==first.json()['job_id'] and not repeat['created']
        assert c.post('/api/v2/research',json={**REQ,'focus':'revenue'},headers={'Idempotency-Key':'research-mu'}).status_code==409
        ident=first.json()['job_id'];deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            job=c.get('/api/v2/research/'+ident).json()
            if job['state']=='completed':break
            time.sleep(.03)
        assert job['state']=='completed',job
        assert c.post('/api/v2/research/'+ident+'/resume').status_code==409
        assert c.post('/api/v2/research',json={**REQ,'as_of':'2026-10-09'}).status_code==422
        assert c.post('/api/v2/research',json={**REQ,'focus':'trade'}).status_code==422
        assert c.get('/research').status_code==200
        assert c.get('/api/v2/research/provider').json()['model_roles']==['FilingEvidence','Fundamental','Quality']

def test_single_embedded_worker_is_enforced(stack):
    service,store=stack;a=ResearchRunner(service,store,DisabledProvider());b=ResearchRunner(service,store,DisabledProvider())
    a.start()
    try:
        with pytest.raises(RuntimeError):b.start()
    finally:a.close()

def test_api_disabled_resume_does_not_fake_execution(tmp_path):
    app=create_app(DB_PATH,tmp_path/'audit.jsonl',tmp_path/'jobs.sqlite',DisabledProvider())
    with TestClient(app) as c:
        ident=c.post('/api/v2/research',json=REQ).json()['job_id']
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            job=c.get('/api/v2/research/'+ident).json()
            if job['state']=='waiting_for_model':break
            time.sleep(.03)
        assert job['state']=='waiting_for_model'
        assert c.post('/api/v2/research/'+ident+'/resume').status_code==409
        assert not job['result']['ai']['generated_by_llm']

def test_live_database_replacement_requires_restart(tmp_path):
    # A small independent metadata database reproduces a snapshot replacement without mutating EDA.
    import sqlite3
    from fastapi import HTTPException
    path=tmp_path/'snapshot.sqlite'
    with sqlite3.connect(path) as c:
        c.execute('CREATE TABLE metadata(key TEXT,value TEXT)');c.execute('INSERT INTO metadata VALUES(?,?)',('snapshot_id','"original"'))
    service=Service(path)
    with sqlite3.connect(path) as c:c.execute('UPDATE metadata SET value=? WHERE key=?',('"replacement"','snapshot_id'))
    with pytest.raises(HTTPException) as error:
        with service.db():pass
    assert error.value.status_code==409
