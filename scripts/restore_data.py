"""Restore checksum-verified local research data without network access or unsafe paths."""
from pathlib import Path
import argparse,hashlib,json,tempfile,zipfile,shutil
ROOT=Path(__file__).resolve().parents[1]
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--verify-only',action='store_true');args=parser.parse_args()
    manifest=json.loads((ROOT/'data_manifest.json').read_text())
    with tempfile.TemporaryFile() as stream:
        digest=hashlib.sha256()
        for part in manifest['volumes']:
            path=ROOT/'data_volumes'/part['name']
            if path.stat().st_size!=part['bytes'] or sha(path)!=part['sha256']:raise SystemExit('Volume checksum mismatch: '+part['name'])
            with path.open('rb') as f:
                while chunk:=f.read(1024*1024):stream.write(chunk);digest.update(chunk)
        if digest.hexdigest()!=manifest['archive_sha256']:raise SystemExit('Combined archive checksum mismatch')
        stream.seek(0)
        expected={r['path']:r for r in manifest['files'] if r['storage']=='data_volumes'}
        with zipfile.ZipFile(stream) as z:
            if set(z.namelist())!=set(expected):raise SystemExit('Archive inventory mismatch')
            for info in z.infolist():
                target=(ROOT/info.filename).resolve()
                if ROOT not in target.parents:raise SystemExit('Unsafe archive path')
                if args.verify_only:
                    with z.open(info) as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
                    if actual!=expected[info.filename]['sha256']:raise SystemExit('Archived file checksum mismatch: '+info.filename)
                    continue
                if target.exists():
                    if sha(target)!=expected[info.filename]['sha256']:raise SystemExit('Existing file differs; move it aside first: '+info.filename)
                    continue
                target.parent.mkdir(parents=True,exist_ok=True)
                with z.open(info) as src,target.open('wb') as dst:shutil.copyfileobj(src,dst)
                if sha(target)!=expected[info.filename]['sha256']:raise SystemExit('Restored checksum mismatch: '+info.filename)
    print(('Verified' if args.verify_only else 'Restored')+f' {len(expected)} archived files; no network requests.')
if __name__=='__main__':main()
