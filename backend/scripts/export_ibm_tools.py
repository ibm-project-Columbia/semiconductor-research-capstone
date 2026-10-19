"""Export a minimal read-only tool contract for tenant-side IBM ADK import testing."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from app.main import create_app

def build():
    spec=create_app().openapi()
    selected={'/api/v1/companies/{ticker}/metrics':'capstone_get_metrics',
              '/api/v1/companies/{ticker}/coverage':'capstone_get_coverage',
              '/api/v1/companies/{ticker}/evidence':'capstone_get_evidence'}
    spec['paths']={path:{'get':spec['paths'][path]['get']} for path in selected}
    for path,name in selected.items():spec['paths'][path]['get']['operationId']=name
    spec['info']['title']='Capstone read-only financial tools — candidate IBM import contract'
    spec['servers']=[{'url':'http://127.0.0.1:8000','description':'LOCAL DEVELOPMENT ONLY. A remote IBM tenant cannot reach this address; authenticated deployment and tenant import validation are still required.'}]
    return spec
if __name__=='__main__':
    target=ROOT/'docs/ibm_readonly_tools.openapi.json';target.write_text(json.dumps(build(),indent=2));print(target)
