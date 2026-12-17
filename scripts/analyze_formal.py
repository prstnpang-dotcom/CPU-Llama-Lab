"""Formal main analysis requires exact freeze, independent approval and three complete attempts."""
import argparse,datetime,hashlib,json,math,pathlib
from formal_gate import load_freeze,sha
from analyze import check_schedule,check_run_report,summarize
from session_validation import validate_session
from run_policy import parse_utc

def collect(freeze,digest,accepted):
 if accepted.get('status')!='PASS' or accepted.get('freeze_sha256')!=digest or set(accepted.get('accepted_sessions',{}))!=set(freeze['sessions']):raise ValueError('incomplete accepted sessions')
 records=[];previous_end=None;attempts=set()
 for session in freeze['sessions']:
  paths=accepted['accepted_sessions'][session];raw=pathlib.Path(paths['raw']);report=json.loads(pathlib.Path(paths['report']).read_text());rows=[json.loads(x) for x in raw.read_text().splitlines() if x.strip()]
  check_run_report(rows,report,sha(raw))
  if report.get('session_id')!=session or report.get('freeze_sha256')!=digest or not report.get('attempt_id') or report['attempt_id'] in attempts or not report.get('process_id'):raise ValueError('invalid accepted attempt')
  attempts.add(report['attempt_id'])
  for key,value in freeze['identity'].items():
   if report.get('identity',{}).get(key)!=value:raise ValueError('frozen session identity mismatch '+key)
  if report.get('numerical_mode')!=freeze['numerical_mode'] or report.get('kernel_id')!=freeze['kernel_id']:raise ValueError('session mode/kernel mismatch')
  start=datetime.datetime.fromisoformat(report['session_start_utc'].replace('Z','+00:00'));end=datetime.datetime.fromisoformat(report['session_end_utc'].replace('Z','+00:00'))
  if start.tzinfo is None or end.tzinfo is None or end<=start:raise ValueError('invalid session timestamps')
  if previous_end is not None:
   actual=(start-previous_end).total_seconds()
   declared=report.get('cooldown_seconds')
   if isinstance(declared,bool) or not isinstance(declared,(int,float)) or not math.isfinite(declared):raise ValueError('cooldown_seconds must be a finite number for every session after the first')
   if actual<600 or declared<600:raise ValueError('insufficient elapsed cooling')
   prev=parse_utc(report.get('prev_session_end_utc'),'prev_session_end_utc')
   if prev!=previous_end:raise ValueError('previous session timestamp mismatch')
  previous_end=end
  for row in rows:
   if row.get('phase')!='formal' or row.get('session_id')!=session or row.get('attempt_id')!=report['attempt_id'] or row.get('process_id')!=report['process_id'] or row.get('freeze_sha256')!=digest or row.get('kernel_id')!=freeze['kernel_id']:raise ValueError('row session/freeze mismatch')
  records.extend(rows)
 if len(records)!=freeze['expected_rows']:raise ValueError('formal row count mismatch')
 schedule=[json.loads(x) for x in pathlib.Path(freeze['schedule']['path']).read_text().splitlines() if x.strip()];check_schedule(records,schedule)
 if [r['run_id'] for r in records]!=[r['run_id'] for r in schedule]:raise ValueError('actual formal order differs from schedule')
 return records

def validate_accepted(freeze,digest,accepted):
 schedule=[json.loads(x) for x in pathlib.Path(freeze['schedule']['path']).read_text().splitlines() if x.strip()];manifest=json.loads(pathlib.Path(freeze['dataset_manifest']).read_text())
 for session,paths in accepted.get('accepted_sessions',{}).items():
  report=json.loads(pathlib.Path(paths['report']).read_text())
  if pathlib.Path(paths['raw']).resolve()!=(pathlib.Path(paths['report']).parent/'raw.jsonl').resolve():raise ValueError('accepted raw path differs from validator input')
  validate_session(paths['report'],[r for r in schedule if r['session_id']==session],report['identity'],digest,stage='mechanism-formal' if freeze['study_kind']=='mechanism' else 'formal',manifest=manifest,min_cooldown=600)
 return collect(freeze,digest,accepted)

def main():
 p=argparse.ArgumentParser();p.add_argument('--freeze',required=True);p.add_argument('--authorization',required=True);p.add_argument('--accepted-sessions',required=True);p.add_argument('--out',required=True);a=p.parse_args();freeze,digest=load_freeze(a.freeze,a.authorization)
 roles={x['role']:x for x in freeze['bound_files']}
 if roles.get('formal_analysis',{}).get('sha256')!=sha(__file__):raise ValueError('formal analysis entrypoint not frozen')
 if roles.get('session_validation',{}).get('sha256')!=sha(pathlib.Path(__file__).parent/'session_validation.py'):raise ValueError('session validator not frozen')
 accepted=json.loads(pathlib.Path(a.accepted_sessions).read_text());records=validate_accepted(freeze,digest,accepted)
 if freeze['study_kind']=='mechanism':
  from analyze_mechanism import summarize_mechanism
  if roles.get('mechanism_analysis',{}).get('sha256')!=sha(pathlib.Path(__file__).parent/'analyze_mechanism.py'):raise ValueError('mechanism analysis not frozen')
  result=summarize_mechanism(records)
 else:result=summarize(records,allow_formal=True)
 result.update(freeze_sha256=digest,accepted_sessions_sha256=sha(a.accepted_sessions),formal_analysis_sha256=sha(__file__));out=pathlib.Path(a.out)
 if out.exists():raise ValueError('refusing overwrite')
 out.mkdir(parents=True);(out/'report.json').write_text(json.dumps(result,indent=2));print('PASS',len(records),'frozen formal measurements')
if __name__=='__main__':main()
