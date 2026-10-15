"""Compile a separate API index from the approved CSV snapshot. Never mutate EDA files."""
from pathlib import Path
import csv, json, hashlib, sqlite3, re, os, datetime
ROOT = Path(__file__).resolve().parents[2]
EDA = ROOT / 'outputs/semiconductor_eda'
AUDIT = ROOT / 'outputs/semiconductor_data_audit'
DEST = ROOT / 'backend/data/snapshot.sqlite'
CUTOFF = '2026-10-05'
TAGS = {'inventory': ['InventoryNet']}

def build(dest=DEST):
    dest = Path(dest); dest.parent.mkdir(parents=True, exist_ok=True)
    temp = dest.with_suffix('.building.sqlite')
    if temp.exists(): temp.unlink()
    sources = {
        'metrics': EDA/'quarterly_metrics_current_lineage.csv',
        'facts': EDA/'verification/all_fact_versions.csv',
        'filings': AUDIT/'filing_index.csv',
        'companies': AUDIT/'company_coverage.csv',
        'chunks': EDA/'verification/narrative_chunks.jsonl',
    }
    hashes = {k: hashlib.file_digest(p.open('rb'), 'sha256').hexdigest() for k,p in sources.items()}
    snapshot_id = 'sec-2026-10-05-' + hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()[:12]
    db = sqlite3.connect(temp)
    db.executescript('''
    CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    CREATE TABLE companies(ticker TEXT PRIMARY KEY,name TEXT,peer_group TEXT,cik TEXT,core INTEGER);
    CREATE TABLE filings(accession TEXT PRIMARY KEY,ticker TEXT,form TEXT,filed TEXT,report_date TEXT,accepted TEXT,url TEXT);
    CREATE TABLE metrics(ticker TEXT,metric TEXT,period_end TEXT,value REAL,filed TEXT,accession TEXT,prior_accession TEXT,lineage TEXT,PRIMARY KEY(ticker,metric,period_end));
    CREATE INDEX metric_lookup ON metrics(ticker,period_end,filed);
    CREATE TABLE inventory_versions(ticker TEXT,period_end TEXT,filed TEXT,accession TEXT,value REAL,PRIMARY KEY(ticker,period_end,accession,value));
    CREATE TABLE dependency_dates(accession TEXT PRIMARY KEY,filed TEXT);
    CREATE TABLE passages(id TEXT PRIMARY KEY,ticker TEXT,accession TEXT,filed TEXT,url TEXT,locator TEXT,source_type TEXT,text TEXT);
    CREATE INDEX passage_eligibility ON passages(ticker,filed);
    CREATE VIRTUAL TABLE passage_search USING fts5(id UNINDEXED,text,tokenize='unicode61');
    ''')
    def read(name):
        with sources[name].open(newline='') as f: yield from csv.DictReader(f)
    for r in read('companies'):
        db.execute('INSERT INTO companies VALUES(?,?,?,?,?)',(r['ticker'],r['name'],r['group_provisional'],r['cik'],int(r['ticker'] not in {'GFS','SNDK'})))
    filings = {}
    for r in read('filings'):
        if r['filed'] > CUTOFF: continue
        filings[r['accession']] = r
        db.execute('INSERT OR IGNORE INTO filings VALUES(?,?,?,?,?,?,?)',(r['accession'],r['ticker'],r['form'],r['filed'],r['report_date'],r['accepted'],r['document_url']))
    for r in read('metrics'):
        if r['filed'] > CUTOFF: raise ValueError('Source metric exceeds approved snapshot cutoff')
        db.execute('INSERT INTO metrics VALUES(?,?,?,?,?,?,?,?)',(r['ticker'],r['metric'],r['end'],float(r['value']),r['filed'],r['accession'],r.get('prior_accession',''),json.dumps(r)))
    dates = {}
    for r in read('facts'):
        if not r['filed'] or r['filed'] > CUTOFF: continue
        acc = r['accn']; dates[acc] = max(r['filed'],dates.get(acc,''))
        if r['taxonomy']=='us-gaap' and r['tag']=='InventoryNet' and r['unit']=='USD':
            db.execute('INSERT OR IGNORE INTO inventory_versions VALUES(?,?,?,?,?)',(r['ticker'],r['end'],r['filed'],acc,float(r['val'])))
    db.executemany('INSERT INTO dependency_dates VALUES(?,?)',dates.items())
    indexed=0; excluded=0
    with sources['chunks'].open() as f:
        for line in f:
            r=json.loads(line); acc=r['document']; fil=filings.get(acc)
            # Undated annual-report PDFs cannot be asserted available at a historical cutoff.
            if not fil or fil['ticker'] != r['ticker']:
                excluded+=1; continue
            key=hashlib.sha256((acc+'\0'+r['locator']+'\0'+r['text']).encode()).hexdigest()
            if db.execute('SELECT 1 FROM passages WHERE id=?',(key,)).fetchone(): continue
            db.execute('INSERT INTO passages VALUES(?,?,?,?,?,?,?,?)',(key,r['ticker'],acc,fil['filed'],r['source_url'],r['locator'],r.get('source_type','unverified_source_type'),r['text']))
            db.execute('INSERT INTO passage_search VALUES(?,?)',(key,r['text'])); indexed+=1
    meta={'snapshot_id':snapshot_id,'cutoff':CUTOFF,'source_hashes':hashes,'indexed_passages':indexed,'excluded_undated_or_unmatched_chunks':excluded,'version_policy':'first_report','ai_enabled':False,'built_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'availability_basis':'SEC filing date and acceptance, calendar-date cutoff at end of day America/New_York; not earliest public release','source_scope':'25-company current-universe research sample, not a survivorship-free universe; no commercial data certification'}
    db.executemany('INSERT INTO metadata VALUES(?,?)',[(k,json.dumps(v)) for k,v in meta.items()]);db.commit()
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert db.execute('SELECT count(*) FROM companies WHERE core=1').fetchone()[0]==25
    count=db.execute('SELECT count(*) FROM (SELECT m.ticker,m.period_end FROM metrics m JOIN companies c USING(ticker) WHERE c.core=1 GROUP BY m.ticker,m.period_end)').fetchone()[0]
    assert count==650, count
    db.close();os.replace(temp,dest)
    print(json.dumps({'path':str(dest),'snapshot_id':snapshot_id,'core_periods':count,'passages':indexed,'excluded_chunks':excluded},indent=2))
    return meta
if __name__=='__main__': build()
