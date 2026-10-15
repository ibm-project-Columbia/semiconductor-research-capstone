from datetime import date
from typing import Literal, Any
from pydantic import BaseModel, ConfigDict, Field

class Issue(BaseModel):
    code: str
    message: str
    metric: str | None = None
class Citation(BaseModel):
    accession: str
    url: str
    filed: str
    locator: str | None = None
    excerpt_sha256: str | None = None
class Stage(BaseModel):
    role: str
    status: str
    detail: str
class Envelope(BaseModel):
    request_id: str
    snapshot_id: str
    as_of: str | None = None
    status: Literal['pass','warning','refused','no_data','error']
    data: dict[str,Any]
    issues: list[Issue] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    stages: list[Stage] = Field(default_factory=list)
    ai: dict[str,Any] = Field(default_factory=lambda:{'enabled':False,'provider':None,'mode':'deterministic_tools','generated_by_llm':False})
class BriefRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    ticker: str = Field(min_length=1,max_length=10)
    as_of: date
    period_end: date | None = None
    evidence_query: str = Field(default='inventory revenue',min_length=2,max_length=200)
