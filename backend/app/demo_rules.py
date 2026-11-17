"""Deterministic evidence candidates, validation, and report rendering for BlueBridge.

No model text is allowed to become a financial fact or a source citation.
"""
import re

from app.agent_models import EvidenceSelection


class RuleViolation(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def evidence_candidates(passages, max_per_passage=5, max_total=25):
    """Extract short punctuation-terminated spans literally present in the supplied text.

    Excerpts may begin/end inside a sentence; those boundary fragments are skipped.
    This is lexical evidence eligibility, *not* a semantic relevance determination.
    """
    candidates = []
    for pi, passage in enumerate(passages):
        excerpt = passage.get('excerpt', '')
        if not isinstance(excerpt, str):
            continue
        found = 0
        # Only use chunks terminated by punctuation, excluding leading/trailing fragments.
        for si, match in enumerate(re.finditer(r'[^.!?;]+[.!?;]', excerpt)):
            if match.start() == 0 and not excerpt[:1].isupper():
                continue
            text = match.group().strip()
            if not (20 <= len(text) <= 300):
                continue
            if not any(ch.isalpha() for ch in text):
                continue
            assert text in excerpt
            candidates.append({
                'candidate_id': f'c_{pi+1}_{si+1}',
                'passage_id': passage['id'],
                'quote': text,
            })
            found += 1
            if found >= max_per_passage or len(candidates) >= max_total:
                break
        if len(candidates) >= max_total:
            break
    return candidates


def validated_candidate_selection(selection, candidates, passages):
    lookup = {c['candidate_id']: c for c in candidates}
    originals = {p['id']: p['excerpt'] for p in passages}
    result = []
    used_passages = set()
    for cid in selection.candidate_ids:
        candidate = lookup.get(cid)
        if candidate is None:
            raise RuleViolation('unknown_evidence_candidate')
        pid = candidate['passage_id']
        if pid in used_passages:
            raise RuleViolation('duplicate_evidence_selection')
        quote = candidate['quote']
        if not 10 <= len(quote) <= 300 or quote not in originals[pid]:
            raise RuleViolation('quote_not_in_eligible_source')
        used_passages.add(pid)
        result.append({'passage_id': pid, 'quote': quote})
    return EvidenceSelection.model_validate({'quotes': result})


def validate_draft(draft, facts, evidence):
    metric_keys = {x['key'] for x in facts}
    passage_ids = {q.passage_id for q in evidence.quotes}
    for observation in draft.observations:
        if observation.metric_key not in metric_keys:
            raise RuleViolation('unknown_metric_reference')
        if not set(observation.passage_ids).issubset(passage_ids):
            raise RuleViolation('unknown_evidence_reference')
        if re.search(r'[\d$%€£¥]', observation.interpretation):
            raise RuleViolation('unverified_numeric_narration')
    return draft


def validate_quality(review, observations):
    ids = {x['id'] for x in observations}
    returned = review.supported_observation_ids
    if len(returned) != len(set(returned)) or not set(returned).issubset(ids):
        raise RuleViolation('unknown_review_reference')
    if review.verdict == 'approve' and (set(returned) != ids or review.reason_codes != ['grounded']):
        raise RuleViolation('inconsistent_quality_approval')
    if review.verdict == 'reject' and review.reason_codes == ['grounded']:
        raise RuleViolation('inconsistent_quality_rejection')
    return review


def research_brief(baseline, approved_analysis=None, quality_review=None):
    """Always give a *labelled* brief when dated numerical evidence exists.

    Only model-approved qualitative observations appear, never rejected analysis.
    Sources and all numerical values are copied from the deterministic baseline.
    """
    reviewed = approved_analysis is not None
    lines = [
        f"# {baseline['ticker']} | SEC Filing Research Brief",
        '',
        f"**Information cutoff:** {baseline['as_of']}",
        f"**Fiscal period end:** {baseline['period_end']}",
        '**Status:** ' + ('Model-reviewed draft — human review required' if reviewed
                         else 'FACTS ONLY — AI interpretation withheld'),
        '',
        '## Financial facts (deterministic SEC snapshot)',
    ]
    for fact in baseline['facts']:
        value = fact['value']
        formatted = f'{value:,.2f}' if isinstance(value, (int, float)) else str(value)
        suffix = f"; accession {fact['accession']}" if 'accession' in fact else '; calculated by code'
        lines.append(f"- {fact['key']}: {formatted} ({fact['unit']}){suffix}")
    lines += ['', '## Filing-backed interpretation']
    if reviewed:
        for observation in approved_analysis['observations']:
            lines.append(f"- **{observation['metric_key']}** — {observation['interpretation']} "
                         f"(passage IDs: {', '.join(observation['passage_ids'])})")
    else:
        lines.append('No model-generated interpretation was released. The numeric facts above remain available.')
    lines += ['', '## Dated SEC sources']
    for citation in baseline.get('citations', []):
        if citation.get('filed', '') <= baseline['as_of']:
            lines.append(f"- Filed {citation['filed']}; accession {citation['accession']}; {citation['url']}")
    lines += ['', '## Limitations and review status']
    if quality_review and quality_review.get('verdict') == 'reject':
        lines.append('- The Quality model rejected the draft; review codes: '
                     + ', '.join(quality_review.get('reason_codes', [])) + '.')
    lines.extend([
        '- Evidence is limited to eligible selected-period filings available by the cutoff.',
        '- Qualitative interpretation may omit material context; source and quote checks do not certify semantic accuracy.',
        '- Roles use the same model provider; Quality review is not independent external verification.',
        '- Human review is required before sharing conclusions. No price prediction or trading recommendation.',
        '- Source-excerpt redistribution rights have not been certified; this brief includes citations rather than excerpts.',
    ])
    return {'kind': 'model_reviewed_draft' if reviewed else 'facts_only',
            'markdown': '\n'.join(lines) + '\n'}
