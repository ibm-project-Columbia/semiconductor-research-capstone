"""Mutable workflow state is kept separate from the read-only financial snapshot."""
from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4
import sqlite3,json,hashlib

def utcnow():return datetime.now(timezone.utc).isoformat()
def fingerprint(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
class JobStore:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.db() as c:c.executescript('''
          PRAGMA journal_mode=WAL;
          CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,request TEXT NOT NULL,input_hash TEXT NOT NULL,idempotency_key TEXT UNIQUE,snapshot_id TEXT NOT NULL,state TEXT NOT NULL,result TEXT,error_code TEXT,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS steps(job_id TEXT,role TEXT,input_hash TEXT,output TEXT NOT NULL,created_at TEXT NOT NULL,PRIMARY KEY(job_id,role));
          CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT,job_id TEXT NOT NULL,role TEXT NOT NULL,state TEXT NOT NULL,detail TEXT NOT NULL,created_at TEXT NOT NULL);
        ''')
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.path,timeout=5);c.row_factory=sqlite3.Row;c.execute('PRAGMA busy_timeout=5000')
        try:
            with c:yield c
        finally:c.close()
    def create(self,request,snapshot,key=None):
        raw=json.dumps(request,sort_keys=True);digest=fingerprint({'request':request,'snapshot_id':snapshot})
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            old=c.execute('SELECT * FROM jobs WHERE idempotency_key=?',(key,)).fetchone() if key else None
            if old:
                if old['input_hash']!=digest:raise ValueError('idempotency_conflict')
                return old['id'],False
            if c.execute("SELECT count(*) FROM jobs WHERE state IN ('queued','running')").fetchone()[0]>=10:raise ValueError('queue_full')
            ident=str(uuid4());now=utcnow()
            c.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?)',(ident,raw,digest,key,snapshot,'queued',None,None,now,now))
        self.event(ident,'Supervisor','queued','Research task accepted with explicit ticker and cutoff.')
        return ident,True
    def get(self,ident):
        with self.db() as c:
            r=c.execute('SELECT * FROM jobs WHERE id=?',(ident,)).fetchone()
            if not r:return None
            data=dict(r);data['request']=json.loads(data['request']);data['result']=json.loads(data['result']) if data['result'] else None
            data.pop('idempotency_key');data.pop('input_hash')
            data['events']=[dict(e) for e in c.execute('SELECT seq,role,state,detail,created_at FROM events WHERE job_id=? ORDER BY seq',(ident,))]
            data['checkpoints']=[dict(s) for s in c.execute('SELECT role,created_at FROM steps WHERE job_id=? ORDER BY created_at',(ident,))]
            return data
    def state(self,ident,state,result=None,error=None):
        with self.db() as c:c.execute('UPDATE jobs SET state=?,result=?,error_code=?,updated_at=? WHERE id=?',(state,json.dumps(result) if result is not None else None,error,utcnow(),ident))
    def event(self,ident,role,state,detail):
        with self.db() as c:c.execute('INSERT INTO events(job_id,role,state,detail,created_at) VALUES(?,?,?,?,?)',(ident,role,state,detail,utcnow()))
    def checkpoint(self,ident,role,digest):
        with self.db() as c:r=c.execute('SELECT output FROM steps WHERE job_id=? AND role=? AND input_hash=?',(ident,role,digest)).fetchone()
        return json.loads(r[0]) if r else None
    def save(self,ident,role,digest,output):
        with self.db() as c:c.execute('INSERT OR REPLACE INTO steps VALUES(?,?,?,?,?)',(ident,role,digest,json.dumps(output),utcnow()))
    def claim(self):
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE');r=c.execute("SELECT id FROM jobs WHERE state='queued' ORDER BY created_at LIMIT 1").fetchone()
            if r:c.execute("UPDATE jobs SET state='running',updated_at=? WHERE id=?",(utcnow(),r['id']))
        return r['id'] if r else None
    def recover(self):
        # Called only after the embedded runner obtains its exclusive POSIX file lock.
        with self.db() as c:
            rows=c.execute("SELECT id FROM jobs WHERE state='running'").fetchall()
            c.execute("UPDATE jobs SET state='interrupted',error_code='worker_interrupted',updated_at=? WHERE state='running'",(utcnow(),))
        for r in rows:self.event(r['id'],'Supervisor','interrupted','Previous process ended; explicit resume is available.')
    def resume(self,ident):
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT state FROM jobs WHERE id=?',(ident,)).fetchone()
            if not r:raise KeyError(ident)
            if r['state'] not in {'waiting_for_model','failed','interrupted'}:raise ValueError('job_not_resumable')
            if c.execute("SELECT count(*) FROM jobs WHERE state IN ('queued','running')").fetchone()[0]>=10:raise ValueError('queue_full')
            c.execute("UPDATE jobs SET state='queued',result=NULL,error_code=NULL,updated_at=? WHERE id=?",(utcnow(),ident))
        self.event(ident,'Supervisor','queued','Explicit resume requested; compatible checkpoints may be reused.')
