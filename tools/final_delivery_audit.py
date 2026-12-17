"""Final read-only evidence audit; creates new manifest, never runs experiments."""
import hashlib,json,subprocess,sys,platform
from datetime import datetime,timezone
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'evidence/final'
def load(p):return json.loads((root/p).read_text(encoding='utf8'))
def sha(p):return hashlib.sha256((root/p).read_bytes()).hexdigest()
checks={}
for study in ['main','mechanism']:
    checks[study+'_analysis_reproduction']=load(f'results/derived/{study}-formal/report.json')==load(f'evidence/verification/final-reproduction/{study}/report.json')
checks['independent_statistics']=load('evidence/verification/formal-analysis-recompute/comparison.json')['status']=='PASS'
checks['independent_memory']=load('docs/reviews/2026-12-06/memory-result-acceptance.json')['status']=='PASS'
checks['e3_summary']=load('evidence/verification/e3-margin-summary/report.json')['status']=='PASS'
checks['74_tests_pass']='Ran 74 tests' in (root/'evidence/verification/final-tests/stderr.txt').read_text() and (root/'evidence/verification/final-tests/stderr.txt').read_text().rstrip().endswith('OK')
checks['no_lock']=not (root/'evidence/PILOT_RUNNING.lock').exists()
checks['memory_released']=load('evidence/launches/mechanism-memory-v1-keepawake/release.json')['reason']=='runner_exited'
assert all(checks.values()),checks
files=set()
for name in ['main','mechanism']:
    for base in [f'evidence/freezes/{name}-v1',f'results/derived/{name}-formal']:
        files.update(p.relative_to(root).as_posix() for p in (root/base).rglob('*') if p.is_file())
    accepted=load(f'results/{name}-formal-v1/accepted_sessions.json')
    files.add(f'results/{name}-formal-v1/accepted_sessions.json')
    for paths in accepted['accepted_sessions'].values():
        files.update(str(v).replace('\\','/') for v in paths.values() if isinstance(v,str) and (root/v).is_file())
for base in ['docs/figures/main-formal','docs/figures/mechanism-v2','docs/figures/margins','docs/figures/development','docs/pdf','results/mechanism-memory-v1','evidence/verification/formal-analysis-recompute','evidence/verification/final-reproduction','evidence/verification/e3-margin-summary','evidence/verification/final-tests']:
    files.update(p.relative_to(root).as_posix() for p in (root/base).rglob('*') if p.is_file())
for rel in ['README.md','AI_USAGE.md','docs/DELIVERY_INDEX.md','docs/report-en.md','docs/summary-en.md','docs/reproduce.md','docs/report-evidence-map.md','docs/claims.csv','docs/cv-project-descriptions.md','docs/AI_USAGE.md','docs/contributions.md','docs/architecture.md','docs/learning-checkpoint-20261204.md','presentation/plot_study.py','presentation/plot_supporting_evidence.py','scripts/render_report.py','tools/final_delivery_audit.py']:
    assert (root/rel).is_file(),rel
    files.add(rel)
for p in (root/'docs/reviews/2026-12-06').glob('*.json'):
    if p.name!='final-delivery-acceptance.json':files.add(p.relative_to(root).as_posix())
files.update(p.relative_to(root).as_posix() for p in (root/'tests').glob('test_*.py'))
files.update('evidence/final/'+name for name in ['commands.json','visual-review.json','pdf-structural-review.json','reproduction-review.json'])
manifest=dict(status='PASS',created_utc=datetime.now(timezone.utc).isoformat(),checks=checks,files={p:sha(p) for p in sorted(files)},
    git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
    git_status=subprocess.check_output(['git','status','--short'],cwd=root,text=True),
    scope='Local accepted deliverables; excludes final acceptance itself to avoid circular hashes, volatile coordination logs, private weight/corpus content and failed historical attempts already retained separately.',
    limitations=['User mastery unverified','Clean-machine reproduction not run','Windows ASan is not Linux leak testing','Frozen harness post-study limitations remain','GitHub not authorized'])
with (out/'manifest.json').open('x',encoding='utf8') as f:json.dump(manifest,f,indent=2)
print('MANIFEST',len(files),'files',sha('evidence/final/manifest.json'))
