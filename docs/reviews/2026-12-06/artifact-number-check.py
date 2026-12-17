import csv,hashlib,json,math,pathlib
import numpy as np
R=pathlib.Path('D:/AI-Projects/CPU-Llama-Lab')
def read(p):return json.loads((R/p).read_text())
def sha(p):return hashlib.sha256((R/p).read_bytes()).hexdigest()
def rows(p):return [json.loads(s) for s in (R/p).read_text().splitlines() if s.strip()]
main=read('results/derived/main-formal/report.json');mapping={(x['L'],x['O']):x for x in main['results']}
csvrows=list(csv.DictReader((R/'docs/figures/main-formal/plotted-values.csv').open()))
assert len(csvrows)==18
for x in csvrows:
    expected=mapping[int(x['L']),int(x['O'])]['comparisons'][x['comparison']]
    assert [float(x[k]) for k in ['speedup','ci_low','ci_high']]==[expected['paired_geometric_speedup'],*expected['ci95']]
mechanism=read('docs/figures/mechanism/plotted-values.json')
assert mechanism['mechanism']==read('results/derived/mechanism-formal/report.json')['results']
assert mechanism['memory']==sorted(rows('results/mechanism-memory-v1/raw.jsonl'),key=lambda r:(r['L'],r['variant']))
m=read('evidence/numerical-margin-kernel-v2/report.json');c=read('evidence/verification/natural-fourpath-kernel-v2/report.json');e=read('evidence/verification/e3-margin-summary/report.json')
assert hashlib.sha256(json.dumps(c['build_manifest'],indent=2).replace('\n','\r\n').encode()).hexdigest()==m['build_manifest_sha256']==c['build_manifest_sha256']==e['historical_manifest_sha256']
assert sha('evidence/verification/e3-margin-summary/historical-build-manifest-reconstructed.json')==e['historical_manifest_sha256']
assert sha('build/kernel-v2/Release/batch_trace.exe')==m['exe_sha256']==e['trace_sha256']
f=read('build/kernel-v2/build-manifest.json')
compiled={k:v for k,v in f['source_sha256'].items() if k.endswith(('.cpp','.hpp','.h')) or k in ('CMakeLists.txt','CMakePresets.json')}
assert len(compiled)==29 and all(c['build_manifest']['source_sha256'][k]==v for k,v in compiled.items())
records={(x['fixture'],x['variant']):x for x in m['records']}
assert sum(len(x['positions']) for x in records.values())==2560
for x in e['records']:
    positions=records[x['fixture'],x['variant']]['positions'];assert x['positions']==len(positions)
    assert x['top1_equal']==sum(p['reference_top1']==p['actual_top1'] for p in positions)==len(positions)
    assert x['sufficient']==sum(p['top2_margin']>2*p['epsilon'] for p in positions)==len(positions)
    assert np.quantile([p['epsilon'] for p in positions],[0,.25,.5,.75,1]).tolist()==x['epsilon_quantiles']
    assert np.quantile([p['top2_margin'] for p in positions],[0,.25,.5,.75,1]).tolist()==x['margin_quantiles']
for x in read('docs/figures/margins/plotted-values.json'):
    p=records[x['fixture'],'B00']['positions'];assert len(p)==128
    assert x['twice_epsilon']==[2*v['epsilon'] for v in p] and x['margin']==[v['top2_margin'] for v in p]
dev=read('docs/figures/development/plotted-values.json');raw=rows('results/tile-selection-v1/raw.jsonl');times={(r['doc_id'],r['tile']):r['request_ms'] for r in raw}
assert dev['article_order']==sorted({r['doc_id'] for r in raw})
assert dev['tile_ratios']==[[times[d,t]/times[d,32] for t in [16,32,64]] for d in dev['article_order']]
for i,v in enumerate(dev['geometric_ratios']):assert math.isclose(v,math.exp(sum(math.log(r[i]) for r in dev['tile_ratios'])/12),rel_tol=1e-14)
micro=rows('results/micro-kernel-v1/raw.jsonl')
for label,values in dev['micro_ms'].items():
    cells=[r for r in micro if r['M']==1 and r['K']==576 and r['N']==49152]
    if label=='Baseline':cells=[r for r in cells if not r['tiled']]
    elif label=='New K: fallback':cells=[r for r in cells if r['tiled'] and r['tile']==32 and r['kernel_id']=='decode-fallback-v2']
    else:cells=[r for r in cells if r['tiled'] and r['tile']==32 and r['kernel_id']=='legacy-tiled-v1' and r['scratch']==('retained' if label.endswith('retained') else 'per-call')]
    assert values==[r['ms'] for r in cells] and len(values)==5
provenance=[]
for name in ['main-formal','mechanism','margins','development']:
    folder='docs/figures/'+name+'/';p=read(folder+'provenance.json')
    assert all(sha(folder+file)==h for file,h in p['outputs'].items())
    assert all(sha(file)==h for file,h in p.get('sources',{}).items())
    provenance.append({'path':folder+'provenance.json','sha256':sha(folder+'provenance.json')})
result=dict(status='PASS',checks=['18 main plotted estimates/intervals exactly equal accepted analysis','E2 and memory plotted records exactly equal accepted source','E3 reconstructed manifest digest,29compiled files and trace binary independently matched','2560 position entries and quantiles independently recomputed','Four margin plots use B00 length128 data exactly','Development tile ratios and20 micro observations independently matched','All four provenance output/source hashes matched'],provenance=provenance,limitations=['Figure raster visual inspection separately required','E3 lineage is reconstructed bytes with verified digest, not newly discovered original file','Main session/interaction plots use report directly; CSV contains workload ratios only'])
target=R/'docs/reviews/2026-12-06/artifact-number-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2));print(json.dumps(result))
