"""Summarize retained diagnostics and recover embedded manifest bytes; no inference."""
import hashlib, json
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[3]
out = Path(__file__).resolve().parent
def read(rel): return json.loads((root / rel).read_text(encoding='utf8'))
def sha(data): return hashlib.sha256(data).hexdigest()
comparison_path = 'evidence/verification/natural-fourpath-kernel-v2/report.json'
margin_path = 'evidence/numerical-margin-kernel-v2/report.json'
c, m = read(comparison_path), read(margin_path)
assert c['status'] == m['status'] == 'PASS'
assert sha((root / comparison_path).read_bytes()) == m['comparison_sha256']
historical = json.dumps(c['build_manifest'], indent=2).replace('\n', '\r\n').encode()
assert sha(historical) == c['build_manifest_sha256'] == m['build_manifest_sha256']
assert c['exe_sha256'] == m['exe_sha256'] == sha((root/'build/kernel-v2/Release/batch_trace.exe').read_bytes())
frozen = read('build/kernel-v2/build-manifest.json')
compiled = {k:v for k,v in frozen['source_sha256'].items() if k.endswith(('.cpp','.hpp','.h')) or k in ('CMakeLists.txt','CMakePresets.json')}
assert all(c['build_manifest']['source_sha256'].get(k) == v for k,v in compiled.items())
noncompiled_differences = [k for k in sorted(set(frozen['source_sha256'])|set(c['build_manifest']['source_sha256'])) if frozen['source_sha256'].get(k) != c['build_manifest']['source_sha256'].get(k)]
comparisons = {(r['fixture'], r['variant']): r for r in c['records']}
records = []
all_positions = []
for r in m['records']:
    p = r['positions']; all_positions.extend(p)
    assert all(v['sufficient_argmax_bound'] == (v['top2_margin'] > 2*v['epsilon']) for v in p)
    assert all(v['top1_equal'] == (v['reference_top1'] == v['actual_top1']) for v in p)
    source = comparisons[(r['fixture'],r['variant'])]
    records.append(dict(fixture=r['fixture'],variant=r['variant'],positions=len(p),
        top1_equal=sum(v['top1_equal'] for v in p),unique_max=sum(v['unique_reference_max'] for v in p),
        sufficient=sum(v['sufficient_argmax_bound'] for v in p),
        insufficient_but_equal=sum(not v['sufficient_argmax_bound'] and v['top1_equal'] for v in p),
        epsilon_quantiles=np.quantile([v['epsilon'] for v in p],[0,.25,.5,.75,1]).tolist(),
        margin_quantiles=np.quantile([v['top2_margin'] for v in p],[0,.25,.5,.75,1]).tolist(),
        max_abs=source['max_abs'],relative_l2=source['relative_l2']))
report = dict(status='PASS',positions=len(all_positions),records=records,
    top1_flips=sum(not v['top1_equal'] for v in all_positions),
    sufficient_count=sum(v['sufficient_argmax_bound'] for v in all_positions),
    max_epsilon=max(v['epsilon'] for v in all_positions),min_margin=min(v['top2_margin'] for v in all_positions),
    historical_manifest_sha256=sha(historical),frozen_manifest_sha256=sha((root/'build/kernel-v2/build-manifest.json').read_bytes()),
    identical_compiled_source_files=len(compiled),noncompiled_manifest_differences=noncompiled_differences,trace_sha256=c['exe_sha256'],
    lineage='Historical bytes reconstructed from embedded JSON using original Windows CRLF serialization; not an original file discovered on disk. Different build commits/timestamps, same compiled source hashes and trace binary.',
    scope='Coverage of correlated positions/nested prefixes/equal paths, not independent sample count; sufficient bound not necessary; no inference rerun.',
    inputs={rel:sha((root/rel).read_bytes()) for rel in (comparison_path,margin_path)},script_sha256=sha(Path(__file__).read_bytes()))
for name,data in [('historical-build-manifest-reconstructed.json',historical),('report.json',json.dumps(report,indent=2).encode())]:
    with (out/name).open('xb') as f: f.write(data)
print(json.dumps({k:report[k] for k in ['status','positions','top1_flips','sufficient_count','max_epsilon','min_margin','identical_compiled_source_files']}))
