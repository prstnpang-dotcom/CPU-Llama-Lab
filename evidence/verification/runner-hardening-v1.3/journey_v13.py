"""Documented verify-cpu-llama runner journey (doctor -> drive -> evidence -> cleanup -> doctor). No benchmark."""
import datetime,hashlib,json,pathlib,re,shutil,subprocess,sys
ROOT=pathlib.Path(r'D:\AI-Projects\CPU-Llama-Lab');OUT=ROOT/'evidence/verification/runner-hardening-v1.3';PY=str(ROOT/'.venv/Scripts/python.exe')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def run(cmd,**kw):
 started=now();q=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace',**kw);return dict(command=cmd,started_utc=started,ended_utc=now(),exit_code=q.returncode,stdout=q.stdout,stderr=q.stderr)
OUT.mkdir(parents=True,exist_ok=False);shutil.copy2(__file__,OUT/'journey_v13.py');log=[]
doctor=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'.agents/skills/verify-cpu-llama/scripts/runner-doctor.ps1')]
before=run(doctor);log.append(before);(OUT/'doctor-before.json').write_text(before['stdout'],encoding='utf8');d0=json.loads(before['stdout'])
if not d0['execution_slot_idle'] or d0['authorization']!='NOT_CHECKED':
 (OUT/'report.json').write_text(json.dumps(dict(status='STOPPED_SLOT_NOT_IDLE',doctor=d0),indent=2));sys.exit(3)
head=run(['git','rev-parse','HEAD']);status=run(['git','status','--porcelain']);log+=[head,status]
files=['scripts/run_policy.py','scripts/run_experiments.py','scripts/session_validation.py','scripts/formal_gate.py','scripts/freeze_study.py','scripts/analyze_formal.py','scripts/measure_memory.py','scripts/persistent_benchmark.py','tests/test_runner_policy.py','tests/test_measurement_path_invariance.py','tests/test_formal_gate.py','tests/test_formal_analysis.py','tests/test_session_validation.py','docs/operational-amendment-v1.3.md','docs/report-en.md','docs/claims.csv','docs/pilot-runner.md','docs/formal-runbook.md','.agents/skills/verify-cpu-llama/SKILL.md','.agents/skills/verify-cpu-llama/features/README.md','.agents/skills/verify-cpu-llama/scripts/runner-doctor.ps1','build/kernel-v2/Release/benchmark_server.exe','build/kernel-v2/build-manifest.json','evidence/verification/operational-v1.3-codex-partial-review/adversarial-cooldown.json']
hashes={f:sha(ROOT/f) for f in files}
tests=[]
for t in sorted((ROOT/'tests').glob('test_*.py')):
 r=run([PY,'-X','utf8',str(t.relative_to(ROOT))],timeout=900);log.append(r);m=re.search(r'Ran (\d+) tests?',r['stderr']);tail=r['stderr'].strip().splitlines()[-1] if r['stderr'].strip() else ''
 tests.append(dict(file=t.relative_to(ROOT).as_posix(),exit_code=r['exit_code'],ran=int(m.group(1)) if m else None,result=tail))
cli=run([PY,'-X','utf8','scripts/run_experiments.py','--out','journey-cli-probe','--acceptance','journey-cli-probe.json','--timeout','5']);log.append(cli)
cli_ok=cli['exit_code']==2 and 'unrecognized arguments: --timeout 5' in cli['stderr'] and not (ROOT/'journey-cli-probe').exists()
# Re-validate the real accepted pre-v1.3 session reports with the patched validator (read-only).
sys.path.insert(0,str(ROOT/'scripts'));import os;os.chdir(ROOT)
from session_validation import validate_session
manifest=json.loads((ROOT/'data/manifests/wikitext-v1/manifest.json').read_text())
legacy=[]
for stage,report,schedule in [('long-pilot','results/long-pilot-v1/long-pilot-session-attempt-2/report.json','evidence/schedules/long-pilot-v1/schedule.jsonl'),('tile-selection','results/tile-selection-v1/tile-selection-session-attempt-1/report.json','evidence/schedules/tile-selection-v1/schedule.jsonl')]:
 rep=json.loads((ROOT/report).read_text());rows=[json.loads(x) for x in (ROOT/schedule).read_text().splitlines() if x.strip()]
 try:validate_session(ROOT/report,[r for r in rows if r['session_id']==rep['session_id']],rep['identity'],rep.get('freeze_sha256'),stage,manifest,0);legacy.append(dict(report=report,report_sha256=sha(ROOT/report),result='PASS'))
 except Exception as e:legacy.append(dict(report=report,result='FAIL',error=f'{type(e).__name__}: {e}'))
