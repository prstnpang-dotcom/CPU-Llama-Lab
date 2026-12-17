"""Focused tests for the cross-study cooldown pass-through in tools/run_with_keep_awake.ps1 (no benchmark; file outputs)."""
import datetime,hashlib,json,pathlib,shutil,subprocess,time
ROOT=pathlib.Path(r'D:\AI-Projects\CPU-Llama-Lab');OUT=ROOT/'evidence/verification/keep-awake-wrapper-v3-cooldown';PS=r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def load(p):p=pathlib.Path(p);return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else None
OUT.mkdir(parents=True,exist_ok=False);shutil.copy2(__file__,OUT/'test_wrapper_cooldown.py');results=[]
WATCH=['tools/launch_frozen_study.ps1','tools/check_launch_survival.ps1','scripts/run_experiments.py','scripts/run_policy.py','scripts/persistent_benchmark.py','scripts/session_validation.py','scripts/measure_memory.py','evidence/freezes/main-v1/freeze.json','evidence/freezes/mechanism-v1/freeze.json','docs/reviews/2026-12-04/mechanism-formal-authorization.json','build/kernel-v2/Release/benchmark_server.exe','build/kernel-v2/build-manifest.json','results/main-formal-v1/state.json','results/main-formal-v1/report.json','results/main-formal-v1/accepted_sessions.json','results/main-formal-v1/raw.jsonl','evidence/tool-snapshots/run_with_keep_awake-aa3041c5/run_with_keep_awake.ps1']
before={p:sha(ROOT/p) for p in WATCH}
E2=['-Freeze','evidence/freezes/mechanism-v1/freeze.json','-ExpectedFreezeSha256','3b8d348a126e6dd6950edcf86729f850e6d0a58a7e9c05230aec5b15213679da','-Authorization','docs/reviews/2026-12-04/mechanism-formal-authorization.json','-ExpectedAuthorizationSha256','e283ea214e432aa691d8f8d8d955de42a5945e0bd08f2fadafbfa2f5fe01edb0','-Out','results/mechanism-formal-v1','-LauncherLogDir','evidence/launches/mechanism-formal-v1']
def wrap(name,args,timeout=300):
 o=open(OUT/f'{name}.stdout.txt','w');e=open(OUT/f'{name}.stderr.txt','w')
 q=subprocess.run([PS,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tools/run_with_keep_awake.ps1'),'-LogDir',str(OUT/name),*args],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=o,stderr=e,timeout=timeout);o.close();e.close();return q.returncode
def rec(name,expected,ok,**d):results.append(dict(case=name,expected=expected,passed=bool(ok),**d));print(name,'PASS' if ok else 'FAIL')
def state(name):return load(OUT/name/'held.json'),load(OUT/name/'release.json')
absent=lambda:not (ROOT/'evidence/launches/mechanism-formal-v1').exists() and not (ROOT/'results/mechanism-formal-v1').exists() and not (ROOT/'evidence/PILOT_RUNNING.lock').exists()
for name,args in {'refuse-cooldown-599':['-Mode','dryrun','-MaxSeconds','300',*E2,'-CooldownAfterState','results/main-formal-v1/state.json','-CooldownSeconds','599'],
 'refuse-cooldown-seconds-without-state':['-Mode','dryrun','-MaxSeconds','300',*E2,'-CooldownSeconds','900'],
 'refuse-cooldown-state-missing':['-Mode','dryrun','-MaxSeconds','300',*E2,'-CooldownAfterState','results/does-not-exist/state.json'],
 'refuse-selftest-with-cooldown':['-Mode','selftest','-MaxSeconds','30','-CooldownAfterState','results/main-formal-v1/state.json']}.items():
 rc=wrap(name,args);h,r=state(name);rec(name,'exit 2; REFUSED_NOT_ACQUIRED; no held.json',rc==2 and h is None and r and r['status']=='REFUSED_NOT_ACQUIRED',exit_code=rc,release=r)
rc=wrap('selftest-sanity',['-Mode','selftest','-MaxSeconds','30','-SelfTestHoldSeconds','2']);h,r=state('selftest-sanity')
rec('selftest-sanity','exit 0; HELD then RELEASED on same thread',rc==0 and h and r['status']=='RELEASED' and r['reason']=='selftest_hold_complete' and r['acquire_thread_id']==r['release_thread_id'],exit_code=rc,release=r)
rc=wrap('dryrun-e2-valid-cooldown',['-Mode','dryrun','-MaxSeconds','300',*E2,'-CooldownAfterState','results/main-formal-v1/state.json','-CooldownSeconds','600'])
h,r=state('dryrun-e2-valid-cooldown');plan=load(OUT/'dryrun-e2-valid-cooldown/launcher-stdout.txt');cd=plan['plan']['cross_study_cooldown'] if plan else None
rec('dryrun-e2-valid-cooldown','exit 0; launcher DRY_RUN_NOT_LAUNCHED with cross_study_cooldown >= 600 from main state; nothing created; RELEASED dryrun_complete',
 rc==0 and h and r['status']=='RELEASED' and r['reason']=='dryrun_complete' and plan['status']=='DRY_RUN_NOT_LAUNCHED' and cd and cd['required_seconds']==600 and cd['elapsed_seconds']>=600 and cd['previous_state_sha256']==before['results/main-formal-v1/state.json'] and absent(),
 exit_code=rc,exact_command=plan['plan']['exact_command'] if plan else None,cross_study_cooldown=cd,plan_freeze_sha256=plan['plan']['freeze_sha256'] if plan else None,plan_authorization_sha256=plan['plan']['authorization_sha256'] if plan else None,expected_rows=plan['plan']['expected_rows'] if plan else None,timeout_seconds=plan['plan']['timeout_seconds'] if plan else None,release=r)
synthetic=OUT/'synthetic-recent-state.json';synthetic.write_text(json.dumps({'last_process_end_utc':now(),'attempts':[],'note':'synthetic test input: a previous study that ended just now'}))
rc=wrap('dryrun-e2-cooldown-not-satisfied',['-Mode','dryrun','-MaxSeconds','300',*E2,'-CooldownAfterState',str(synthetic),'-CooldownSeconds','600'])
h,r=state('dryrun-e2-cooldown-not-satisfied');err=(OUT/'dryrun-e2-cooldown-not-satisfied/launcher-stderr.txt').read_text(encoding='utf-8-sig',errors='replace') if (OUT/'dryrun-e2-cooldown-not-satisfied/launcher-stderr.txt').exists() else ''
rec('dryrun-e2-cooldown-not-satisfied','original launcher refuses (cooldown not satisfied); wrapper exit 4, RELEASED dryrun_failed; nothing created',rc==4 and h and r['status']=='RELEASED' and r['reason']=='dryrun_failed' and 'cooldown not satisfied' in err and absent(),exit_code=rc,launcher_stderr_excerpt=err.strip().splitlines()[0] if err.strip() else None,release=r)
after={p:sha(ROOT/p) for p in WATCH}
report=dict(schema='wrapper-verification-v1',status='PASS' if all(x['passed'] for x in results) and before==after else 'FAIL',tested_at_utc=now(),wrapper_sha256=sha(ROOT/'tools/run_with_keep_awake.ps1'),previous_wrapper_sha256='aa3041c5a7e1c2eb636600a508fe229a461cce3a9e6abaac6f3f7184b235485a',cases=results,watched_files_unchanged=before==after,watched_file_sha256=after,no_benchmark=True,
 notes=['Only tools/run_with_keep_awake.ps1 changed (cooldown pass-through). The original launcher enforces the cooldown.','Limitation unchanged: cannot block explicit user or application sleep requests.'])
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(report['status'],sha(OUT/'report.json'))
