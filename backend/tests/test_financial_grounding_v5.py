"""Financial grounding and period-scoping regressions. All sources are synthetic.

No IBM token use. Run from backend/: python -m pytest -q tests/test_financial_grounding_v5.py
"""
import pytest

from app.agent_models import EvidenceSelection, FundamentalDraft
from app.demo_rules import (
    RuleViolation, filter_period_aligned_candidates,
    qualitative_fundamental_payload, validate_draft,
)

PERIOD = '2026-05-28'
QUOTE_CUSTOMERS = 'In 2025, over half of our total revenue came from our top ten customers.'
QUOTE_GEOGRAPHY = ('In 2025, approximately one-third of our revenue was from sales to '
                   'customers headquartered abroad, while approximately 80% was '
                   'from products shipped to locations abroad.')
CURRENT = ('The company recognizes revenue when control transfers to the customer.')


def candidate(cid, quote, pid=None):
    return {'candidate_id': cid, 'passage_id': pid or cid, 'quote': quote}


def selection(quote=CURRENT):
    return EvidenceSelection.model_validate({'quotes': [
        {'passage_id': 'valid-passage', 'quote': quote}
    ]})


def draft(interpretation):
    return FundamentalDraft.model_validate({'observations': [
        {'metric_key': 'revenue', 'passage_ids': ['valid-passage'],
         'interpretation': interpretation}
    ]})


def test_prior_year_customer_and_geography_quotes_not_selected_as_current():
    available = [candidate('c_1_4', QUOTE_CUSTOMERS),
                 candidate('c_2_2', QUOTE_GEOGRAPHY),
                 candidate('c_3_1', CURRENT)]
    result = filter_period_aligned_candidates(
        available, 'revenue', PERIOD,
        'What does the selected fiscal period disclose about revenue?')
    assert [c['candidate_id'] for c in result] == ['c_3_1']
    assert available[0]['quote'] == QUOTE_CUSTOMERS  # No mutation.


def test_explicit_history_comparison_can_use_older_quotes():
    data = [candidate('c1', QUOTE_CUSTOMERS)]
    assert filter_period_aligned_candidates(
        data, 'revenue', PERIOD, 'Compare 2025 and 2026 revenue concentration.') == data


def test_2026_reporting_sentence_is_allowed():
    quote = 'In 2026, revenue was recognized when control transferred.'
    assert filter_period_aligned_candidates(
        [candidate('c', quote)], 'revenue', PERIOD) == [candidate('c', quote)]


def test_no_year_sentences_preserved_not_certified_as_period_facts():
    available = [candidate('c', CURRENT)]
    assert filter_period_aligned_candidates(available, 'revenue', PERIOD) == available


def test_inventory_remains_unchanged():
    available = [candidate('c1', QUOTE_CUSTOMERS)]
    assert filter_period_aligned_candidates(available, 'inventory', PERIOD) == available


def test_all_historical_candidates_return_empty_for_safe_refusal():
    result = filter_period_aligned_candidates(
        [candidate('c1', QUOTE_CUSTOMERS), candidate('c2', QUOTE_GEOGRAPHY)],
        'revenue', PERIOD)
    assert result == []


def test_invalid_period_rejected_when_required():
    with pytest.raises(RuleViolation, match='financial_period_end_missing'):
        filter_period_aligned_candidates([candidate('c', CURRENT)], 'revenue', '')


@pytest.mark.parametrize('text', [
    'A majority of revenue came from major customers.',
    'Roughly one third of the revenue was international.',
    'The two proportions were similar.',
    'Shipment revenue comprised a similar proportion.',
    'Over half of revenue came from customers.',
    'Revenue came from the top ten customers.',
    'Almost eighty percent of revenue came from exports.',
    'Revenue doubled during the selected period.',
])
def test_written_numbers_and_ratio_comparisons_rejected(text):
    with pytest.raises(RuleViolation, match='unverified_numeric_narration'):
        validate_draft(draft(text), [{'key': 'revenue'}], selection())


def test_operating_income_numeric_words_rejected():
    d = FundamentalDraft.model_validate({'observations': [
        {'metric_key': 'operating_income', 'passage_ids': ['valid-passage'],
         'interpretation': 'Operating income was twice the prior level.'}
    ]})
    with pytest.raises(RuleViolation, match='unverified_numeric_narration'):
        validate_draft(d, [{'key': 'revenue'}, {'key': 'operating_income'}], selection())


def test_non_numeric_supported_qualitative_observation_remains_valid():
    d = draft('The filing describes the company revenue recognition policy.')
    assert validate_draft(d, [{'key': 'revenue'}], selection()) is d


def test_masking_written_quantities_does_not_modify_original_quote():
    original = QUOTE_GEOGRAPHY + ' ' + CURRENT
    original_evidence = selection(original)
    view = qualitative_fundamental_payload(
        'Describe customer shares in 2025 and 2026.', 'revenue',
        [{'key': 'revenue', 'value': 100}], original_evidence)
    safe_text = view['quotes'][0]['quote'].lower()
    assert '2025' not in safe_text and '80%' not in safe_text
    assert 'one-third' not in safe_text
    assert original_evidence.quotes[0].quote == original


def test_history_only_fake_service_refuses_before_model(tmp_path, monkeypatch):
    from tests.test_fundamental_focus import FocusService, FocusModel, run_focus

    def history_only(self, ticker, as_of, query, limit, accessions):
        return {
            'status': 'pass',
            'data': {'passages': [{'id': 'historic', 'excerpt': QUOTE_CUSTOMERS}]},
            'citations': [{'accession': 'synthetic-acc', 'filed': '2026-06-25',
                           'url': 'https://www.sec.gov/synthetic-test-only',
                           'locator': 'synthetic-2025'}],
        }

    monkeypatch.setattr(FocusService, 'evidence', history_only)
    model = FocusModel()
    job = run_focus(tmp_path, 'revenue', model)
    assert job['state'] == 'refused'
    assert job['error_code'] == 'no_period_aligned_quote_candidate'
    assert model.calls == []  # No generated interpretation from old period.
    assert job['result']['brief']['kind'] == 'facts_only'


def test_normal_revenue_fake_service_still_completes(tmp_path):
    from tests.test_fundamental_focus import FocusModel, run_focus
    model = FocusModel()
    job = run_focus(tmp_path, 'revenue', model)
    assert job['state'] == 'completed', job
    assert model.calls == ['EvidenceCandidateSelection', 'FundamentalDraft', 'QualityReview']
