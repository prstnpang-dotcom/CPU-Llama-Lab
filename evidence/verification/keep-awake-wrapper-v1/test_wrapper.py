"""Tests for tools/run_with_keep_awake.ps1: no benchmark; outputs to files (never pipes)."""
import datetime,hashlib,json,pathlib,shutil,subprocess,sys,time
ROOT=pathlib.Path(r'D:\AI-Projects\CPU-Llama-Lab');OUT=ROOT/'evidence/verification/keep-awake-wrapper-v1';PS=r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def load(p):p=pathlib.Path(p);return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else None
OUT.mkdir(parents=True,exist_ok=False);shutil.copy2(__file__,OUT/'test_wrapper.py');results=[]
WATCH=['tools/run_with_keep_awake.ps1','tools/launch_frozen_study.ps1','tools/check_launch_survival.ps1','tools/keep_awake.py','tools/start_keep_awake.ps1','scripts/run_experiments.py','scripts/run_policy.py','scripts/persistent_benchmark.py','scripts/session_validation.py','evidence/freezes/main-v1/freeze.json','build/kernel-v2/Release/benchmark_server.exe','build/kernel-v2/build-manifest.json','results/main-formal-v1/state.json','results/main-formal-v1/report.json','results/main-formal-v1/session-3-attempt-1/report.json','results/main-formal-v1/session-3-attempt-1/raw.jsonl','docs/reviews/2026-12-05/main-session3-resume-permit.json']
before={p:sha(ROOT/p) for p in WATCH}
def wrap(name,args,timeout=240):
 o=open(OUT/f'{name}.stdout.txt','w');e=open(OUT/f'{name}.stderr.txt','w')
 q=subprocess.run([PS,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tools/run_with_keep_awake.ps1'),'-LogDir',str(OUT/name),*args],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=o,stderr=e,timeout=timeout);o.close();e.close();return q.returncode
def rec(name,expected,ok,**d):results.append(dict(case=name,expected=expected,passed=bool(ok),**d));print(name,'PASS' if ok else 'FAIL')
def state(name):return load(OUT/name/'held.json'),load(OUT/name/'release.json')
# self-test hold and release
rc=wrap('selftest-hold',['-Mode','selftest','-MaxSeconds','30','-SelfTestHoldSeconds','2']);h,r=state('selftest-hold')
rec('selftest-hold','exit 0; HELD then RELEASED (selftest_hold_complete) on the same thread',rc==0 and h and h['status']=='HELD' and r['status']=='RELEASED' and r['reason']=='selftest_hold_complete' and r['acquire_thread_id']==r['release_thread_id'],exit_code=rc,held=h,release=r)
rc=wrap('selftest-expiry',['-Mode','selftest','-MaxSeconds','1','-SelfTestHoldSeconds','5']);h,r=state('selftest-expiry')
rec('selftest-expiry','exit 0; RELEASED by safety_expiry after about 1 s',rc==0 and h and r['status']=='RELEASED' and r['reason']=='safety_expiry' and 0.9<=r['held_seconds']<3,exit_code=rc,release=r)
rc=wrap('selftest-acquire-failure',['-Mode','selftest','-MaxSeconds','30','-SelfTestFailAcquire']);h,r=state('selftest-acquire-failure')
rec('selftest-acquire-failure','exit 3; ACQUIRE_FAILED; no held.json (never claims HELD)',rc==3 and h is None and r and r['status']=='ACQUIRE_FAILED',exit_code=rc,release=r)
pre=OUT/'existing.stop';pre.write_text('x')
refusals={'refuse-max-0':['-Mode','selftest','-MaxSeconds','0'],'refuse-max-over':['-Mode','selftest','-MaxSeconds','43201'],'refuse-max-negative':['-Mode','selftest','-MaxSeconds','-5'],'refuse-poll-0':['-Mode','selftest','-MaxSeconds','30','-PollSeconds','0'],'refuse-hold-0':['-Mode','selftest','-MaxSeconds','30','-SelfTestHoldSeconds','0'],'refuse-stopfile-exists':['-Mode','selftest','-MaxSeconds','30','-StopFile',str(pre)],'refuse-run-missing-params':['-Mode','run','-MaxSeconds','30'],
 'refuse-wrong-permit-sha':['-Mode','dryrun','-MaxSeconds','60','-Freeze','evidence/freezes/main-v1/freeze.json','-ExpectedFreezeSha256','caa7044479a00a77d2c257f46d37047267911fe52ea8e7815a8eae2d7e6317ef','-Authorization','docs/reviews/2026-12-04/main-formal-authorization.json','-ExpectedAuthorizationSha256','6b6fe73ac2e47e29d19e200d07fa3b245cc7aa215b6b10dd20d64f95c39692d6','-Out','results/main-formal-v1','-LauncherLogDir','evidence/launches/main-formal-v1-session3-attempt2','-ResumePermit','docs/reviews/2026-12-05/main-session3-resume-permit.json','-ExpectedResumePermitSha256','0'*64]}
for name,args in refusals.items():
 rc=wrap(name,args);h,r=state(name);rec(name,'exit 2; REFUSED_NOT_ACQUIRED; no held.json',rc==2 and h is None and r and r['status']=='REFUSED_NOT_ACQUIRED',exit_code=rc,release=r)
rc=wrap('selftest-hold',['-Mode','selftest','-MaxSeconds','30']);rec('refuse-existing-log-dir','exit 2; existing directory not modified',rc==2 and load(OUT/'selftest-hold/release.json')['reason']=='selftest_hold_complete',exit_code=rc)
# detached self-test released by stop file
stop=OUT/'detached.stop';o=open(OUT/'selftest-detached.driver.txt','w')
q=subprocess.run([PS,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tools/run_with_keep_awake.ps1'),'-Mode','selftest','-LogDir',str(OUT/'selftest-detached'),'-MaxSeconds','120','-SelfTestHoldSeconds','90','-StopFile',str(stop),'-Detach'],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=o,stderr=subprocess.STDOUT,timeout=120);o.close()
det=load(OUT/'selftest-detached-detach/detach.json');held=load(OUT/'selftest-detached/held.json');time.sleep(1);stop.write_text('release');deadline=time.time()+20
while time.time()<deadline and not (OUT/'selftest-detached/release.json').exists():time.sleep(0.25)
r=load(OUT/'selftest-detached/release.json');time.sleep(1)
alive=subprocess.run(['tasklist','/FI',f"PID eq {det['wrapper_pid']}",'/NH'],capture_output=True).stdout.decode('mbcs','replace') if det else ''
rec('selftest-detached-stop-file','-Detach returns HELD; hidden wrapper releases on stop file and exits',q.returncode==0 and det and det['observed']=='HELD' and held and r and r['status']=='RELEASED' and r['reason']=='stop_file' and str(det['wrapper_pid']) not in alive,detach=det,release=r)
# dry run through the unchanged launcher with the actual authorized resume parameters
launcher_dir=ROOT/'evidence/launches/main-formal-v1-session3-attempt2';lock=ROOT/'evidence/PILOT_RUNNING.lock'
rc=wrap('dryrun-authorized-resume',['-Mode','dryrun','-MaxSeconds','300','-Freeze','evidence/freezes/main-v1/freeze.json','-ExpectedFreezeSha256','caa7044479a00a77d2c257f46d37047267911fe52ea8e7815a8eae2d7e6317ef','-Authorization','docs/reviews/2026-12-04/main-formal-authorization.json','-ExpectedAuthorizationSha256','6b6fe73ac2e47e29d19e200d07fa3b245cc7aa215b6b10dd20d64f95c39692d6','-Out','results/main-formal-v1','-LauncherLogDir','evidence/launches/main-formal-v1-session3-attempt2','-ResumePermit','docs/reviews/2026-12-05/main-session3-resume-permit.json','-ExpectedResumePermitSha256','9b0368cfdc327e092dcdb3ccd7c9049f571947f83adff1d31a0d65223ccad161'])
h,r=state('dryrun-authorized-resume');plan=load(OUT/'dryrun-authorized-resume/launcher-stdout.txt')
cmd=plan['plan']['exact_command'] if plan else ''
rec('dryrun-authorized-resume','exit 0; HELD; launcher -DryRun DRY_RUN_NOT_LAUNCHED with --resume --resume-permit; nothing created; RELEASED dryrun_complete',rc==0 and h and r['status']=='RELEASED' and r['reason']=='dryrun_complete' and plan and plan['status']=='DRY_RUN_NOT_LAUNCHED' and '--resume --resume-permit docs/reviews/2026-12-05/main-session3-resume-permit.json' in cmd and not launcher_dir.exists() and not lock.exists(),exit_code=rc,exact_command=cmd,plan_freeze_sha256=plan['plan']['freeze_sha256'] if plan else None,plan_authorization_sha256=plan['plan']['authorization_sha256'] if plan else None,release=r)
procs=subprocess.run(['tasklist','/FI','IMAGENAME eq benchmark_server.exe','/NH'],capture_output=True).stdout.decode('mbcs','replace')
after={p:sha(ROOT/p) for p in WATCH}
report=dict(schema='wrapper-verification-v1',status='PASS' if all(x['passed'] for x in results) and before==after and 'benchmark_server.exe' not in procs else 'FAIL',tested_at_utc=now(),wrapper_sha256=after['tools/run_with_keep_awake.ps1'],cases=results,
 watched_files_unchanged=before==after,watched_file_sha256=after,benchmark_server_running_after=('benchmark_server.exe' in procs),no_benchmark=True,
 notes=['Self-tests and the dry run hold ES_CONTINUOUS|ES_SYSTEM_REQUIRED briefly; no ES_DISPLAY_REQUIRED and no power settings changed.','The dry run invoked the unchanged launcher with -DryRun; the wrapper (powershell.exe) was in its ancestor chain.','Limitation: cannot block explicit user or application sleep requests.'])
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(report['status'],sha(OUT/'report.json'))
