"""Opt-in relocation of legacy source paths for a cached EDA rebuild, after restoration."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
OLD='/Users/mac/Documents/Codex/2026-10-05/w-z-a/'
files=[ROOT/'outputs/semiconductor_eda/verification'/n for n in ['document_manifest.json','mirror_document_checks.json']]
for path in files:
    text=path.read_text()
    if OLD in text:
        backup=path.with_suffix(path.suffix+'.original')
        if not backup.exists():backup.write_text(text)
        updated=text.replace(OLD,str(ROOT)+'/');json.loads(updated);path.write_text(updated)
        print('Relocated '+str(path.relative_to(ROOT))+'; original retained.')
