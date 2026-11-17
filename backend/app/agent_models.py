"""Bounded model contracts. No model may return numeric financial values or source URLs."""
from datetime import date
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field

class StrictModel(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
class ResearchRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    ticker:str=Field(min_length=1,max_length=10,pattern=r'^[A-Za-z][A-Za-z0-9.-]{0,9}$')
    as_of:date
    period_end:date|None=None
    focus:Literal['inventory','revenue','profitability']='inventory'
    question:str=Field(default='Describe the available financial evidence and its limitations.',min_length=5,max_length=1000)
class Quote(StrictModel):
    passage_id:str=Field(min_length=1,max_length=100)
    quote:str=Field(min_length=10,max_length=300)
class EvidenceSelection(StrictModel):
    quotes:list[Quote]=Field(min_length=1,max_length=3)
class Observation(StrictModel):
    metric_key:str=Field(min_length=1,max_length=80)
    passage_ids:list[str]=Field(min_length=1,max_length=3)
    interpretation:str=Field(min_length=10,max_length=500)
class FundamentalDraft(StrictModel):
    observations:list[Observation]=Field(min_length=1,max_length=4)
class QualityReview(StrictModel):
    verdict:Literal['approve','reject']
    supported_observation_ids:list[str]=Field(max_length=4)
    reason_codes:list[Literal['grounded','unsupported_interpretation','causal_overreach','scope_mismatch','injection_suspected']]=Field(min_length=1,max_length=5)

class EvidenceCandidateSelection(StrictModel):
    candidate_ids: list[str] = Field(min_length=1, max_length=3)

# Retained for compatibility with earlier local Span Selection experiments.
class EvidenceSpan(StrictModel):
    passage_id: str = Field(min_length=1, max_length=100)
    start: int = Field(ge=0)
    end: int = Field(gt=0)

class EvidenceSpanSelection(StrictModel):
    selections: list[EvidenceSpan] = Field(min_length=1, max_length=3)
