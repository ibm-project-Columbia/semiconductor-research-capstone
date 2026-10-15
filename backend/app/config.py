from pathlib import Path
import os
ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.environ.get('CAPSTONE_DB', ROOT/'data/snapshot.sqlite')).resolve()
AUDIT_PATH = Path(os.environ.get('CAPSTONE_AUDIT', ROOT/'data/runs.jsonl')).resolve()
