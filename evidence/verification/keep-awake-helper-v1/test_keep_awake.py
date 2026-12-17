"""Brief acquire/release/failure tests for tools/keep_awake.py (no inference, no benchmark)."""
import datetime,hashlib,json,pathlib,shutil,subprocess,sys,time
ROOT=pathlib.Path(r'D:\AI-Projects\CPU-Llama-Lab');OUT=ROOT/'evidence/verification/keep-awake-helper-v1';PY=str(ROOT/'.venv/Scripts/python.exe')
sys.path.insert(0,str(ROOT/'tools'));import keep_awake as ka
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def load(p):p=pathlib.Path(p);return json.loads(p.read_text()) if p.exists() else None
OUT.mkdir(parents=True,exist_ok=False);shutil.copy2(__file__,OUT/'test_keep_awake.py');results=[]
def helper(name,extra,timeout=60):
 d=OUT/name;q=subprocess.run([PY,'-X','utf8','tools/keep_awake.py','--log-dir',str(d),*extra],cwd=ROOT,capture_output=True,text=True,timeout=timeout)
 return q.returncode,load(d/'ready.json'),load(d/'release.json'),q.stderr.strip()
def record(name,expected,ok,**detail):results.append(dict(case=name,expected=expected,passed=bool(ok),**detail));print(name,'PASS' if ok else 'FAIL')
frozen={p:sha(ROOT/p) for p in ['tools/launch_frozen_study.ps1','tools/check_launch_survival.ps1','scripts/run_experiments.py','scripts/run_policy.py','scripts/persistent_benchmark.py','scripts/session_validation.py','evidence/freezes/main-v1/freeze.json','build/kernel-v2/Release/benchmark_server.exe','build/kernel-v2/build-manifest.json']}
k=ka.kernel32()
# refusals: nothing acquired
for name,extra in [('refuse-max-seconds-0',['--max-seconds','0','--stop-file',str(OUT/'never-0')]),('refuse-max-seconds-over',['--max-seconds','43201','--stop-file',str(OUT/'never-1')]),('refuse-no-stop-or-watch',['--max-seconds','5']),('refuse-watch-without-creation',['--max-seconds','5','--watch-pid','4'])]:
 rc,ready,rel,err=helper(name,extra);record(name,'exit 2, REFUSED_NOT_ACQUIRED, no ready.json',rc==2 and ready is None and rel and rel['status']=='REFUSED_NOT_ACQUIRED',exit_code=rc,release=rel)
