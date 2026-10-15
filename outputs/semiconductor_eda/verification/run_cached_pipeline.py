"""Rebuild the report from cached sources; does not silently refresh data."""
import pathlib,subprocess,sys
p=pathlib.Path(__file__).resolve().parent
for script in ['parse_documents.py','rebuild_financials.py','manual_source_repairs.py','revision_ledger.py','finalize_report.py']:
 subprocess.run([sys.executable,str(p/script)],check=True)
