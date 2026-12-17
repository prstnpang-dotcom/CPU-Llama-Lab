import datetime,hashlib,json,pathlib,subprocess,sys
R=pathlib.Path('D:/AI-Projects/CPU-Llama-Lab');sys.path.insert(0,str(R/'scripts'))
from formal_gate import load_freeze
def read(p):return json.loads((R/p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256((R/p).read_bytes()).hexdigest()
manifest='evidence/final/manifest.json';m=read(manifest)
assert sha(manifest)=='b189c47aaefdfb3535a6e964f37df775b1dbee54e0b8fedeefb23a60b4ab88d5'
assert m['status']=='PASS' and all(m['checks'].values()) and len(m['files'])==100
assert all(sha(p)==h for p,h in m['files'].items())
content='docs/reviews/2026-12-06/final-content-acceptance.json';c=read(content)
assert c['status']=='PASS' and all(sha(p)==h for p,h in c['bound_sha256'].items())
acceptances=['docs/reviews/2026-12-06/'+name+'.json' for name in ['main-formal-result-acceptance','mechanism-formal-result-acceptance','memory-result-acceptance','statistical-recomputation-acceptance','artifact-number-review','final-content-acceptance']]
assert all(read(p)['status']=='PASS' for p in acceptances)
for study in ['main','mechanism']:
    load_freeze(str(R/f'evidence/freezes/{study}-v1/freeze.json'),str(R/f'docs/reviews/2026-12-04/{study}-formal-authorization.json'))
    assert read(f'results/derived/{study}-formal/report.json')==read(f'evidence/verification/final-reproduction/{study}/report.json')
visual=read('evidence/final/visual-review.json');assert visual['status']=='PASS' and all(sha(p)==h for p,h in visual['pdf_sha256'].items())
doctor=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File','.agents/skills/verify-cpu-llama/scripts/runner-doctor.ps1'],cwd=R,capture_output=True,text=True,check=True)
d=json.loads(doctor.stdout);assert d['execution_slot_idle'] and d['lock'] is None
result=dict(status='PASS',scope='Completed computational engineering/research deliverables and evidence-backed report package; not personal mastery or external scientific peer review',reviewed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),manifest=manifest,manifest_sha256=sha(manifest),verified_manifest_files=100,acceptance_sha256={p:sha(p) for p in acceptances},checks=['All100 manifest files byte hashes independently verified','All final-content bindings unchanged','Both complete frozen gates still pass','Memory and independent statistics acceptance intact','Fresh deterministic analyses exactly reproduce main/E2 reports','Six PDF pages and eight figures visually inspected by root; reviewer independently sampled key report/summary pages and final memory figure','No execution-type process or run lock remains'],observed_results={'main_rows':2160,'main_warmups':144,'mechanism_rows':72,'mechanism_warmups':24,'memory_rows':4,'primary_B11_over_B00':0.9942916653447905,'primary_CI95':[0.987587543560621,1.0008510794576406],'interpretation':'No demonstrated primary speed gain; secondary workload results remain exploratory'},pending_separate=['User learning, personal module ownership and oral-defense assessment','Clean-machine build/reproduction and Linux leak checks','Unimplemented optional top-p/repetition-penalty CLI and future SIMD/CUDA/quantization work','Publication/GitHub not authorized'],limitations=['One device/model/thread setting; fixed English article selection','No calibrated thermal/frequency control or independent environment sampling','E2 compares end-to-end recomputation and cached strategies, not isolated causal KV acceleration','Memory observations are descriptive; both strategies reserve KV capacity','AI-assisted implementation/execution/writing and agent review disclosed'],excluded_volatile_logs='Checkpoint/worklog/handoff may append signed-status references; not part of frozen experiment or final100-file manifest',doctor=d)
target=R/'docs/reviews/2026-12-06/final-delivery-acceptance.json';assert not target.exists();target.write_text(json.dumps(result,indent=2));print(json.dumps({'status':'PASS','sha256':sha('docs/reviews/2026-12-06/final-delivery-acceptance.json')}))
