"""Seal new documentation only, without changing the old accepted manifest."""
import hashlib,json
from pathlib import Path
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256((R/p).read_bytes()).hexdigest()
def load(p):return json.loads((R/p).read_text(encoding='utf8'))
old=load('evidence/final/manifest.json')
assert len(old['files'])==100 and all(sha(p)==v for p,v in old['files'].items())
assert load('evidence/report-v2/document-checks.json')['status']=='PASS'
assert load('evidence/report-v2/review/examples-review.json')['status']=='PASS'
assert load('evidence/report-v2/review/content-review.json')['status']=='PASS'
excluded={'evidence/report-v2/manifest.json','evidence/report-v2/review/final-acceptance.json'}
files={}
for base in ['docs/report-v2','tools/report-v2','evidence/report-v2']:
    for p in sorted((R/base).rglob('*')):
        rel=p.relative_to(R).as_posix()
        if p.is_file() and rel not in excluded and '__pycache__' not in p.parts:
            files[rel]=sha(rel)
result=dict(status='PREPARED_FOR_INDEPENDENT_ACCEPTANCE',scope='Document expansion only; no new experiments or formal analysis; old100files verified unchanged.',created_utc=datetime.now(timezone.utc).isoformat(),previous_manifest=dict(path='evidence/final/manifest.json',sha256=sha('evidence/final/manifest.json'),verified_files=100),previous_acceptance=dict(path='docs/reviews/2026-12-06/final-delivery-acceptance.json',sha256=sha('docs/reviews/2026-12-06/final-delivery-acceptance.json')),files=files)
with (R/'evidence/report-v2/manifest.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
print(json.dumps(dict(new_files=len(files),manifest_sha256=sha('evidence/report-v2/manifest.json'),old_files_unchanged=100)))
