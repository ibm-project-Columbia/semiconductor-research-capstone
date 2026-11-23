"""Regression checks for Service.evidence's query-dependent excerpt windows."""
import hashlib
import pytest

from app.demo_rules import RuleViolation, merge_focused_evidence

CUTOFF = '2026-10-05'
ACC = '0000723125-26-000015'
BASE_META = {'accession': ACC, 'filed': '2026-06-25',
             'url': 'https://www.sec.gov/example', 'locator': 'char_0_5000'}
RISK = ('Future shipments may be impacted by changing customer demand. '
        'This could reduce revenue under adverse market conditions.')
DISCLOSURE = ('Net sales increased in the reported fiscal period due to higher product '
              'shipments. Revenue performance is discussed in results of operations.')


def response(excerpt, *, source=None, passage_id='same', bad_hash=False,
             include_hash=True, source_type='public_SEC_document_mirror_unlicensed_for_redistribution'):
    passage = {'id': passage_id, 'excerpt': excerpt,
               'untrusted_source_text': True, 'source_type': source_type}
    citation = dict(BASE_META if source is None else source)
    if include_hash:
        citation['excerpt_sha256'] = ('bad' if bad_hash else
              hashlib.sha256(excerpt.encode('utf-8')).hexdigest())
    return {'status': 'pass', 'data': {'passages': [passage]}, 'citations': [citation]}


def test_same_id_different_windows_choose_better_excerpt_with_matching_hash():
    # Exactly what Service.evidence produces across different query strings.
    merged = merge_focused_evidence([response(RISK), response(DISCLOSURE)],
                                    'revenue', CUTOFF, {ACC})
    assert len(merged['data']['passages']) == 1
    assert merged['data']['passages'][0]['excerpt'] == DISCLOSURE
    assert merged['citations'][0]['excerpt_sha256'] == hashlib.sha256(DISCLOSURE.encode()).hexdigest()


def test_reversed_query_order_is_equally_safe():
    merged = merge_focused_evidence([response(DISCLOSURE), response(RISK)],
                                    'revenue', CUTOFF, {ACC})
    assert merged['data']['passages'][0]['excerpt'] == DISCLOSURE


def test_true_source_locator_conflict_is_refused():
    different = dict(BASE_META, locator='char_5000_10000')
    with pytest.raises(RuleViolation, match='evidence_source_conflict'):
        merge_focused_evidence([response(RISK), response(DISCLOSURE, source=different)],
                               'revenue', CUTOFF, {ACC})


def test_source_type_conflict_is_refused():
    with pytest.raises(RuleViolation, match='evidence_source_conflict'):
        merge_focused_evidence([response(RISK), response(DISCLOSURE, source_type='other')],
                               'revenue', CUTOFF, {ACC})


def test_invalid_excerpt_hash_is_refused():
    with pytest.raises(RuleViolation, match='evidence_excerpt_hash_mismatch'):
        merge_focused_evidence([response(DISCLOSURE, bad_hash=True)],
                               'revenue', CUTOFF, {ACC})


def test_different_windows_without_hashes_still_refuse():
    with pytest.raises(RuleViolation, match='evidence_source_conflict'):
        merge_focused_evidence([response(RISK, include_hash=False),
                                response(DISCLOSURE, include_hash=False)],
                               'revenue', CUTOFF, {ACC})


def test_future_filing_excluded_even_with_valid_hash():
    future = dict(BASE_META, filed='2026-11-15')
    merged = merge_focused_evidence([response(DISCLOSURE, source=future), response(RISK)],
                                    'revenue', CUTOFF, {ACC})
    assert merged['data']['passages'][0]['excerpt'] == RISK


def test_no_duplicate_passages_across_repeated_search_hits():
    merged = merge_focused_evidence([response(DISCLOSURE)] * 3,
                                    'revenue', CUTOFF, {ACC})
    assert len(merged['data']['passages']) == 1


def test_real_service_query_windows_share_id_but_have_valid_distinct_hashes(tmp_path):
    """Use Service.evidence itself to prevent this regression, not just mocks."""
    import json
    import sqlite3
    from app.service import Service

    db = tmp_path / 'minimal_source.sqlite'
    # One filing passage contains both phrases separated by >1200 characters.
    body = ('Net sales were reported for the fiscal period. ' +
            ('Operations and business activities were discussed. ' * 32) +
            'Revenue was discussed at the end of the section.')
    with sqlite3.connect(db) as conn:
        conn.execute('CREATE TABLE metadata(key TEXT, value TEXT)')
        conn.executemany('INSERT INTO metadata VALUES (?, ?)', [
            ('snapshot_id', json.dumps('synthetic-id')),
            ('cutoff', json.dumps(CUTOFF)),
        ])
        conn.execute('CREATE TABLE companies(ticker TEXT, core INTEGER)')
        conn.execute('INSERT INTO companies VALUES (?, ?)', ('MU', 1))
        conn.execute('CREATE TABLE filings(accession TEXT, filed TEXT, accepted TEXT)')
        conn.execute('INSERT INTO filings VALUES (?, ?, ?)', (ACC, '2026-06-25', None))
        conn.execute('CREATE TABLE passages(id TEXT, ticker TEXT, accession TEXT, '
                     'filed TEXT, text TEXT, source_type TEXT, url TEXT, locator TEXT)')
        conn.execute('INSERT INTO passages VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (
            'stable-id', 'MU', ACC, '2026-06-25', body,
            'public_SEC_document_mirror_unlicensed_for_redistribution',
            'https://www.sec.gov/example', 'char_0_5000',
        ))
        conn.execute('CREATE VIRTUAL TABLE passage_search USING fts5(id UNINDEXED, body)')
        conn.execute('INSERT INTO passage_search(id, body) VALUES (?, ?)', ('stable-id', body))
    service = Service(db)
    first = service.evidence('MU', CUTOFF, 'net sales', limit=5, accessions=[ACC])
    second = service.evidence('MU', CUTOFF, 'revenue', limit=5, accessions=[ACC])
    assert first['data']['passages'][0]['id'] == second['data']['passages'][0]['id']
    assert first['data']['passages'][0]['excerpt'] != second['data']['passages'][0]['excerpt']
    merged = merge_focused_evidence([first, second], 'revenue', CUTOFF, {ACC})
    assert len(merged['data']['passages']) == len(merged['citations']) == 1
    assert merged['citations'][0]['excerpt_sha256'] == hashlib.sha256(
        merged['data']['passages'][0]['excerpt'].encode()).hexdigest()
