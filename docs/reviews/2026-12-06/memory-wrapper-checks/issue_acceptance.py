import datetime, hashlib, json, pathlib, subprocess, sys
ROOT = pathlib.Path('D:/AI-Projects/CPU-Llama-Lab')
sys.path.insert(0, str(ROOT/'scripts'))
from formal_gate import load_freeze
def sha(p): return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def read(p): return json.loads((ROOT/p).read_text(encoding='utf-8-sig'))
def save(p, x):
    target=ROOT/p
    if target.exists(): raise RuntimeError('refusing overwrite '+p)
    target.write_text(json.dumps(x,indent=2),encoding='utf-8')
base='docs/reviews/2026-12-06/'
report=base+'memory-wrapper-checks/report.json'
r=read(report)
assert r['status']=='PASS' and len(r['cases'])==8 and r['immutable_files_unchanged']
assert all(c['passed'] for c in r['cases'])
assert sha('tools/run_with_keep_awake.ps1')==r['wrapper_sha256']=='bb750e766b601f6dcb96812883b68a87c512d8915ba4d687c0d097f3ee02eab4'
fz='evidence/freezes/mechanism-v1/freeze.json';auth='docs/reviews/2026-12-04/mechanism-formal-authorization.json'
freeze,fh=load_freeze(str(ROOT/fz),str(ROOT/auth))
assert freeze['study_kind']=='mechanism' and freeze['timeout_seconds']==1200
assert read(base+'mechanism-formal-result-acceptance.json')['status']=='PASS'
doctor=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File','.agents/skills/verify-cpu-llama/scripts/runner-doctor.ps1'],cwd=ROOT,capture_output=True,text=True,check=True)
d=json.loads(doctor.stdout);assert d['execution_slot_idle'] and d['lock'] is None
save(base+'memory-wrapper-checks/doctor.json',d)
paths=['results/mechanism-memory-v1','evidence/launches/mechanism-memory-v1','evidence/launches/mechanism-memory-v1-keepawake','evidence/launches/mechanism-memory-v1-keepawake-detach','evidence/launches/mechanism-memory-v1-keepawake.stop','evidence/launches/mechanism-memory-v1-keepawake-invoke.txt','evidence/PILOT_RUNNING.lock']
assert all(not (ROOT/p).exists() for p in paths)
now=datetime.datetime.now(datetime.timezone.utc)
state='results/mechanism-formal-v1/state.json'
anchor=datetime.datetime.fromisoformat(read(state)['last_process_end_utc'])
assert (now-anchor).total_seconds()>=600
bound={p:sha(p) for p in ['tools/run_with_keep_awake.ps1','tools/launch_frozen_study.ps1','tools/check_launch_survival.ps1','scripts/measure_memory.py',fz,auth,state]}
review=dict(status='PASS',reviewed_at_utc=now.isoformat(),scope='Only non-frozen wrapper LauncherMode extension; no experiment executed',test_report=report,test_report_sha256=sha(report),checks=['Snapshot diff contains only enum/default, memory resume refusal, mode pass-through and comment','Independent eight focused tests pass including detached memory dryrun and default formal regression','Frozen files and accepted results unchanged across focused rerun','Complete mechanism freeze gate passes'],hashes=bound,limitations=['Unknown orphan options remain rejected at PowerShell parameter binding','Existing launcher plan.expected_rows=72 describes timing freeze; memory probe scope is four rows','ExecutionState does not prevent explicit user/application sleep'])
save(base+'memory-wrapper-acceptance.json',review)
command=f'powershell -NoProfile -ExecutionPolicy Bypass -File tools/run_with_keep_awake.ps1 -Mode run -Detach -LauncherMode memory -LogDir evidence/launches/mechanism-memory-v1-keepawake -MaxSeconds 7200 -StopFile evidence/launches/mechanism-memory-v1-keepawake.stop -Freeze {fz} -ExpectedFreezeSha256 {fh} -Authorization {auth} -ExpectedAuthorizationSha256 {sha(auth)} -Out results/mechanism-memory-v1 -LauncherLogDir evidence/launches/mechanism-memory-v1 -CooldownAfterState {state} -CooldownSeconds 600 > evidence/launches/mechanism-memory-v1-keepawake-invoke.txt 2>&1'
accept=dict(status='PASS',launch_allowed=True,memory_allowed=True,reviewed_at_utc=now.isoformat(),scope='ONE fresh four-row memory observation only; no resume or automatic retry; not timing performance evidence',expected_rows=4,doc_id=freeze['articles'][0]['id'],lengths=[32,128],variants=['A','B00'],O=32,timeout_seconds=1200,wrapper_max_seconds=7200,freeze_sha256=fh,hashes=bound,wrapper_review_sha256=sha(base+'memory-wrapper-acceptance.json'),mechanism_result_acceptance_sha256=sha(base+'mechanism-formal-result-acceptance.json'),prechecks=dict(execution_slot_idle=True,absent_paths=paths,cooldown_anchor_utc=anchor.isoformat(),cooldown_elapsed_seconds=(now-anchor).total_seconds()),exact_command=command,conditions=['Executor must recheck bound hashes, absent paths, idle execution slot and >=600s cooling immediately before launch','Parent coordinates one launch; no parallel tests, inference, analysis or build','Separate survival check must identify actual lock-matched memory runner','Completion requires four fresh server processes, exact conditions/KV formula, A/B token equality and unchanged hashes','Require wrapper runner_exited release and power-event review for full run window','Preserve any failure and stop for independent review; never silently rerun'])
save(base+'memory-launch-acceptance.json',accept)
print(json.dumps({'status':'PASS','review_sha256':sha(base+'memory-wrapper-acceptance.json'),'launch_sha256':sha(base+'memory-launch-acceptance.json')}))
