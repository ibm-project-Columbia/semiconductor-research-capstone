import json
import httpx,pytest
from app.agent_providers import JsonProvider,ProviderError,provider_from_env

def test_ollama_contract_uses_json_schema_and_non_streaming():
    def handle(req):
        body=json.loads(req.content);assert req.url.path=='/api/chat' and body['stream'] is False
        assert body['format']['type']=='object' and body['messages'][0]['role']=='system'
        return httpx.Response(200,json={'message':{'content':'{"ok":true}'},'prompt_eval_count':8,'eval_count':3})
    p=JsonProvider('ollama','test-model','http://127.0.0.1:11434',transport=httpx.MockTransport(handle))
    r=p.complete('system',{'test':True},{'type':'object'});assert json.loads(r.content)['ok'] and r.usage['input_tokens']==8

def test_watsonx_iam_token_is_reused_and_never_in_public_config():
    calls=[]
    def handle(req):
        calls.append(req.url.path)
        if req.url.host=='iam.cloud.ibm.com':
            assert b'grant_type=' in req.content
            return httpx.Response(200,json={'access_token':'test-secret-token','expires_in':3600})
        assert req.headers['Authorization']=='Bearer test-secret-token'
        body=json.loads(req.content);assert body['project_id']=='test-project' and body['model_id']=='test-model'
        assert req.url.params['version']=='2024-10-10'
        return httpx.Response(200,json={'choices':[{'message':{'content':'{}'}}],'usage':{'prompt_tokens':5,'completion_tokens':2}})
    p=JsonProvider('watsonx','test-model','https://us-south.ml.cloud.ibm.com','test-project','test-key',transport=httpx.MockTransport(handle))
    for _ in range(2):p.complete('system',{}, {'type':'object'})
    assert calls.count('/identity/token')==1
    assert 'test-key' not in json.dumps(p.describe()) and 'test-secret-token' not in json.dumps(p.describe())

@pytest.mark.parametrize('status,transient',[(401,False),(403,False),(400,False),(429,True),(500,True)])
def test_errors_are_sanitized(status,transient):
    def handle(req):return httpx.Response(status,text='sensitive provider response test-secret')
    p=JsonProvider('ollama','test-model','http://127.0.0.1:11434',transport=httpx.MockTransport(handle))
    with pytest.raises(ProviderError) as error:p.complete('system',{}, {})
    assert error.value.transient==transient and 'test-secret' not in str(error.value)

@pytest.mark.parametrize('endpoint',['http://evil.example','http://127.0.0.1:11434/extra','http://name:secret@localhost:11434','http://localhost:11434?key=secret'])
def test_local_model_endpoint_cannot_send_data_to_remote_hosts(monkeypatch,endpoint):
    monkeypatch.setenv('CAPSTONE_AI_PROVIDER','ollama');monkeypatch.setenv('CAPSTONE_AI_MODEL','test-model');monkeypatch.setenv('CAPSTONE_OLLAMA_URL',endpoint)
    with pytest.raises(ValueError):provider_from_env()

def test_disabled_is_default_and_does_not_require_accounts(monkeypatch):
    monkeypatch.delenv('CAPSTONE_AI_PROVIDER',raising=False)
    assert not provider_from_env().enabled

def test_model_timeout_is_retryable_and_sanitized():
    def handle(req):raise httpx.ReadTimeout('test-secret should not appear in logs',request=req)
    p=JsonProvider('ollama','test-model','http://127.0.0.1:11434',transport=httpx.MockTransport(handle))
    with pytest.raises(ProviderError) as error:p.complete('system',{}, {})
    assert error.value.code=='model_timeout' and error.value.transient
    assert 'test-secret' not in str(error.value)

@pytest.mark.parametrize('endpoint',['https://evil.example','http://us-south.ml.cloud.ibm.com','https://us-south.ml.cloud.ibm.com.evil.example','https://key:secret@us-south.ml.cloud.ibm.com'])
def test_watsonx_credentials_cannot_be_sent_to_non_ibm_origins(monkeypatch,endpoint):
    monkeypatch.setenv('CAPSTONE_AI_PROVIDER','watsonx');monkeypatch.setenv('WATSONX_MODEL_ID','test-model');monkeypatch.setenv('WATSONX_SERVICE_URL',endpoint)
    monkeypatch.setenv('WATSONX_PROJECT_ID','test-project');monkeypatch.setenv('IBM_CLOUD_API_KEY','test-key')
    with pytest.raises(ValueError):provider_from_env()
