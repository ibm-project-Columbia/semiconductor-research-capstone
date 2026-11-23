"""Focused offline regression tests for revenue/profitability behavior.

All tests use synthetic filings and a fake model; there are no IBM calls.
"""
import json
from contextlib import contextmanager

import pytest

from app.agent_models import EvidenceSelection, FundamentalDraft
from app.agent_providers import Completion
from app.demo_rules import (
    RuleViolation, qualitative_fundamental_payload, rank_candidates_by_focus,
    one_candidate_per_passage, validate_draft,
)
from app.job_store import JobStore
from app.research import ResearchRunner


REVENUE_EXCERPT = (
    'The company recognizes revenue when control of products transfers to the customer. '
    'Changes in customer demand may affect future revenue opportunities.'
)
PROFIT_EXCERPT = (
    'Operating expenses may increase as research and development programs expand. '
    'Operating profit can be affected by changes in operating expenses.'
)


class FocusService:
    meta = {'snapshot_id': 'synthetic-for-offline-tests'}

    @contextmanager
    def db(self):
        yield None

    def metrics(self, ticker, as_of, period):
        return {
            'data': {
                'values': {
                    'revenue': 10_000_000,
                    'operating_income': 2_000_000,
                    'inventory': 3_000_000,
                },
                'ratios': {
                    'operating_income_to_revenue': 0.2,
                    'inventory_to_revenue': 0.3,
                },
                'period_end': '2026-05-28',
                'lineage': {
                    'revenue': {'accession': 'synthetic-acc'},
                    'operating_income': {'accession': 'synthetic-acc'},
                    'inventory': {'accession': 'synthetic-acc'},
                },
            },
            'citations': [{
                'accession': 'synthetic-acc',
                'filed': '2026-06-25',
                'url': 'https://www.sec.gov/synthetic-test-only',
            }],
            'issues': [],
        }

    def evidence(self, ticker, as_of, query, limit, accessions):
        # Intentionally include an off-topic excerpt first to verify that
        # ranking prioritizes a relevant quote without inventing text.
        return {
            'data': {'passages': [
                {'id': 'p-revenue', 'excerpt': REVENUE_EXCERPT},
                {'id': 'p-profit', 'excerpt': PROFIT_EXCERPT},
            ]},
            # v3 requires Service.evidence's complete provenance contract.
            # These references are synthetic fixtures, NOT real SEC citations.
            'citations': [
                {'accession': 'synthetic-acc', 'filed': '2026-06-25',
                 'url': 'https://www.sec.gov/synthetic-test-only',
                 'locator': 'synthetic-char-0-200'},
                {'accession': 'synthetic-acc', 'filed': '2026-06-25',
                 'url': 'https://www.sec.gov/synthetic-test-only',
                 'locator': 'synthetic-char-200-400'},
            ],
            'status': 'pass',
        }

    def coverage(self, ticker, as_of):
        return {'data': {'expected_periods': 1}}


class FocusModel:
    name = 'test_fixture'
    model = 'mock'
    enabled = True
    is_model = False

    def __init__(self, always_numeric=False, numeric_first=False):
        self.calls = []
        self.prompts = []
        self.payloads = []
        self.fundamental_calls = 0
        self.always_numeric = always_numeric
        self.numeric_first = numeric_first

    def describe(self):
        return {'provider': self.name, 'model': self.model,
                'enabled': True, 'live_verified': False}

    def complete(self, system, payload, schema):
        role = schema['title']
        self.calls.append(role)
        self.prompts.append(system)
        self.payloads.append(payload)
        if role == 'EvidenceCandidateSelection':
            data = {'candidate_ids': [payload['candidates'][0]['candidate_id']]}
        elif role == 'FundamentalDraft':
            self.fundamental_calls += 1
            key = payload['facts'][0]['key']
            if self.always_numeric or (
                self.numeric_first and self.fundamental_calls == 1
            ):
                interpretation = 'Revenue was $10000000 during the period.'
            elif key == 'revenue':
                interpretation = 'The filing states that revenue is recognized when control transfers.'
            else:
                interpretation = 'The filing describes potential changes in operating expenses.'
            data = {'observations': [{
                'metric_key': key,
                'passage_ids': [payload['quotes'][0]['passage_id']],
                'interpretation': interpretation,
            }]}
        else:
            # The Quality model can still see full code-derived financial facts.
            assert any(f.get('value') == 10_000_000 for f in payload['facts'])
            data = {'verdict': 'approve',
                    'supported_observation_ids': ['obs_1'],
                    'reason_codes': ['grounded']}
        return Completion(json.dumps(data), {'input_tokens': 12, 'output_tokens': 6})


