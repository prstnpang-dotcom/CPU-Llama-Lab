"""Read-only validation of the completed main formal study's reports (no statistics, no analysis outputs).

Run from the repository root:
  .venv\\Scripts\\python.exe -X utf8 evidence/verification/main-formal-completion/validate_main_reports.py --out evidence/verification/main-formal-completion/main-report-validation.json
"""
import argparse,hashlib,json,pathlib,sys,os
ROOT=pathlib.Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'scripts'));os.chdir(ROOT)
from formal_gate import load_freeze
from session_validation import validate_session
from analyze_formal import validate_accepted
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out_file=pathlib.Path(a.out)
if out_file.exists():raise SystemExit('refusing overwrite')
FREEZE='evidence/freezes/main-v1/freeze.json';AUTH='docs/reviews/2026-12-04/main-formal-authorization.json';OUT=pathlib.Path('results/main-formal-v1')
freeze,digest=load_freeze(FREEZE,AUTH)
state=json.loads((OUT/'state.json').read_text());top=json.loads((OUT/'report.json').read_text());accepted=json.loads((OUT/'accepted_sessions.json').read_text())
manifest=json.loads(pathlib.Path(freeze['dataset_manifest']).read_text());schedule=[json.loads(x) for x in pathlib.Path(freeze['schedule']['path']).read_text().splitlines() if x.strip()]
sessions={}
for s in freeze['sessions']:
 report=pathlib.Path(accepted['accepted_sessions'][s]['report'])
 rep,rows=validate_session(report,[r for r in schedule if r['session_id']==s],state['identity'],digest,'formal',manifest,600)
 sessions[s]=dict(report=str(report),report_sha256=sha(report),raw_sha256=sha(report.parent/'raw.jsonl'),validate_session='PASS',rows=len(rows),warmup_rows=rep['warmup_rows'],attempt_id=rep['attempt_id'],process_id=rep['process_id'],start=rep['session_start_utc'],end=rep['session_end_utc'],cooldown_anchor_utc=rep.get('cooldown_anchor_utc'),cooldown_seconds=rep.get('cooldown_seconds'),resume_permit_hash=rep.get('resume_permit_hash'))
records=validate_accepted(freeze,digest,accepted)
derived=b''.join((pathlib.Path(accepted['accepted_sessions'][s]['raw'])).read_bytes() for s in freeze['sessions'])
result=dict(schema='main-report-validation-v1',scope='read-only structural/identity validation of accepted main-study reports; no effect statistics computed',
 freeze_sha256=digest,authorization_sha256=sha(AUTH),top_report_status=top['status'],top_report_rows=top.get('rows'),top_report_raw_sha256=top.get('raw_sha256'),derived_raw_sha256_actual=sha(OUT/'raw.jsonl'),
 derived_raw_equals_concatenated_accepted_raws=(hashlib.sha256(derived).hexdigest()==sha(OUT/'raw.jsonl')),top_raw_hash_matches=top.get('raw_sha256')==sha(OUT/'raw.jsonl'),
 accepted_sessions_json_sha256=sha(OUT/'accepted_sessions.json'),state_sha256=sha(OUT/'state.json'),state_attempts=[(x['attempt_id'],x['status']) for x in state['attempts']],
 sessions=sessions,validate_accepted='PASS',validate_accepted_rows=len(records),expected_rows=freeze['expected_rows'],
 invalidated_attempt_retained=dict(report_sha256=sha(OUT/'session-3-attempt-1/report.json'),raw_sha256=sha(OUT/'session-3-attempt-1/raw.jsonl'),excluded_from_accepted=all('attempt-1' not in v['report'] or not v['report'].endswith('session-3-attempt-1\\report.json') for v in accepted['accepted_sessions'].values())))
out_file.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({k:result[k] for k in ('top_report_status','top_report_rows','validate_accepted_rows','expected_rows','top_raw_hash_matches','derived_raw_equals_concatenated_accepted_raws')}));print({s:(v['validate_session'],v['rows'],v['attempt_id'],v['cooldown_seconds']) for s,v in sessions.items()})
