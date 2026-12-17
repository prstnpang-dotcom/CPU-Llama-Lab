"""Read-only explanatory arithmetic from accepted rows; no inference or new CI."""
import hashlib,json,math,statistics
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'evidence/report-v2'
def load(p): return json.loads((ROOT/p).read_text(encoding='utf8'))
def sha(p): return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
old=load('evidence/final/manifest.json')
assert all(sha(p)==v for p,v in old['files'].items()),'previous signed delivery changed'
inputs={'evidence/final/manifest.json':sha('evidence/final/manifest.json')}
accepted=load('results/main-formal-v1/accepted_sessions.json')
rows=[]
for p in accepted['accepted_sessions'].values():
    inputs[p['raw']]=sha(p['raw']);inputs[p['report']]=sha(p['report'])
    report=load(p['report']);assert report['status']=='PASS' and report['raw_sha256']==sha(p['raw'])
    rows += [json.loads(x) for x in (ROOT/p['raw']).read_text().splitlines() if x.strip()]
assert len(rows)==2160 and all(r['status']=='ok' and not r['warmup'] for r in rows)
groups={(r['doc_id'],r['session_id'],r['L'],r['O'],r['variant']):r for r in rows}
docs=sorted({r['doc_id'] for r in rows});sessions=sorted({r['session_id'] for r in rows})
main=load('results/derived/main-formal/report.json')
decomposition=[]
for L,O in sorted({(r['L'],r['O']) for r in rows}):
    entry={'L':L,'O':O}
    for metric in ['request_ms','prefill_ms','decode_ms']:
        article_logs=[statistics.mean(math.log(groups[d,s,L,O,'B00'][metric]/groups[d,s,L,O,'B11'][metric]) for s in sessions) for d in docs]
        entry[metric+'_ratio']=math.exp(statistics.mean(article_logs))
    original=next(r for r in main['results'] if (r['L'],r['O'])==(L,O))['comparisons']['B11/B00']['paired_geometric_speedup']
    assert math.isclose(entry['request_ms_ratio'],original,rel_tol=1e-12)
    decomposition.append(entry)
primary=next(r for r in main['results'] if r['primary_endpoint'])
S=primary['comparisons']['B11/B00']['paired_geometric_speedup'];lo,hi=primary['comparisons']['B11/B00']['ci95']
actual=[]
for s in sessions:
    a,b=groups[docs[0],s,128,128,'B00'],groups[docs[0],s,128,128,'B11']
    actual.append({'doc_id':docs[0],'session':s,'baseline_ms':a['request_ms'],'variant_ms':b['request_ms'],'ratio':a['request_ms']/b['request_ms'],'log_ratio':math.log(a['request_ms']/b['request_ms']),'run_ids':[a['run_id'],b['run_id']]})
all_article_logs=[statistics.mean(math.log(groups[d,s,128,128,'B00']['request_ms']/groups[d,s,128,128,'B11']['request_ms']) for s in sessions) for d in docs]
bootstrap_first_indices=np.random.default_rng(20261203).integers(0,len(docs),size=(1,len(docs)))[0]
margin=load('evidence/numerical-margin-kernel-v2/report.json')
position=margin['records'][0]['positions'][0]
supplement=load('evidence/verification/formal-analysis-recompute/comparison.json')
result=dict(status='PASS',scope='Post-hoc descriptive decomposition and mathematical illustration only; no experiments, new confidence intervals, new primary endpoints or resampling choices.',
    inputs=inputs,script_sha256=sha('tools/report-v2/compute_examples.py'),numpy_version=np.__version__,
    original_manifest_verified_files=len(old['files']),decomposition=decomposition,
    primary_speed_ratio=S,primary_latency_increase_percent=100*(1/S-1),primary_latency_increase_CI_percent=[100*(1/hi-1),100*(1/lo-1)],
    actual_first_article=actual,first_article_mean_log=statistics.mean(r['log_ratio'] for r in actual),
    first_article_geometric_ratio=math.exp(statistics.mean(r['log_ratio'] for r in actual)),
    primary_article_logs=dict(zip(docs,all_article_logs)),
    first_bootstrap_draw_indices_zero_based=bootstrap_first_indices.tolist(),
    first_bootstrap_draw_ratio=float(np.exp(np.mean(np.array(all_article_logs)[bootstrap_first_indices]))),
    illustrative_amdahl=dict(assumed_fraction=.01,maximum_speedup=1/.99,not_measured=True),
    kv_bytes_per_token=2*30*3*64*4,kv_examples={str(L):2*30*3*64*(L+31)*4 for L in [32,128]},reserved_bytes=2*30*3*64*1024*4,
    geometric_counterexample=dict(ratios=[2,.5],arithmetic_mean=1.25,geometric_mean=1.),
    hypothetical_interaction=dict(times_ms=[100,110,110,115],interaction=math.log(115*100/(110*110)),speedup=100/115),
    observed_margin=dict(fixture=margin['records'][0]['fixture'],variant=margin['records'][0]['variant'],**position),
    secondary_interaction=next(r for r in supplement['studies']['main']['secondary_seed_sensitivity'] if (r['L'],r['O'])==(128,32)))
with (OUT/'examples.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
print(json.dumps({k:result[k] for k in ['status','decomposition','primary_latency_increase_percent','primary_latency_increase_CI_percent','actual_first_article','observed_margin']},indent=2))