def run_focus(tmp_path, focus, provider):
    service = FocusService()
    store = JobStore(tmp_path / 'jobs.sqlite')
    req = {
        'ticker': 'MU', 'as_of': '2026-10-05', 'focus': focus,
        'question': f'What does the filing disclose about {focus} risks?',
    }
    job_id, _ = store.create(req, service.meta['snapshot_id'])
    assert store.claim() == job_id
    ResearchRunner(service, store, provider).execute(job_id)
    return store.get(job_id)


def test_fundamental_payload_excludes_financial_values_and_dates():
    evidence = EvidenceSelection.model_validate({'quotes': [{
        'passage_id': 'p-revenue', 'quote': REVENUE_EXCERPT[:99],
    }]})
    payload = qualitative_fundamental_payload(
        'Describe disclosed revenue risks.', 'revenue',
        [{'key': 'revenue', 'value': 10_000_000, 'unit': 'USD',
          'accession': 'secret-id-2026'}], evidence,
    )
    assert payload['facts'] == [{'key': 'revenue'}]
    assert 'as_of' not in payload and 'period_end' not in payload
    assert '10000000' not in json.dumps(payload)
    assert 'secret-id-2026' not in json.dumps(payload)
    assert payload['quotes'][0]['quote'] == REVENUE_EXCERPT[:99]


def test_relevance_ranking_preserves_candidate_ids_and_quotes():
    candidates = [
        {'candidate_id': 'c_1', 'passage_id': 'p-revenue', 'quote': REVENUE_EXCERPT},
        {'candidate_id': 'c_2', 'passage_id': 'p-profit', 'quote': PROFIT_EXCERPT},
    ]
    ranked = rank_candidates_by_focus(candidates, 'profitability')
    assert ranked[0]['candidate_id'] == 'c_2'
    assert {x['candidate_id'] for x in ranked} == {'c_1', 'c_2'}
    assert rank_candidates_by_focus(candidates, 'inventory') == candidates
    assert ranked[0]['quote'] == PROFIT_EXCERPT


@pytest.mark.parametrize('focus', ['revenue', 'profitability'])
def test_focused_workflow_can_complete_with_synthetic_grounded_claim(tmp_path, focus):
    model = FocusModel()
    job = run_focus(tmp_path, focus, model)
    assert job['state'] == 'completed', job
    assert model.calls == ['EvidenceCandidateSelection', 'FundamentalDraft', 'QualityReview']
    draft_payload = model.payloads[1]
    assert all('value' not in fact for fact in draft_payload['facts'])
    assert 'as_of' not in draft_payload
    assert '10000000' not in json.dumps(draft_payload['facts'])
    assert '10,000,000.00' in job['result']['brief']['markdown']
    assert job['result']['brief']['kind'] == 'model_reviewed_draft'
    if focus == 'revenue':
        assert job['result']['analysis']['quotes'][0]['passage_id'] == 'p-revenue'
    else:
        assert job['result']['analysis']['quotes'][0]['passage_id'] == 'p-profit'


def test_targeted_numeric_repair_still_validates(tmp_path):
    model = FocusModel(numeric_first=True)
    job = run_focus(tmp_path, 'revenue', model)
    assert job['state'] == 'completed', job
    assert model.fundamental_calls == 2
    assert any('Do not copy any financial amount' in prompt for prompt in model.prompts)
    assert any(ev['state'] == 'validation_rejected' for ev in job['events'])


