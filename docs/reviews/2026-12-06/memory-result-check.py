import datetime,hashlib,json,pathlib,subprocess,sys
R=pathlib.Path('D:/AI-Projects/CPU-Llama-Lab');sys.path.insert(0,str(R/'scripts'))
from formal_gate import load_freeze
def read(p):return json.loads((R/p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256((R/p).read_bytes()).hexdigest()
def rows(p):return [json.loads(x) for x in (R/p).read_text().splitlines() if x.strip()]
b='docs/reviews/2026-12-06/';out='results/mechanism-memory-v1/';launch='evidence/launches/mechanism-memory-v1/';wrapper='evidence/launches/mechanism-memory-v1-keepawake/'
fz,fh=load_freeze(str(R/'evidence/freezes/mechanism-v1/freeze.json'),str(R/'docs/reviews/2026-12-04/mechanism-formal-authorization.json'))
accept=read(b+'memory-launch-acceptance.json')
assert all(sha(p)==h for p,h in accept['hashes'].items())
report=read(out+'report.json');data=rows(out+'raw.jsonl')
assert report['status']=='PASS' and report['rows']==len(data)==4 and report['raw_sha256']==sha(out+'raw.jsonl') and report['freeze_sha256']==fh and report['timing_claim'] is False
assert [(r['L'],r['variant']) for r in data]==[(32,'A'),(32,'B00'),(128,'A'),(128,'B00')]
assert len({r['process_id'] for r in data})==4
for r in data:
    assert r['status']=='ok' and r['phase']=='memory' and r['freeze_sha256']==fh and r['exe_hash']==fz['identity']['exe_hash']
    assert r['doc_id']==fz['articles'][0]['id'] and r['doc_hash']==fz['articles'][0]['doc_hash'] and r['O']==32
    assert r['kv_capacity_bytes']==2*30*1024*192*4
    assert r['kv_active_bytes']==r['expected_active_kv_bytes']==(0 if r['variant']=='A' else 2*30*(r['L']+31)*192*4)
    assert r['peak_working_set_bytes']>=r['working_set_bytes']>0 and r['peak_working_set_bytes']>=r['load_peak_working_set_bytes']>0 and r['peak_pagefile_bytes']>0
for L in [32,128]:assert len({r['token_output_hash'] for r in data if r['L']==L})==1
formal=rows('results/mechanism-formal-v1/raw.jsonl')
for r in data:
    matches=[x for x in formal if (x['doc_id'],x['L'],x['variant'])==(r['doc_id'],r['L'],r['variant'])]
    assert len(matches)==3 and all(x['token_output_hash']==r['token_output_hash'] for x in matches)
release=read(wrapper+'release.json');survival=read(launch+'survival-check.json');power=read(b+'memory-power-events.json')
assert release['status']=='RELEASED' and release['reason']=='runner_exited' and release['acquire_thread_id']==release['release_thread_id']
assert survival['status']=='RUNNING_SURVIVED_LAUNCHING_CALL' and survival['lock_matches_interpreter'] and survival['lock']['stage']=='memory'
assert survival['child_processes'][0]['pid']==data[0]['process_id']
w,control=power['windows'];assert w['absence_of_power_boot_events_established'] and w['time_change_event_count']==0 and control['power_boot_event_count']>0
assert w['start_utc']==release['acquired_utc'] and w['end_utc']==release['released_utc']
assert not (R/'evidence/PILOT_RUNNING.lock').exists()
assert not (R/launch/'stderr.txt').read_text().strip()
doctor=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File','.agents/skills/verify-cpu-llama/scripts/runner-doctor.ps1'],cwd=R,capture_output=True,text=True,check=True)
idle=json.loads(doctor.stdout);assert idle['execution_slot_idle']
result=dict(status='PASS',reviewed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Four fresh-process descriptive memory observations only; no latency or causal memory-saving claim',rows=4,raw_sha256=sha(out+'raw.jsonl'),report_sha256=sha(out+'report.json'),freeze_sha256=fh,launch_acceptance_sha256=sha(b+'memory-launch-acceptance.json'),power_evidence_sha256=sha(b+'memory-power-events.json'),release_sha256=sha(wrapper+'release.json'),checks=['Full frozen gate and all launch-bound hashes unchanged','Exact four conditions, distinct server PIDs, active/capacity KV formulas','Paired tokens equal and agree with all three accepted formal sessions','Successful lock-matched survival and same-thread runner_exited release','Entire acquire-to-release event query covered with zero power/boot/time changes; known sleep positive control detected','No live execution or lock after completion'],limitations=['One article and one observation per condition; descriptive only','All paths reserve 45 MiB KV capacity, including A with zero active KV','Process peak includes model loading/runtime/OS allocation effects; no isolated causal KV memory estimate'],observations=data,doctor=idle)
target=R/b/'memory-result-acceptance.json';assert not target.exists();target.write_text(json.dumps(result,indent=2));print(json.dumps({'status':'PASS','acceptance_sha256':sha(b+'memory-result-acceptance.json')}))
