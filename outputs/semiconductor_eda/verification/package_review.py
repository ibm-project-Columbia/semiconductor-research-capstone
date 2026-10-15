import pathlib,json,zipfile,ast,csv,sqlite3
from bs4 import BeautifulSoup
P=pathlib.Path(__file__).resolve().parent;D=P.parent
for p in P.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
soup=BeautifulSoup((D/'report.html').read_text(),'html.parser')
for img in soup.find_all('img'):assert (D/img['src']).is_file()
assert len(soup.find_all('section'))>=12
con=sqlite3.connect(D/'research.sqlite');assert con.execute('select count(*) from quarter_panel_current where ticker not in (\'GFS\',\'SNDK\')').fetchone()[0]==650;con.close()
files=[D/x for x in ['report.html','report.md','coverage_current.png','inventory_intensity_current.png','company_quarter_panel_current.csv','quarterly_metrics_current_lineage.csv','filing_denominator_coverage_current.csv','remaining_missing_metrics_current.csv','descriptive_company_summary_current.csv','latest_company_snapshot.csv','earnings_filing_events_conservative.csv']]
files+=list(P.glob('*.py'))+list(P.glob('*.csv'))+list(P.glob('*.json'))+list(P.glob('*.md'))+[P/'.env.example']
# Exclude bulky full-history adjustment factors, not just downloaded narrative documents.
files=[x for x in files if x.name not in ['price_factor_reconstruction.csv']]
readme='''# Semiconductor EDA review package\n\nSnapshot cutoff: 2026-10-05. Open semiconductor_eda/report.html.\n\nContains the current financial panel, provenance/evidence tables, refreshed report, source manifests, validation results and scripts. This is a research review package, not licensed commercial data. No secrets are included.\n\nOmitted: approximately 1 GB of original financial documents, the narrative text corpus, bulk SEC JSON snapshots, the SQLite database, raw full-history price files and the full price-factor reconstruction table. These remain in the local workspace; source URLs/checksums and failures are included.\n\nCached full rebuild requires those local source files and the project Python environment. Run verification/run_cached_pipeline.py locally; the archive alone is not a self-contained full-source rebuild. Core numeric outputs and validation tables can be reviewed from this archive.\n\nAcquisition scripts perform public network requests. Respect provider terms/rate limits; no account or successful download establishes commercial redistribution rights. IBM live tests and independent licensed full-history market-data verification require credentials/entitlements.\n'''
archive=D.parent/'Semiconductor_EDA_Package.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 z.writestr('README.md',readme)
 for p in sorted(set(files)):z.write(p,str(pathlib.Path('semiconductor_eda')/p.relative_to(D)))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None;n=len(z.namelist())
result={'python_syntax':'pass','html_images_exist':'pass','current_sqlite_core_periods':650,'zip_crc':'pass','archive_entries':n,'archive_bytes':archive.stat().st_size,'account_secrets_included':False,'raw_documents_and_prices_included':False}
(P/'delivery_validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
