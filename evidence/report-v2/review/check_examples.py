"""Independent document arithmetic only; no inference, timing, test suite or new CI."""
import hashlib,json,math,pathlib
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[3]
HERE=pathlib.Path(__file__).parent
def read(p):return json.loads((ROOT/p).read_text())
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def near(a,b):assert math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-15),(a,b)
old=read('evidence/final/manifest.json');assert len(old['files'])==100
assert all(sha(p)==v for p,v in old['files'].items())
example=read('evidence/report-v2/examples.json');assert example['status']=='PASS'
assert all(sha(p)==h for p,h in example['inputs'].items())
assert sha('tools/report-v2/compute_examples.py')==example['script_sha256']
accepted=read('results/main-formal-v1/accepted_sessions.json')
data=[]
for p in accepted['accepted_sessions'].values():
    report=read(p['report']);assert report['raw_sha256']==sha(p['raw']) and report['status']=='PASS'
    data.extend(json.loads(x) for x in (ROOT/p['raw']).read_text().splitlines() if x.strip())
assert len(data)==2160
index={(r['doc_id'],r['session_id'],r['L'],r['O'],r['variant']):r for r in data};assert len(index)==2160
docs=sorted({r['doc_id'] for r in data});sessions=sorted({r['session_id'] for r in data})
for entry in example['decomposition']:
    L,O=entry['L'],entry['O']
    for field in ['request_ms','prefill_ms','decode_ms']:
        logs=[math.log(index[d,s,L,O,'B00'][field])-math.log(index[d,s,L,O,'B11'][field]) for d in docs for s in sessions]
        near(math.exp(math.fsum(logs)/90),entry[field+'_ratio'])
main=read('results/derived/main-formal/report.json');primary=next(r for r in main['results'] if r['primary_endpoint']);p=primary['comparisons']['B11/B00'];S=p['paired_geometric_speedup']
near(S,example['primary_speed_ratio']);near(100*(1/S-1),example['primary_latency_increase_percent'])
for got,ref in zip(example['primary_latency_increase_CI_percent'],[100*(1/p['ci95'][1]-1),100*(1/p['ci95'][0]-1)]):near(got,ref)
for a in example['actual_first_article']:
    d,s=a['doc_id'],a['session'];assert d==docs[0]
    base,variant=index[d,s,128,128,'B00'],index[d,s,128,128,'B11']
    assert a['baseline_ms']==base['request_ms'] and a['variant_ms']==variant['request_ms']
    assert a['run_ids']==[base['run_id'],variant['run_id']]
    near(a['ratio'],base['request_ms']/variant['request_ms']);near(a['log_ratio'],math.log(a['ratio']))
for d in docs:
    logs=[math.log(index[d,s,128,128,'B00']['request_ms'])-math.log(index[d,s,128,128,'B11']['request_ms']) for s in sessions]
    near(math.fsum(logs)/3,example['primary_article_logs'][d])
near(example['first_article_mean_log'],example['primary_article_logs'][docs[0]])
near(example['first_article_geometric_ratio'],math.exp(example['first_article_mean_log']))
draw=np.random.default_rng(20261203).integers(0,30,size=30)
assert draw.tolist()==example['first_bootstrap_draw_indices_zero_based']
near(math.exp(math.fsum(example['primary_article_logs'][docs[i]] for i in draw)/30),example['first_bootstrap_draw_ratio'])
near(primary['comparisons']['B10/B00']['paired_geometric_speedup']*primary['comparisons']['B01/B00']['paired_geometric_speedup']*math.exp(-primary['interaction_log_latency']['estimate']),S)
assert example['kv_bytes_per_token']==46080 and example['reserved_bytes']==47185920
assert example['kv_examples']=={'32':2903040,'128':7326720}
near(example['illustrative_amdahl']['maximum_speedup'],1/(1-example['illustrative_amdahl']['assumed_fraction']));assert example['illustrative_amdahl']['not_measured']
near(example['hypothetical_interaction']['interaction'],math.log(115*100/(110*110)))
near(example['hypothetical_interaction']['speedup'],100/115)
margin=read('evidence/numerical-margin-kernel-v2/report.json');m=example['observed_margin']
record=next(x for x in margin['records'] if (x['fixture'],x['variant'])==(m['fixture'],m['variant']))
assert all(m[k]==v for k,v in record['positions'][0].items())
assert m['top2_margin']>2*m['epsilon'] and m['reference_top1']==m['actual_top1']==198
support=read('evidence/verification/formal-analysis-recompute/comparison.json')
assert example['secondary_interaction']==next(x for x in support['studies']['main']['secondary_seed_sensitivity'] if (x['L'],x['O'])==(128,32))
inputs=['evidence/final/manifest.json','evidence/report-v2/examples.json','tools/report-v2/compute_examples.py','results/main-formal-v1/accepted_sessions.json','results/derived/main-formal/report.json','evidence/numerical-margin-kernel-v2/report.json','evidence/verification/formal-analysis-recompute/comparison.json']
out=dict(status='PASS',scope='Independent read-only document arithmetic; no new experiments, no new CI, no original test rerun',original100files_unchanged=True,checks=['18 phase ratios independently calculated using difference of logs and fsum','Actual three paired rows and run IDs verified; all30 article mean logs verified','One fixed seeded bootstrap draw verified; no full bootstrap or new interval generated','Primary percentage and reversed CI transform verified','Observed/hypothetical interaction, KV arithmetic and hypothetical Amdahl bound verified','Observed margin values and secondary-seed evidence match retained records'],inputs={p:sha(p) for p in inputs},script_sha256=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest())
with (HERE/'examples-review.json').open('x') as f:json.dump(out,f,indent=2)
print(json.dumps(out))
