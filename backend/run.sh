#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -f data/snapshot.sqlite ]; then .venv/bin/python scripts/build_snapshot.py; fi
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "${CAPSTONE_PORT:-8000}"
