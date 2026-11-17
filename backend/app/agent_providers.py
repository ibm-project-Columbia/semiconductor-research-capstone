"""Optional model transports. No requests occur until an explicitly enabled research task runs."""
from dataclasses import dataclass
from urllib.parse import urlsplit
from datetime import date
import os,time,json,hashlib
from typing import Protocol
import httpx

class ProviderError(Exception):
    def __init__(self,code,transient=False):
        self.code=code;self.transient=transient
        super().__init__(code) # Never retain provider response bodies, headers or secrets.
@dataclass
class Completion:
    content:str
    usage:dict
class Provider(Protocol):
    enabled:bool
    name:str
    model:str
    def describe(self)->dict:...
    def complete(self,system:str,payload:dict,schema:dict)->Completion:...
class DisabledProvider:
    is_model=False;enabled=False;name='disabled';model=''
    def describe(self):return {'provider':self.name,'model':None,'enabled':False,'live_verified':False}
    def complete(self,*args,**kwargs):raise ProviderError('model_disabled')
class JsonProvider:
    is_model=True
    enabled=True
    def __init__(self,name,model,url,project='',api_key='',version='2024-10-10',transport=None):
        self.name=name;self.model=model;self.url=url.rstrip('/');self.project=project
        self._api_key=api_key;self.version=version;self._token='';self._expires=0
        self._transport=transport
    def describe(self):
        # Configuration is not a successful tenant/model acceptance test.
        return {'provider':self.name,'model':self.model,'enabled':True,'live_verified':False,'transport_configured':True}
    def _post(self,path,**kwargs):
        try:
            with httpx.Client(timeout=httpx.Timeout(30,connect=5),trust_env=False,follow_redirects=False,transport=self._transport) as c:
                r=c.post(path,**kwargs)
        except httpx.TimeoutException:raise ProviderError('model_timeout',True) from None
        except httpx.HTTPError:raise ProviderError('model_network_error',True) from None
        if not 200 <= r.status_code < 300:
            endpoint = (
                "watsonx_chat"
                if "/ml/v1/text/chat" in path
                else "ibm_iam"
            )
            print(
                f"[IBM API] endpoint={endpoint}, "
                f"status={r.status_code}",
                flush=True
            )
        if r.status_code in (408,429) or r.status_code>=500:raise ProviderError('model_temporary_failure',True)
        if r.status_code in (401,403):raise ProviderError('model_access_denied')
        if not 200<=r.status_code<300:raise ProviderError('model_request_rejected')
        if len(r.content)>256_000:raise ProviderError('model_response_too_large')
        try:return r.json()
        except ValueError:raise ProviderError('model_invalid_json') from None
    def complete(self,system,payload,schema):
        messages=[{'role':'system','content':system+'\nReturn exactly one JSON object matching this schema: '+json.dumps(schema,separators=(',',':'))},
                  {'role':'user','content':json.dumps(payload,ensure_ascii=False,separators=(',',':'))}]
        if self.name=='ollama':
            r=self._post(self.url+'/api/chat',json={'model':self.model,'messages':messages,'stream':False,'format':schema,'options':{'temperature':0,'num_predict':1800}})
            try:return Completion(r['message']['content'],{'input_tokens':r.get('prompt_eval_count'),'output_tokens':r.get('eval_count')})
            except (KeyError,TypeError):raise ProviderError('model_response_shape_invalid') from None
        if time.monotonic()>=self._expires:
            tok=self._post('https://iam.cloud.ibm.com/identity/token',data={'grant_type':'urn:ibm:params:oauth:grant-type:apikey','apikey':self._api_key},headers={'Accept':'application/json'})
            try:self._token=tok['access_token'];self._expires=time.monotonic()+max(0,float(tok['expires_in'])-60)
            except (KeyError,TypeError,ValueError):raise ProviderError('iam_response_invalid') from None
        r=self._post(self.url+'/ml/v1/text/chat',params={'version':self.version},headers={'Authorization':'Bearer '+self._token},json={'model_id':self.model,'project_id':self.project,'messages':messages,'temperature':0,'max_tokens':1800})
        try:
            content=r['choices'][0]['message']['content'];usage=r.get('usage',{})
            return Completion(content,{'input_tokens':usage.get('prompt_tokens'),'output_tokens':usage.get('completion_tokens')})
        except (KeyError,IndexError,TypeError):raise ProviderError('model_response_shape_invalid') from None

def provider_from_env():
    name=os.getenv('CAPSTONE_AI_PROVIDER','disabled').lower()
    if name=='disabled':return DisabledProvider()
    if name not in {'ollama','watsonx'}:raise ValueError('Unsupported CAPSTONE_AI_PROVIDER')
    model=os.getenv('CAPSTONE_AI_MODEL','') or os.getenv('WATSONX_MODEL_ID','')
    if not model or len(model)>200:raise ValueError('Set an explicit model identifier')
    if name=='ollama':
        url=os.getenv('CAPSTONE_OLLAMA_URL','http://127.0.0.1:11434');parsed=urlsplit(url)
        if parsed.scheme!='http' or parsed.hostname not in {'127.0.0.1','localhost','::1'} or parsed.username or parsed.password or parsed.path not in {'','/'} or parsed.query or parsed.fragment:
            raise ValueError('Ollama endpoint must be an HTTP loopback origin without credentials or paths')
        return JsonProvider(name,model,url)
    url=os.getenv('WATSONX_SERVICE_URL','');p=urlsplit(url)
    import re
    if p.scheme!='https' or not re.fullmatch(r'[a-z0-9-]+\.ml\.cloud\.ibm\.com',p.hostname or '') or p.port not in {None,443} or p.username or p.password or p.path not in {'','/'} or p.query or p.fragment:
        raise ValueError('Set an IBM Cloud regional HTTPS watsonx.ai service origin')
    project=os.getenv('WATSONX_PROJECT_ID','');key=os.getenv('IBM_CLOUD_API_KEY','');version=os.getenv('WATSONX_API_VERSION','2024-10-10')
    if not project or not key:raise ValueError('watsonx.ai project and API key must be configured in the server environment')
    try:date.fromisoformat(version)
    except ValueError:raise ValueError('WATSONX_API_VERSION must be an ISO date') from None
    return JsonProvider(name,model,url,project,key,version)

def provider_fingerprint(provider):
    # No credential enters the persistent checkpoint hash or public metadata.
    data={k:getattr(provider,k,'') for k in ['name','model','url','project','version']}
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