pre=OUT/'existing-stop-file';pre.write_text('x')
rc,ready,rel,err=helper('refuse-stop-file-exists',['--max-seconds','5','--stop-file',str(pre)]);record('refuse-stop-file-exists','exit 2, no acquire',rc==2 and ready is None and rel['status']=='REFUSED_NOT_ACQUIRED',exit_code=rc,release=rel)
rc,ready,rel,err=helper('refuse-watch-missing-pid',['--max-seconds','5','--watch-pid','999999','--watch-creation-utc','2026-12-05T00:00:00Z']);record('refuse-watch-missing-pid','exit 2, no acquire',rc==2 and ready is None and rel['status']=='REFUSED_NOT_ACQUIRED',exit_code=rc,release=rel)
rc,ready,rel,err=helper('acquire-failure-simulated',['--max-seconds','5','--stop-file',str(OUT/'never-2'),'--self-test-acquire-failure']);record('acquire-failure-simulated','exit 3, ACQUIRE_FAILED, no ready.json',rc==3 and ready is None and rel['status']=='ACQUIRE_FAILED',exit_code=rc,release=rel)
rc,ready,rel,err=helper('dir-exists',['--max-seconds','5','--stop-file',str(OUT/'never-3')]) if False else (None,None,None,None)
d=OUT/'refuse-max-seconds-0';q=subprocess.run([PY,'-X','utf8','tools/keep_awake.py','--log-dir',str(d),'--max-seconds','5','--stop-file',str(OUT/'never-4')],cwd=ROOT,capture_output=True,text=True,timeout=30);record('refuse-existing-log-dir','exit 2, nothing written',q.returncode==2,exit_code=q.returncode,stderr=q.stderr.strip())
# expiry
rc,ready,rel,err=helper('expiry',['--max-seconds','3','--stop-file',str(OUT/'never-5'),'--poll-seconds','0.5']);record('expiry','exit 0, HELD then RELEASED by safety_expiry',rc==0 and ready and ready['status']=='HELD' and rel['reason']=='safety_expiry',exit_code=rc,ready=ready,release=rel)
# tracked process completion
child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(4)']);created,alive=ka.process_info(k,child.pid)
rc,ready,rel,err=helper('tracked-exit',['--max-seconds','60','--watch-pid',str(child.pid),'--watch-creation-utc',created.isoformat(),'--poll-seconds','0.5']);child.wait()
record('tracked-exit','exit 0, released by tracked_process_exited',rc==0 and ready and rel['reason']=='tracked_process_exited',exit_code=rc,ready=ready,release=rel,tracked_pid=child.pid)
# hidden start + stop file
stop=OUT/'hidden-stop.flag'
q=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tools/start_keep_awake.ps1'),'-LogDir',str(OUT/'hidden-stopfile'),'-MaxSeconds','120','-StopFile',str(stop)],cwd=ROOT,capture_output=True,text=True,timeout=60)
launch=load(OUT/'hidden-stopfile-launcher/launch.json');held_state=ka.system_execution_state();time.sleep(1)
stop.write_text('release');deadline=time.time()+15
while time.time()<deadline and not (OUT/'hidden-stopfile/release.json').exists():time.sleep(0.25)
rel=load(OUT/'hidden-stopfile/release.json');helper_pid=launch['helper_pid'] if launch else None;time.sleep(1)
gone=ka.process_info(k,helper_pid)[1] is False if helper_pid else None
record('hidden-start-stop-file','start_keep_awake HELD; release by stop_file; helper exits',q.returncode==0 and launch and launch['status']=='HELD' and rel and rel['reason']=='stop_file' and gone,launcher_exit=q.returncode,launch=launch,system_state_while_held_from_other_process=held_state,release=rel,helper_exited=gone)
# hard kill: OS drops the request with the thread; no release.json expected
q=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tools/start_keep_awake.ps1'),'-LogDir',str(OUT/'hidden-hardkill'),'-MaxSeconds','120','-StopFile',str(OUT/'never-6')],cwd=ROOT,capture_output=True,text=True,timeout=60)
launch2=load(OUT/'hidden-hardkill-launcher/launch.json');pid2=launch2['helper_pid'] if launch2 else None;before_kill=ka.system_execution_state()
if pid2:
 c2,alive2=ka.process_info(k,pid2)
 ident=load(OUT/'hidden-hardkill/identity.json')
 if alive2 and ident and abs((c2-datetime.datetime.fromisoformat(ident['process_creation_utc'])).total_seconds())<1:subprocess.run(['taskkill','/PID',str(pid2),'/F'],capture_output=True,text=True)
time.sleep(1);after_kill=ka.system_execution_state()
record('hard-kill','helper killed (verified pid+creation); no release.json; Windows drops the request with the thread (aggregate state recorded, not attributable to one process)',launch2 and launch2['status']=='HELD' and not (OUT/'hidden-hardkill/release.json').exists() and ka.process_info(k,pid2)[1] is False,helper_pid=pid2,system_state_before_kill=before_kill,system_state_after_kill=after_kill)
after={p:sha(ROOT/p) for p in frozen}
report=dict(schema='helper-verification-v1',status='PASS' if all(r['passed'] for r in results) and after==frozen else 'FAIL',tested_at_utc=now(),helper_sha256=sha(ROOT/'tools/keep_awake.py'),starter_sha256=sha(ROOT/'tools/start_keep_awake.ps1'),
 cases=results,frozen_files_unchanged=after==frozen,frozen_file_sha256=after,
 limitation='SetThreadExecutionState(ES_CONTINUOUS|ES_SYSTEM_REQUIRED) suppresses idle sleep only; it cannot block explicit user/application sleep (the observed reason was Application API). ES_DISPLAY_REQUIRED not used; no power settings changed. The aggregate system state is system-wide and may include other processes.',
 no_inference=True)
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(report['status'],sha(OUT/'report.json'))
