"""Deterministic evidence candidates, validation, and report rendering for BlueBridge.

No model text is allowed to become a financial fact or a source citation.
"""
import hashlib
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


# Lexical ranking only changes which *already eligible, exact-source* passages
# and quotations the model sees. It is not proof of semantic support.
_FOCUS_SIGNALS = {
    'revenue': (
        ('net sales', 12), ('net revenue', 12), ('total revenue', 12),
        ('recognized revenue', 11), ('revenue recognized', 11),
        ('results of operations', 5), ('revenue', 2), ('sales', 2),
    ),
    'profitability': (
        ('operating income', 14), ('operating profit', 14),
        ('operating margin', 12), ('operating expenses', 11),
        ('results of operations', 6), ('cost of sales', 4),
        ('cost of revenue', 4), ('gross margin', 1),
    ),
}

_DIRECT_PATTERNS = {
    'revenue': (
        r'\b(?:net sales|net revenue|total revenue)\b',
        r'\b(?:revenue|sales) (?:was|were|increased|decreased|recognized|for the|from products)\b',
        r'\brevenues? (?:of|totaled|recognized from)\b',
    ),
    'profitability': (
        r'\boperating (?:income|profit|margin|expenses|loss)\b',
        r'\bincome from operations\b',
    ),
}
_RISK_PHRASES = (
    'may result in', 'could result in', 'may not be able', 'could adversely',
    'may adversely', 'might result in', 'risk factors', 'future periods',
    'may impact', 'could impact', 'would impact', 'revenue targets',
)


def direct_focus_match(text, focus):
    """Conservative keyword indication, never a semantic certification."""
    return any(re.search(p, text, re.I) for p in _DIRECT_PATTERNS.get(focus, ()))


def focus_relevance_score(text, focus):
    """Prefer historical disclosure to forward-looking risk-only language."""
    signals = _FOCUS_SIGNALS.get(focus)
    if signals is None:
        return 0
    lowered = text.lower()
    score = sum(weight for phrase, weight in signals if phrase in lowered)
    if direct_focus_match(text, focus):
        score += 18
    if any(phrase in lowered for phrase in _RISK_PHRASES):
        score -= 13
    if 'table of contents' in lowered:
        score -= 8
    if focus == 'profitability' and 'gross margin' in lowered and not direct_focus_match(text, focus):
        score -= 6  # Gross margin is not operating profitability.
    return score


def rank_candidates_by_focus(candidates, focus):
    """Sort exact candidate quotes; do not alter IDs, provenance or quote text."""
    if focus not in _FOCUS_SIGNALS:
        return list(candidates)  # Preserve the working Inventory path.
    return sorted(candidates,
                  key=lambda c: focus_relevance_score(c['quote'], focus),
                  reverse=True)


def focused_evidence_queries(focus, original_query):
    """Small bounded query expansion; same cutoff and accession filters every time."""
    extras = {
        'revenue': ('net sales', 'revenue'),
        'profitability': ('operating income', 'operating expenses'),
    }.get(focus)
    return tuple(dict.fromkeys((*extras, original_query))) if extras else (original_query,)


