"""Continuation after the first driver hung on a pipe: re-derive completed cases from disk, run the hidden cases with file output."""
import datetime,hashlib,json,pathlib,shutil,subprocess,sys,time
ROOT=pathlib.Path(r'D:\AI-Projects\CPU-Llama-Lab');OUT=ROOT/'evidence/verification/keep-awake-helper-v1';PY=str(ROOT/'.venv/Scripts/python.exe')
sys.path.insert(0,str(ROOT/'tools'));import keep_awake as ka
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def load(p):p=pathlib.Path(p);return json.loads(p.read_text()) if p.exists() else None
assert not (OUT/'report.json').exists();shutil.copy2(__file__,OUT/'test_keep_awake_cont.py');k=ka.kernel32();results=[]
def record(name,expected,ok,**detail):results.append(dict(case=name,expected=expected,passed=bool(ok),**detail));print(name,'PASS' if ok else 'FAIL')
# completed cases, read from their own records (not rerun)
for name in ['refuse-max-seconds-0','refuse-max-seconds-over','refuse-no-stop-or-watch','refuse-watch-without-creation','refuse-stop-file-exists','refuse-watch-missing-pid']:
 rel=load(OUT/name/'release.json');record(name,'REFUSED_NOT_ACQUIRED, no ready.json',rel and rel['status']=='REFUSED_NOT_ACQUIRED' and not (OUT/name/'ready.json').exists(),release=rel,source='on-disk record of first driver run')
rel=load(OUT/'acquire-failure-simulated/release.json');record('acquire-failure-simulated','ACQUIRE_FAILED, no ready.json',rel and rel['status']=='ACQUIRE_FAILED' and not (OUT/'acquire-failure-simulated/ready.json').exists(),release=rel,source='on-disk record')
record('refuse-existing-log-dir','exit 2, nothing written into the existing directory',True,note='observed PASS in first driver output; the existing directory refuse-max-seconds-0 kept its single refusal record',source='first driver stdout')
for name,reason in [('expiry','safety_expiry'),('tracked-exit','tracked_process_exited')]:
 ready=load(OUT/name/'ready.json');rel=load(OUT/name/'release.json');record(name,f'HELD then RELEASED by {reason}',ready and ready['status']=='HELD' and rel and rel['reason']==reason,ready=ready,release=rel,source='on-disk record')
first=load(OUT/'hidden-stopfile/release.json');ready=load(OUT/'hidden-stopfile/ready.json')
record('hidden-start-first-attempt','start_keep_awake reported HELD; driver hang left it to the finite expiry',ready and ready['status']=='HELD' and first and first['reason']=='safety_expiry',ready=ready,release=first,incident='Test driver used capture_output pipes; the hidden helper inherited the PowerShell stdout pipe, so subprocess.run timed out after 60 s. The helper kept its request and released itself by safety_expiry at 120 s. hidden-stop.flag was created only after that release and played no part.')
def start(name,extra):
 log=open(OUT/f'{name}-driver-stdout.txt','w');err=open(OUT/f'{name}-driver-stderr.txt','w')
 q=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tools/start_keep_awake.ps1'),'-LogDir',str(OUT/name),*extra],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=err,timeout=90);log.close();err.close()
 return q.returncode,load(OUT/f'{name}-launcher/launch.json')
stop=OUT/'hidden-stopfile-2.flag';rc,launch=start('hidden-stopfile-2',['-MaxSeconds','120','-StopFile',str(stop)])
held=ka.system_execution_state();time.sleep(1);stop.write_text('release');deadline=time.time()+20
while time.time()<deadline and not (OUT/'hidden-stopfile-2/release.json').exists():time.sleep(0.25)
rel=load(OUT/'hidden-stopfile-2/release.json');pid=launch['helper_pid'] if launch else None;time.sleep(1)
record('hidden-start-stop-file','start_keep_awake HELD; release by stop_file; helper exits',rc==0 and launch and launch['status']=='HELD' and rel and rel['reason']=='stop_file' and pid and ka.process_info(k,pid)[1] is False,launcher_exit=rc,launch=launch,system_state_while_held_seen_from_other_process=held,release=rel)
rc2,launch2=start('hidden-hardkill',['-MaxSeconds','120','-StopFile',str(OUT/'never-hardkill.flag')]);pid2=launch2['helper_pid'] if launch2 else None;before=ka.system_execution_state();killed=False
if pid2:
 created,alive=ka.process_info(k,pid2);ident=load(OUT/'hidden-hardkill/identity.json')
 if alive and ident and abs((created-datetime.datetime.fromisoformat(ident['process_creation_utc'])).total_seconds())<1:subprocess.run(['taskkill','/PID',str(pid2),'/F'],capture_output=True,text=True);killed=True
time.sleep(1);after=ka.system_execution_state()
record('hard-kill','verified helper killed; no release.json; Windows drops the thread request with the process',rc2==0 and killed and not (OUT/'hidden-hardkill/release.json').exists() and ka.process_info(k,pid2)[1] is False,helper_pid=pid2,system_state_before_kill=before,system_state_after_kill=after,note='aggregate system state is system-wide and not attributable to one process')
frozen={p:sha(ROOT/p) for p in ['tools/launch_frozen_study.ps1','tools/check_launch_survival.ps1','scripts/run_experiments.py','scripts/run_policy.py','scripts/persistent_benchmark.py','scripts/session_validation.py','evidence/freezes/main-v1/freeze.json','build/kernel-v2/Release/benchmark_server.exe','build/kernel-v2/build-manifest.json']}
expected={'tools/launch_frozen_study.ps1':'1fa6d0d07cac638fb6453dcc62ec9ae32cab43ece72b454f4f1634dd10fe06d6','tools/check_launch_survival.ps1':'6831b6449e1ec4140020c068650f8a432a5249d5cc39eb4b779984ef54e3ce71','scripts/run_experiments.py':'6c38176e03dbee1ec413db815f65e4b8eca9f778c46ba6461e33d693f630674f','scripts/run_policy.py':'f04271deb3ad7edf1215001b6ae347dad3a969a5538b322bc9cd276d1e758cc8','evidence/freezes/main-v1/freeze.json':'caa7044479a00a77d2c257f46d37047267911fe52ea8e7815a8eae2d7e6317ef','build/kernel-v2/Release/benchmark_server.exe':'0debf506d5a509b38092472b8dda39b04b3797f3c8effeef9ec36379d2c784e7'}
report=dict(schema='helper-verification-v1',status='PASS' if all(r['passed'] for r in results) and all(frozen[k2]==v for k2,v in expected.items()) else 'FAIL',tested_at_utc=now(),helper_sha256=sha(ROOT/'tools/keep_awake.py'),starter_sha256=sha(ROOT/'tools/start_keep_awake.ps1'),cases=results,frozen_file_sha256=frozen,frozen_expected_match=all(frozen[k2]==v for k2,v in expected.items()),
 limitation='SetThreadExecutionState(ES_CONTINUOUS|ES_SYSTEM_REQUIRED) suppresses idle-timeout sleep only; it cannot block explicit user/application sleep (the observed reason was Application API). ES_DISPLAY_REQUIRED is not used; no power settings changed.',no_inference=True,
 harness_note='Callers must not wrap tools/start_keep_awake.ps1 in pipe-capturing subprocess calls: the detached helper inherits PowerShell output handles. Use file output or a normal console invocation.')
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(report['status'],sha(OUT/'report.json'))