def test_repeated_numeric_claim_still_refused_and_not_quality_approved(tmp_path):
    model = FocusModel(always_numeric=True)
    job = run_focus(tmp_path, 'profitability', model)
    assert job['state'] == 'refused', job
    assert job['error_code'] == 'unverified_numeric_narration'
    assert model.fundamental_calls == 2
    assert 'QualityReview' not in model.calls
    assert job['result']['brief']['kind'] == 'facts_only'
    assert job['result']['analysis'] is None


def test_direct_numeric_claim_remains_blocked():
    evidence = EvidenceSelection.model_validate({'quotes': [{
        'passage_id': 'p-profit', 'quote': PROFIT_EXCERPT[:104],
    }]})
    draft = FundamentalDraft.model_validate({'observations': [{
        'metric_key': 'operating_income', 'passage_ids': ['p-profit'],
        'interpretation': 'Operating income was $2000000 for the period.',
    }]})
    with pytest.raises(RuleViolation, match='unverified_numeric_narration'):
        validate_draft(draft, [{'key': 'operating_income'}], evidence)


def test_distinct_passage_candidates_keep_best_quote_from_each_passage():
    from app.demo_rules import validated_candidate_selection
    from app.agent_models import EvidenceCandidateSelection
    from app.demo_rules import evidence_candidates
    passages = [
        {'id': 'p-one', 'excerpt': (
            'Revenue is recognized when control of goods passes to the customer. '
            'Customer demand can change revenue opportunities.')},
        {'id': 'p-two', 'excerpt': (
            'Gross margin reflects changes in manufacturing costs. '
            'Operating income is affected by operating expenses.')},
    ]
    full = evidence_candidates(passages)
    ranked = rank_candidates_by_focus(full, 'profitability')
    distinct = one_candidate_per_passage(ranked)
    assert len(distinct) == 2
    assert len({c['passage_id'] for c in distinct}) == len(distinct)
    assert all(any(c['candidate_id'] == x['candidate_id'] and c['quote'] == x['quote']
                   for x in full) for c in distinct)
    selection = EvidenceCandidateSelection(
        candidate_ids=[c['candidate_id'] for c in distinct]
    )
    verified = validated_candidate_selection(selection, distinct, passages)
    assert len(verified.quotes) == 2
    # This fix changes offered candidates, not the strict duplicate gate.
    with pytest.raises(RuleViolation, match='duplicate_evidence_selection'):
        validated_candidate_selection(EvidenceCandidateSelection(
            candidate_ids=[distinct[0]['candidate_id']] * 2
        ), distinct, passages)


class RepeatedSelectionFocusModel(FocusModel):
    def __init__(self, always_duplicate=False):
        super().__init__()
        self.selection_calls = 0
        self.always_duplicate = always_duplicate

    def complete(self, system, payload, schema):
        if schema['title'] == 'EvidenceCandidateSelection':
            self.selection_calls += 1
            if self.always_duplicate or self.selection_calls == 1:
                self.calls.append(schema['title'])
                self.prompts.append(system)
                self.payloads.append(payload)
                candidate_id = payload['candidates'][0]['candidate_id']
                return Completion(json.dumps({'candidate_ids': [candidate_id, candidate_id]}),
                                  {'input_tokens': 12, 'output_tokens': 6})
        return super().complete(system, payload, schema)


def test_duplicate_selection_retries_then_completes(tmp_path):
    model = RepeatedSelectionFocusModel()
    job = run_focus(tmp_path, 'revenue', model)
    assert job['state'] == 'completed', job
    assert model.selection_calls == 2
    assert any(e['role'] == 'FilingEvidence' and
               e['state'] == 'validation_rejected' and
               e['detail'] == 'duplicate_evidence_selection' for e in job['events'])
    assert any('Select EXACTLY ONE candidate_id' in prompt
               for prompt in model.prompts)


def test_repeated_duplicate_selection_remains_refused(tmp_path):
    model = RepeatedSelectionFocusModel(always_duplicate=True)
    job = run_focus(tmp_path, 'profitability', model)
    assert job['state'] == 'refused', job
    assert job['error_code'] == 'duplicate_evidence_selection'
    assert model.selection_calls == 2
    assert 'FundamentalDraft' not in model.calls
    assert job['result']['analysis'] is None