def merge_focused_evidence(responses, focus, cutoff, allowed_accessions, limit=5):
    """Merge query-dependent excerpts of the same eligible SEC passage safely.

    Service.evidence() returns a stable passage ID but chooses an excerpt window
    based on the search terms. Identical passage IDs can therefore legitimately
    have different excerpt text and excerpt_sha256 values. Only those *two*
    fields may vary. Preserve the exact excerpt/citation pair selected; never
    synthesize or combine source text. Genuine metadata and hash conflicts refuse.
    """
    selected_by_id = {}

    def provenance(passage, citation):
        return ({k: v for k, v in passage.items() if k != 'excerpt'},
                {k: v for k, v in citation.items() if k != 'excerpt_sha256'})

    def valid_excerpt_hash(citation, excerpt):
        sha = citation.get('excerpt_sha256')
        return (sha is None or (isinstance(sha, str) and
                sha == hashlib.sha256(excerpt.encode('utf-8')).hexdigest()))

    for response in responses:
        if not isinstance(response, dict) or response.get('status') != 'pass':
            continue
        passages = response.get('data', {}).get('passages', [])
        citations = response.get('citations', [])
        if len(passages) != len(citations):
            continue  # Cannot safely pair passages with their citation metadata.
        for passage, citation in zip(passages, citations):
            if not isinstance(passage, dict) or not isinstance(citation, dict):
                continue
            pid, excerpt = passage.get('id'), passage.get('excerpt')
            if not isinstance(pid, str) or not isinstance(excerpt, str):
                continue
            if (citation.get('accession') not in allowed_accessions or
                    not isinstance(citation.get('filed'), str) or
                    citation['filed'] > cutoff):
                continue
            if not valid_excerpt_hash(citation, excerpt):
                raise RuleViolation('evidence_excerpt_hash_mismatch')

            previous = selected_by_id.get(pid)
            if previous is None:
                selected_by_id[pid] = (passage, citation)
                continue

            old_passage, old_citation = previous
            if provenance(passage, citation) != provenance(old_passage, old_citation):
                raise RuleViolation('evidence_source_conflict')

            if excerpt != old_passage['excerpt']:
                # Without hashes we cannot certify that the differing windows
                # of the same ID were both retrieved intact from the Service.
                if not (citation.get('excerpt_sha256') and
                        old_citation.get('excerpt_sha256')):
                    raise RuleViolation('evidence_source_conflict')
                if focus_relevance_score(excerpt, focus) > focus_relevance_score(
                        old_passage['excerpt'], focus):
                    selected_by_id[pid] = (passage, citation)
            elif (citation.get('excerpt_sha256') and
                  not old_citation.get('excerpt_sha256')):
                # Prefer verified provenance for equivalent source text.
                selected_by_id[pid] = (passage, citation)

    rows = list(selected_by_id.values())
    rows.sort(key=lambda pair: focus_relevance_score(pair[0]['excerpt'], focus),
              reverse=True)
    selected = rows[:limit]
    return {
        'status': 'pass',
        'data': {
            'passages': [row[0] for row in selected],
            'ranking': 'eligible selected-period filings; focus relevance ranked',
            'commercial_rights_verified': False,
        },
        'citations': [row[1] for row in selected],
    }


def extract_period_basis(lineage, metric_keys, period_end):
    """Expose dates actually present in metric lineage; never infer quarterly/YTD."""
    result = {}
    for key in metric_keys:
        lin = lineage.get(key, {})
        start = next((lin.get(k) for k in ('start', 'period_start', 'start_date')
                      if isinstance(lin.get(k), str) and
                      re.fullmatch(r'\d{4}-\d{2}-\d{2}', lin[k])), None)
        end = next((lin.get(k) for k in ('end', 'period_end', 'end_date')
                    if isinstance(lin.get(k), str) and
                    re.fullmatch(r'\d{4}-\d{2}-\d{2}', lin[k])), None)
        if end and end != period_end:
            raise RuleViolation('financial_period_end_mismatch')
        result[key] = {'start': start, 'end': end,
                       'verified_interval': bool(start and end)}
    intervals = {(result[k]['start'], result[k]['end']) for k in metric_keys
                 if result[k]['verified_interval']}
    if len(intervals) > 1:
        raise RuleViolation('incompatible_metric_periods')
    return result


