"""Offline regression tests for the BlueBridge revenue/profitability focus upgrade.

Run from backend/:  python -m pytest -q tests/test_evidence_focus_v3.py
No watsonx API calls are made.
"""
from datetime import date
from types import SimpleNamespace

import pytest

from app.demo_rules import (
    RuleViolation,
    direct_focus_match,
    evidence_candidates,
    extract_period_basis,
    focus_relevance_score,
    focused_evidence_queries,
    merge_focused_evidence,
    one_candidate_per_passage,
    rank_candidates_by_focus,
    research_brief,
)
from app.research import ResearchRunner


CUTOFF = '2026-10-05'
ACCESSION = '0000723125-26-000015'
RISK = ('Our business may experience a loss of revenue in future periods because '
        'customer demand could change unexpectedly. Sales may be adversely affected.')
DISCLOSURE = ('Net sales for the reported fiscal period increased from the comparable '
              'period because of higher shipments. The company discussed net sales '
              'in its results of operations.')
PROFIT = ('Operating income and operating expenses are discussed in the results '
          'of operations. Gross margin is a separate measure.')


def response(pid, excerpt, *, accession=ACCESSION, filed='2026-06-25'):
    return {
        'status': 'pass',
        'data': {'passages': [{'id': pid, 'excerpt': excerpt}],
                 'ranking': 'filing date descending',
                 'commercial_rights_verified': False},
        'citations': [{'accession': accession, 'filed': filed,
                       'url': 'https://www.sec.gov/example', 'locator': 'char_0_100'}],
    }


def test_revenue_disclosure_outranks_risk_only_language():
    assert focus_relevance_score(DISCLOSURE, 'revenue') > focus_relevance_score(RISK, 'revenue')
    assert direct_focus_match(DISCLOSURE, 'revenue')
    assert not direct_focus_match(RISK, 'revenue')


def test_profitability_prefers_operating_metrics_over_gross_margin():
    assert direct_focus_match(PROFIT, 'profitability')
    assert not direct_focus_match('Gross margins may be impacted by product mix.', 'profitability')
    assert focus_relevance_score(PROFIT, 'profitability') > focus_relevance_score('Gross margins may be impacted by product mix.', 'profitability')


def test_bounded_queries_and_stable_inventory_path():
    assert focused_evidence_queries('revenue', 'revenue') == ('net sales', 'revenue')
    assert focused_evidence_queries('profitability', 'operating income margin') == (
        'operating income', 'operating expenses', 'operating income margin')
    assert focused_evidence_queries('inventory', 'inventory revenue') == ('inventory revenue',)
    sample = [{'candidate_id': 'c_2_1', 'quote': RISK, 'passage_id': 'b'},
              {'candidate_id': 'c_1_1', 'quote': DISCLOSURE, 'passage_id': 'a'}]
    assert rank_candidates_by_focus(sample, 'inventory') == sample


def test_source_preserving_merge_prefers_direct_disclosure_and_deduplicates():
    merged = merge_focused_evidence([
        response('risk', RISK), response('direct', DISCLOSURE),
        response('direct', DISCLOSURE)], 'revenue', CUTOFF, {ACCESSION})
    assert [p['id'] for p in merged['data']['passages']] == ['direct', 'risk']
    assert len(merged['data']['passages']) == len(merged['citations']) == 2
    assert merged['data']['passages'][0]['excerpt'] == DISCLOSURE
    assert merged['citations'][0]['accession'] == ACCESSION


def test_invalid_provenance_is_excluded():
    merged = merge_focused_evidence([
        response('future', DISCLOSURE, filed='2026-11-10'),
        response('wrong', DISCLOSURE, accession='OTHER'),
        response('valid', RISK)], 'revenue', CUTOFF, {ACCESSION})
    assert [p['id'] for p in merged['data']['passages']] == ['valid']


def test_conflicting_duplicate_id_is_refused():
    with pytest.raises(RuleViolation, match='evidence_source_conflict'):
        merge_focused_evidence([response('a', DISCLOSURE), response('a', RISK)],
                               'revenue', CUTOFF, {ACCESSION})


def test_candidate_quotes_stay_exact_after_ranking_and_dedup():
    passages = [{'id': 'a', 'excerpt': DISCLOSURE}, {'id': 'b', 'excerpt': RISK}]
    candidates = evidence_candidates(passages, max_per_passage=14, max_total=70)
    ranked = one_candidate_per_passage(rank_candidates_by_focus(candidates, 'revenue'))
    assert len({c['passage_id'] for c in ranked}) == len(ranked)
    for candidate in ranked:
        assert candidate['quote'] in next(p['excerpt'] for p in passages if p['id'] == candidate['passage_id'])
    assert ranked[0]['passage_id'] == 'a'


def test_reporting_period_not_inferred_when_start_missing():
    basis = extract_period_basis({'revenue': {'accession': ACCESSION}},
                                 ['revenue'], '2026-05-28')
    assert basis['revenue'] == {'start': None, 'end': None, 'verified_interval': False}


def test_incompatible_metric_intervals_are_refused():
    with pytest.raises(RuleViolation, match='incompatible_metric_periods'):
        extract_period_basis({
            'revenue': {'start': '2025-08-29', 'end': '2026-05-28'},
            'operating_income': {'start': '2026-02-27', 'end': '2026-05-28'},
        }, ['revenue', 'operating_income'], '2026-05-28')


def test_brief_labels_unverified_duration_without_inventing_quarterly_basis():
    brief = research_brief({
        'ticker': 'MU', 'as_of': CUTOFF, 'period_end': '2026-05-28',
        'facts': [{'key': 'revenue', 'value': 100, 'unit': 'USD', 'accession': ACCESSION}],
        'period_basis': {'revenue': {'start': None, 'end': None, 'verified_interval': False}},
        'citations': [],
    })
    assert 'duration start/end not fully verified' in brief['markdown']
    assert 'do not assume this is a single-quarter amount' in brief['markdown']


class FakeService:
    def __init__(self):
        self.calls = []

    def metrics(self, ticker, asof, period):
        return {'data': {
            'values': {'revenue': 41456000000},
            'lineage': {'revenue': {'accession': ACCESSION}},
            'ratios': {}, 'period_end': '2026-05-28',
        }, 'citations': [], 'issues': []}

    def evidence(self, ticker, asof, query, *, limit, accessions):
        self.calls.append((query, tuple(accessions), asof, limit))
        return response('direct' if query == 'net sales' else 'risk',
                        DISCLOSURE if query == 'net sales' else RISK)

    def coverage(self, ticker, asof):
        return {'data': {}}


def test_runner_data_queries_remain_cutoff_and_accession_bounded():
    service = FakeService()
    runner = ResearchRunner(service, store=None, provider=None)
    request = SimpleNamespace(ticker='MU', as_of=date(2026, 10, 5),
                              period_end=None, focus='revenue')
    result = runner.data(request)
    assert [call[0] for call in service.calls] == ['net sales', 'revenue']
    assert all(call[1:] == ((ACCESSION,), CUTOFF, 5) for call in service.calls)
    assert result['evidence']['data']['passages'][0]['id'] == 'direct'
    assert not result['period_basis']['revenue']['verified_interval']
