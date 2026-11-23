"""Offline regression tests for number-masked Fundamental input.

No live IBM calls. The actual SEC source quotes are never edited.
"""
import json
import re
import pytest
from app.agent_models import EvidenceSelection, FundamentalDraft
from app.demo_rules import qualitative_fundamental_payload, validate_draft, RuleViolation

SOURCE = ('Revenue was $41,456,000 in 2026. Customer demand may affect revenue. '
          'The average price increased by 12%.')


def chosen():
    return EvidenceSelection.model_validate({'quotes': [{
        'passage_id': 'abc2026', 'quote': SOURCE[:210]
    }]})


@pytest.mark.parametrize('focus', ['revenue', 'profitability'])
def test_research_focus_sees_masked_view_without_changing_original(focus):
    selection = chosen()
    view = qualitative_fundamental_payload('Describe revenue in 2026 and $41,456,000', focus,
                                           [{'key': 'revenue', 'value': 41456000}], selection)
    assert view['facts'] == [{'key': 'revenue'}]
    assert not re.search(r'[\d$%€£¥]', view['question'])
    assert not re.search(r'[\d$%€£¥]', view['quotes'][0]['quote'])
    assert '[numeric detail omitted]' in view['quotes'][0]['quote']
    assert selection.quotes[0].quote == SOURCE
    assert selection.quotes[0].passage_id == view['quotes'][0]['passage_id']


def test_inventory_baseline_unmodified():
    selection = chosen()
    view = qualitative_fundamental_payload('In 2026, what inventory risks?', 'inventory',
                                           [{'key': 'inventory', 'value': 100}], selection)
    assert view['quotes'][0]['quote'] == SOURCE
    assert view['question'] == 'In 2026, what inventory risks?'


def test_digit_bearing_model_output_still_refused():
    selection = chosen()
    bad = FundamentalDraft.model_validate({'observations': [{
        'metric_key': 'revenue', 'passage_ids': ['abc2026'],
        'interpretation': 'Revenue was $41,456,000 in the fiscal period.'}]})
    with pytest.raises(RuleViolation, match='unverified_numeric_narration'):
        validate_draft(bad, [{'key': 'revenue'}], selection)


def test_valid_qualitative_output_still_validates_with_original_quote():
    selection = chosen()
    good = FundamentalDraft.model_validate({'observations': [{
        'metric_key': 'revenue', 'passage_ids': ['abc2026'],
        'interpretation': 'Customer demand may affect revenue.'}]})
    assert validate_draft(good, [{'key': 'revenue'}], selection) is good


def test_live_workflow_keeps_full_quotation_for_quality(tmp_path, monkeypatch):
    # One synthetic SEC sentence containing actual digits. The model only gets
    # a masked reading view; Quality gets the original validated quotation.
    from tests.test_fundamental_focus import FocusService, FocusModel, run_focus

    original = ('The company recognizes revenue when control transfers to the customer. '
                'Revenue totaled $41,456,000 in 2026.')

    def evidence(self, ticker, as_of, query, limit, accessions):
        return {
            'status': 'pass',
            'data': {'passages': [{'id': 'test-passage', 'excerpt': original}]},
            'citations': [{'accession': 'synthetic-acc', 'filed': '2026-06-25',
                           'url': 'https://www.sec.gov/synthetic-test-only'}],
        }

    monkeypatch.setattr(FocusService, 'evidence', evidence)
    model = FocusModel()
    job = run_focus(tmp_path, 'revenue', model)
    assert job['state'] == 'completed', job
    fundamental_input = model.payloads[1]
    quality_input = model.payloads[2]
    assert '$41,456,000' not in fundamental_input['quotes'][0]['quote']
    assert '2026' not in fundamental_input['quotes'][0]['quote']
    assert quality_input['quotes'][0]['quote'] in original
    assert '$41,456,000' in quality_input['quotes'][0]['quote']