def filter_period_aligned_candidates(candidates, focus, period_end, question=''):
    """Do not present explicitly older-year statements as current-period evidence.

    This is a conservative *lexical* scope guard, not a guarantee that any
    remaining quotation discusses the requested fiscal period. Original quotes,
    IDs, source citations and validation rules remain unchanged. A question
    explicitly asking for historic comparisons may legitimately use prior years.
    """
    if focus not in {'revenue', 'profitability'}:
        return list(candidates)  # Do not change the working Inventory path.
    if not isinstance(period_end, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', period_end):
        raise RuleViolation('financial_period_end_missing')
    requested_year = period_end[:4]
    historical_requested = bool(re.search(
        r'\b(compare|comparison|historical|prior\s+year|previous\s+year|year.over.year|versus)\b',
        question or '', re.I
    )) or bool({y for y in re.findall(r'\b(?:19|20)\d{2}\b', question or '')
                  if y != requested_year})
    if historical_requested:
        return list(candidates)
    result = []
    for c in candidates:
        years = set(re.findall(r'\b(?:19|20)\d{2}\b', c['quote']))
        if years and requested_year not in years:
            # e.g. Micron's 2026 filing discussing 2025 customer shares.
            continue
        result.append(c)
    return result


# Numeric assertions are not safe merely because the model spells numbers out.
# This guard is intentionally conservative for Revenue and Profitability drafts.
_QUANTITATIVE_WORDING = re.compile(
    r'\b(?:similar\s+(?:proportions?|shares?|ratios?)|'
    r'comparable\s+(?:proportions?|shares?|ratios?)|'
    r'(?:one|two|three|four|five|six|seven|eight|nine|ten|'
    r'eleven|twelve|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|'
    r'hundred|thousand|million|billion)|'
    r'half|halves|(?:one|two|three|four)[ -](?:quarters?|thirds?)|majority|minority|'
    r'percent(?:age)?s?|twice|double(?:d)?|triple(?:d)?)\b',
    re.I
)


def one_candidate_per_passage(candidates):
    """Offer the model only the highest-ranked candidate from each passage.

    The caller must apply thematic ranking first. Exact quotations and IDs
    are never changed; the strict validator still rejects duplicate choices.
    """
    result = []
    seen = set()
    for candidate in candidates:
        passage_id = candidate['passage_id']
        if passage_id in seen:
            continue
        seen.add(passage_id)
        result.append(candidate)
    return result


def _numeric_masked_reading_view(text):
    """Mask numeric strings only in Fundamental's untrusted reading context.

    This is NOT a source quotation or a published excerpt. The exact original
    quotation is retained in EvidenceSelection and checked by Quality. Never
    substitute this view for an original quote, citation, or financial fact.
    """
    pattern = r'(?<![A-Za-z0-9])(?:[$€£¥]\s*)?\d+(?:[.,:/%\-]\d+)*%?'
    masked = re.sub(pattern, '[numeric detail omitted]', text)
    # Also avoid conveying number words and verbal ratios to the draft model.
    # The originals remain available to FilingEvidence and Quality only.
    return _QUANTITATIVE_WORDING.sub('[quantitative wording omitted]', masked)


def qualitative_fundamental_payload(question, focus, facts, selected_evidence):
    """Numeric-safe *reading view* for Fundamental; original evidence is intact.

    For the two previously failing focuses, mask source numbers and dates that
    would otherwise be easy for the model to copy into interpretation. Actual
    financial amounts remain available only to deterministic Data and Quality.
    FilingEvidence, validate_draft(), and Quality still receive originals.
    Preserve the successful Inventory path unchanged.
    """
    original_quotes = selected_evidence.model_dump()['quotes']
    if focus in {'revenue', 'profitability'}:
        question = _numeric_masked_reading_view(question)
        reading_quotes = [
            {**q, 'quote': _numeric_masked_reading_view(q['quote'])}
            for q in original_quotes
        ]
    else:
        reading_quotes = original_quotes
    return {
        'question': question,
        'focus': focus,
        'facts': [{'key': fact['key']} for fact in facts],
        'quotes': reading_quotes,
    }


def validate_draft(draft, facts, evidence, focus=None):
    metric_keys = {x['key'] for x in facts}
    passage_ids = {q.passage_id for q in evidence.quotes}
    for observation in draft.observations:
        if observation.metric_key not in metric_keys:
            raise RuleViolation('unknown_metric_reference')
        if not set(observation.passage_ids).issubset(passage_ids):
            raise RuleViolation('unknown_evidence_reference')
        match = re.search(r'[\d$%€£¥]', observation.interpretation)
        if match:
            # Safe diagnostic: never log the raw model interpretation or SEC text.
            char_type = ('digit' if match.group().isdigit()
                         else 'currency_or_percent_symbol')
            print(f'[Fundamental Validation] unverified_numeric_narration '
                  f'character_type={char_type}', flush=True)
            raise RuleViolation('unverified_numeric_narration')
        focused_narration = (focus in {'revenue', 'profitability'} or
                             focus is None and
                             (metric_keys == {'revenue'} or
                              'operating_income' in metric_keys))
        if focused_narration and _QUANTITATIVE_WORDING.search(
                observation.interpretation):
            # Do not log untrusted model text (may contain source excerpts).
            print('[Fundamental Validation] unverified_numeric_narration '
                  'character_type=written_quantity', flush=True)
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
    period_basis = baseline.get('period_basis', {})
    if period_basis:
        lines += ['', '## Reporting-period basis']
        for key, dates in period_basis.items():
            if dates.get('verified_interval'):
                lines.append(f"- {key}: source duration {dates['start']} through {dates['end']}.")
            else:
                lines.append(f'- {key}: duration start/end not fully verified from the supplied metric lineage; '
                             'do not assume this is a single-quarter amount.')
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
