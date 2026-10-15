import json
from fastapi.testclient import TestClient
from app.main import create_app
from app.config import DB_PATH
import pytest
@pytest.fixture
def client(tmp_path):return TestClient(create_app(DB_PATH,tmp_path/'runs.jsonl'))
def test_mu_no_future_reclassification(client):
    r=client.get('/api/v1/companies/MU/inventory-versions',params={'as_of':'2021-01-15','period_end':'2020-09-03'})
    assert r.status_code==200
    assert r.json()['data']['latest_available_value']==5607000000
    assert '5373000000' not in r.text and 'reclass' not in r.text.lower()
    later=client.get('/api/v1/companies/MU/inventory-versions',params={'as_of':'2021-04-02','period_end':'2020-09-03'}).json()
    assert later['data']['latest_available_value']==5373000000

def test_historical_denominator(client):
    r=client.get('/api/v1/companies/MU/coverage?as_of=2021-01-15').json()['data']
    assert r['expected_periods']==4
    assert r['coverage']['revenue']==r['coverage']['inventory']==4

def test_future_and_unknown_rejected(client):
    assert client.get('/api/v1/companies/MU/metrics?as_of=2026-10-09').status_code==422
    assert client.get('/api/v1/companies/FAKE/metrics?as_of=2026-10-05').status_code==404
    assert client.get('/api/v1/companies/GFS/metrics?as_of=2026-10-05').status_code==422

def test_capex_no_proxy(client):
    r=client.get('/api/v1/compare?as_of=2026-10-05&tickers=LRCX,AMAT&metric=capex_strict').json()
    assert r['status']=='refused' and r['data']['comparison'] is None
    assert any(i['code']=='strict_metric_missing' for i in r['issues'])
    m=client.get('/api/v1/companies/LRCX/metrics?as_of=2026-10-05').json()
    assert 'capex_strict' not in m['data']['values']

def test_groups_and_query_safety(client):
    r=client.get('/api/v1/compare?as_of=2026-10-05&tickers=MU,KLAC').json()
    assert r['status']=='refused'
    r=client.get('/api/v1/companies/MU/evidence',params={'as_of':'2021-01-15','query':'" OR * DROP TABLE --'})
    assert r.status_code==200
    assert all(c['filed']<='2021-01-15' for c in r.json()['citations'])

def test_brief_no_fake_ai_and_audit(client):
    r=client.post('/api/v1/brief',json={'ticker':'MU','as_of':'2026-10-05'}).json()
    assert r['ai']['enabled'] is False and r['ai']['generated_by_llm'] is False
    assert r['data']['generated_explanation'] is None
    assert r['data']['values']['revenue']==41456000000
    assert len(r['stages'])==5 and r['citations']
    assert client.get('/api/v1/runs/'+r['request_id']).json()==r

def test_no_premature_period(client):
    r=client.get('/api/v1/companies/MU/metrics?as_of=2020-10-18&period_end=2020-09-03').json()
    assert r['status']=='no_data' and r['data']['values']=={}

def test_valid_comparison_and_quarter_difference(client):
    r=client.get('/api/v1/compare?as_of=2026-10-05&tickers=KLAC,ONTO&metric=revenue').json()
    assert r['status']=='pass' and len(r['data']['comparison'])==2
    m=client.get('/api/v1/companies/MU/metrics?as_of=2026-06-25').json()
    lin=m['data']['lineage']['operating_cash_flow']
    assert lin['method']=='cross_document_cumulative_difference'
    assert m['data']['values']['operating_cash_flow']==float(lin['current_cumulative'])-float(lin['prior_value'])==25388000000
    assert lin['prior_accession'] in {c['accession'] for c in m['citations']}
    earlier=client.get('/api/v1/companies/MU/metrics?as_of=2026-06-23&period_end=2026-05-28').json()
    assert earlier['status']=='no_data'
