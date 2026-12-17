"""Predeclared tile selection. Development data only; no inferential speed claim."""
import argparse, hashlib, json, math, pathlib
from analyze import IDENTITY, check_schedule

def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

def select(rows, schedule, report, raw_hash, manifest):
    expected_docs={d['id']:d['doc_hash'] for d in manifest['development']}
    if len(expected_docs)!=12 or {r.get('doc_id') for r in schedule}!=set(expected_docs) or any(r.get('doc_hash')!=expected_docs.get(r.get('doc_id')) for r in schedule):
        raise ValueError('schedule differs from frozen development articles')
    if report.get('status') != 'PASS' or report.get('token_equivalence') is not True or report.get('raw_sha256') != raw_hash or report.get('rows') != len(rows):
        raise ValueError('incomplete or mismatched tile report')
    if len(rows) != 36 or any(r.get('warmup') is not False for r in rows):
        raise ValueError('expected36 measured rows')
    check_schedule(rows, schedule)
    expected = {r['run_id']: r for r in schedule}
    groups = {}
    for r in rows:
        if r.get('phase') != 'pilot' or r.get('stage') != 'tile-selection' or r.get('variant') != 'B11' or (r.get('L'),r.get('O')) != (128,128):
            raise ValueError('invalid development selection cell')
        if r.get('tile') != expected[r['run_id']]['tile'] or r.get('tile') not in (16,32,64):
            raise ValueError('tile schedule mismatch')
        if r.get('status') != 'ok' or r.get('correctness_status') != 'PASS' or r.get('generated_count') != 128 or r.get('decode_calls') != 127 or r.get('fixed_length') is not True:
            raise ValueError('failed generation or correctness gate')
        for key in ('request_ms','prefill_ms','decode_ms'):
            if type(r.get(key)) not in (int,float) or not math.isfinite(r[key]) or r[key] < 0: raise ValueError('invalid timing')
        if r['request_ms'] <= 0 or r['request_ms']+1e-6 < r['prefill_ms']+r['decode_ms']: raise ValueError('invalid request boundary')
        g=groups.setdefault(r['doc_id'],{})
        if r['tile'] in g: raise ValueError('duplicate candidate')
        g[r['tile']]=r
    if len(groups)!=12 or any(set(g)!={16,32,64} for g in groups.values()): raise ValueError('missing article/candidate')
    for key in tuple(k for k in IDENTITY if k!='tile')+('kernel_id','build_manifest_hash'):
        if any(r.get(key) in (None,'') for r in rows) or len({r[key] for r in rows})!=1: raise ValueError('missing/mixed identity '+key)
        if report.get('identity',{}).get(key)!=rows[0][key]: raise ValueError('report identity mismatch '+key)
    for g in groups.values():
        if any(not r.get('token_output_hash') for r in g.values()) or len({r['token_output_hash'] for r in g.values()})!=1: raise ValueError('candidate outputs differ')
    scores={t:sum(math.log(g[t]['request_ms']) for g in groups.values())/12 for t in (16,32,64)}
    best=min(scores.values()); ratios={t:math.exp(s-best) for t,s in scores.items()}
    return dict(status='PASS',stage='tile-selection',identity={k:rows[0][k] for k in tuple(k for k in IDENTITY if k!='tile')+('kernel_id','build_manifest_hash')},selected_tile=min(t for t in scores if ratios[t]<=1.01),mean_log_request_ms=scores,ratio_to_best=ratios,articles=12,rows=36,scope='development selection only; shared B11-selected tile is not independently optimal for B01')

def main():
    p=argparse.ArgumentParser();p.add_argument('--raw',required=True);p.add_argument('--schedule',required=True);p.add_argument('--manifest',default='data/manifests/wikitext-v1/manifest.json');p.add_argument('--out',required=True);a=p.parse_args()
    raw=pathlib.Path(a.raw);out=pathlib.Path(a.out)
    if out.exists(): raise ValueError('refusing overwrite')
    read=lambda path:[json.loads(x) for x in pathlib.Path(path).read_text().splitlines() if x.strip()]
    report=json.loads((raw.parent/'report.json').read_text());metadata=json.loads((pathlib.Path(a.schedule).parent/'metadata.json').read_text())
    if metadata.get('manifest_sha256')!=sha(a.manifest) or metadata.get('schedule_sha256')!=sha(a.schedule) or report.get('identity',{}).get('manifest_hash')!=sha(a.manifest):raise ValueError('schedule/manifest identity mismatch')
    if report.get('identity',{}).get('schedule_hash')!=sha(a.schedule):raise ValueError('report schedule identity mismatch')
    result=select(read(raw),read(a.schedule),report,sha(raw),json.loads(pathlib.Path(a.manifest).read_text()))
    result.update(raw_sha256=sha(raw),schedule_sha256=sha(a.schedule),analysis_sha256=sha(__file__))
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__': main()