# Codex counterexamples, replayed verbatim against the patched validator.
sys.path.insert(0,str(ROOT/'tests'));import tempfile
from test_runner_policy import session_fixture
cases=json.loads((ROOT/'evidence/verification/operational-v1.3-codex-partial-review/adversarial-cooldown.json').read_text())['cases'];replay=[]
with tempfile.TemporaryDirectory() as d:
 for i,c in enumerate(cases):
  root=pathlib.Path(d)/str(i);root.mkdir();rp,sched,ident,man=session_fixture(root,c['extra'])
  try:validate_session(rp,sched,ident,'freeze','formal',man,600);replay.append(dict(name=c['name'],observed_before=c['observed'],observed_after='ACCEPTED'))
  except ValueError as e:replay.append(dict(name=c['name'],observed_before=c['observed'],observed_after='REJECTED',message=str(e)))
after=run(doctor);log.append(after);(OUT/'doctor-after.json').write_text(after['stdout'],encoding='utf8');d1=json.loads(after['stdout'])
leftovers=[p for p in ['journey-cli-probe','journey-cli-probe.json','evidence/PILOT_RUNNING.lock'] if (ROOT/p).exists()]
(OUT/'commands.json').write_text(json.dumps(log,indent=2),encoding='utf8')
ok=all(t['exit_code']==0 and t['result']=='OK' for t in tests) and cli_ok and all(x['result']=='PASS' for x in legacy) and all(x['observed_after']=='REJECTED' for x in replay) and d1['execution_slot_idle'] and not leftovers
report=dict(schema='verification-journey-v1',status='PASS' if ok else 'FAIL',scope='harness v1.3 candidate: synthetic/fake-process journeys, CLI refusal, legacy accepted-report revalidation, Codex counterexample replay. Not a review PASS; not an execution permit.',
 started_utc=before['started_utc'],ended_utc=after['ended_utc'],git_head=head['stdout'].strip(),dirty_files=[l for l in status['stdout'].splitlines() if l.strip()],
 doctor_before=dict(execution_slot_idle=d0['execution_slot_idle'],authorization=d0['authorization'],lock=d0['lock']),doctor_after=dict(execution_slot_idle=d1['execution_slot_idle'],authorization=d1['authorization'],lock=d1['lock']),
 tests=tests,total_tests=sum(t['ran'] or 0 for t in tests),cli_timeout_override=dict(exit_code=cli['exit_code'],refused=cli_ok),legacy_accepted_reports=legacy,codex_counterexamples=replay,
 not_run=['real resident-benchmark orchestrator recovery integration (v1.3): PENDING until Codex authorizes exact hashes','mechanism pilot v2 and any formal run: not authorized'],
 cleanup=dict(leftovers=leftovers,note='tests remove only their own temporary directories; evidence retained here'),file_sha256=hashes)
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print(report['status'],report['total_tests'],[(t['file'].split('/')[-1],t['ran'],t['result']) for t in tests]);print('cli',cli_ok,'legacy',[x['result'] for x in legacy],'replay',[x['observed_after'] for x in replay],'leftovers',leftovers)
