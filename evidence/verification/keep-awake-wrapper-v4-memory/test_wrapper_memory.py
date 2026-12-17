"""Focused wrapper checks: no model launch; retain commands and immutable-input hashes."""
import datetime, hashlib, json, pathlib, subprocess
ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=pathlib.Path(__file__).resolve().parent
PS=r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
WRAPPER=ROOT/'tools/run_with_keep_awake.ps1'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig')) if pathlib.Path(p).exists() else None
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
if (OUT/'report.json').exists():raise RuntimeError('never overwrite a test run')
watch=set(['tools/launch_frozen_study.ps1','tools/check_launch_survival.ps1'])
for study in ['main','mechanism']:
 f=ROOT/f'evidence/freezes/{study}-v1/freeze.json';watch.add(str(f.relative_to(ROOT)))
 watch.update(x['path'] for x in load(f)['bound_files'])
 for p in (ROOT/f'results/{study}-formal-v1').rglob('*'):
  if p.is_file():watch.add(str(p.relative_to(ROOT)))
before={p:sha(ROOT/p) for p in sorted(watch)}
results=[]
def wrap(name,args):
 cmd=[PS,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(WRAPPER),'-LogDir',str(OUT/name),*args]
 with (OUT/f'{name}.stdout.txt').open('w') as o,(OUT/f'{name}.stderr.txt').open('w') as e:
  q=subprocess.run(cmd,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=o,stderr=e,timeout=90)
 return q.returncode,cmd
def rec(name,ok,rc,cmd,**details):
 results.append(dict(case=name,passed=bool(ok),exit_code=rc,command=cmd,**details));print(name,'PASS' if ok else 'FAIL',flush=True)
def released(name):return load(OUT/name/'release.json')
base=['-Mode','dryrun','-MaxSeconds','60','-Freeze','evidence/freezes/mechanism-v1/freeze.json','-ExpectedFreezeSha256',sha(ROOT/'evidence/freezes/mechanism-v1/freeze.json'),'-Authorization','docs/reviews/2026-12-04/mechanism-formal-authorization.json','-ExpectedAuthorizationSha256',sha(ROOT/'docs/reviews/2026-12-04/mechanism-formal-authorization.json')]
for name,args in {
 'memory-resume':['-ResumePermit','absent'],
 'memory-resume-sha-only':['-ExpectedResumePermitSha256','0'*64],
 'memory-orphan-unknown':['-OrphanRecord','absent'],
 'memory-orphan-sha-unknown':['-ExpectedOrphanRecordSha256','0'*64],
}.items():
 rc,cmd=wrap(name,['-Mode','selftest','-MaxSeconds','10','-LauncherMode','memory',*args]);r=released(name)
 ok=rc!=0 and not (OUT/name/'held.json').exists()
 if 'resume' in name:ok=ok and rc==2 and r and r['status']=='REFUSED_NOT_ACQUIRED'
 rec(name,ok,rc,cmd,release=r)
name='selftest';rc,cmd=wrap(name,['-Mode','selftest','-MaxSeconds','10','-SelfTestHoldSeconds','1']);r=released(name)
rec(name,rc==0 and r and r['status']=='RELEASED' and r['acquire_thread_id']==r['release_thread_id'],rc,cmd,release=r)
for name,extra,expected in [('memory-dryrun',['-LauncherMode','memory'],'memory'),('formal-default-dryrun',[],'formal'),('memory-detach-dryrun',['-LauncherMode','memory','-Detach'],'memory')]:
 target=f'evidence/verification/keep-awake-wrapper-v4-memory/{name}-probe-output'
 logs=f'evidence/verification/keep-awake-wrapper-v4-memory/{name}-launcher'
 rc,cmd=wrap(name,[*base,'-Out',target,'-LauncherLogDir',logs,'-CooldownAfterState','results/mechanism-formal-v1/state.json','-CooldownSeconds','600',*extra])
 r=released(name);p=load(OUT/name/'launcher-stdout.txt');plan=p.get('plan',{}) if p else {}
 script='scripts/measure_memory.py' if expected=='memory' else 'scripts/run_experiments.py'
 argv=f'"{ROOT / ".venv/Scripts/python.exe"}" -X utf8 {script} '
 if expected=='formal':argv+='--phase formal '
 argv+='--freeze evidence/freezes/mechanism-v1/freeze.json '+('--authorization' if expected=='memory' else '--acceptance')+' docs/reviews/2026-12-04/mechanism-formal-authorization.json --out '+target
 ok=rc==0 and p and p['status']=='DRY_RUN_NOT_LAUNCHED' and plan.get('mode')==expected and plan.get('exact_command')==argv and r and r['status']=='RELEASED' and r['reason']=='dryrun_complete' and r['acquire_thread_id']==r['release_thread_id']
 ok=ok and not (ROOT/target).exists() and not (ROOT/logs).exists() and not (ROOT/'evidence/PILOT_RUNNING.lock').exists()
 rec(name,ok,rc,cmd,exact_command=plan.get('exact_command'),expected_command=argv,release=r,plan_expected_rows=plan.get('expected_rows'),memory_probe_actual_rows=4 if expected=='memory' else None)
after={p:sha(ROOT/p) for p in before}
report=dict(status='PASS' if all(r['passed'] for r in results) and before==after else 'FAIL',at_utc=now(),wrapper_sha256=sha(WRAPPER),previous_wrapper_sha256=sha(ROOT/'evidence/tool-snapshots/run_with_keep_awake-4044692e/run_with_keep_awake.ps1'),cases=results,immutable_files_unchanged=before==after,immutable_sha256=after,no_real_launch=True,notes=['Memory plan expected_rows=72 is inherited from the mechanism timing freeze; actual memory probe has four rows.','Orphan options remain unsupported by this wrapper and fail PowerShell parameter binding before acquire.'])
(OUT/'report.json').write_text(json.dumps(report,indent=2))
print(report['status']);raise SystemExit(0 if report['status']=='PASS' else 1)
