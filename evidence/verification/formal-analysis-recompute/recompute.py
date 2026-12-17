"""Independent arithmetic from accepted JSONL; no project analysis imports."""
import datetime,hashlib,json,math,pathlib
import numpy as np

ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=pathlib.Path(__file__).resolve().parent
SEED=20261203
SECONDARY_SEED=20261206
DRAWS=10000
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def lines(p):return [json.loads(s) for s in (ROOT/p).read_text().splitlines() if s.strip()]
def load(study):
    prefix=f'results/{study}-formal-v1/'
    accepted=read(prefix+'accepted_sessions.json')
    assert accepted['status']=='PASS'
    data=[];sources={prefix+'accepted_sessions.json':sha(prefix+'accepted_sessions.json')}
    for session in sorted(accepted['accepted_sessions']):
        paths=accepted['accepted_sessions'][session];report=read(paths['report']);rows=lines(paths['raw'])
        assert report['status']=='PASS' and report['rows']==len(rows) and report['raw_sha256']==sha(paths['raw'])
        assert all(r['session_id']==session and r['status']=='ok' and not r['warmup'] for r in rows)
        data.extend(rows);sources.update({p:sha(p) for p in paths.values()})
    assert data==lines(prefix+'raw.jsonl')
    assert len({r['run_id'] for r in data})==len(data)
    assert len(data)==(2160 if study=='main' else 72)
    return data,sources
def numbers(data,study,seed):
    docs=sorted({r['doc_id'] for r in data});sessions=sorted({r['session_id'] for r in data})
    shapes=sorted({(r['L'],r['O']) for r in data})
    keyed={(r['doc_id'],r['session_id'],r['L'],r['O'],r['variant']):r for r in data}
    assert len(keyed)==len(data)
    indices=np.random.default_rng(seed).integers(0,len(docs),size=(DRAWS,len(docs)))
    entries=[];article_records=[]
    for length,output in shapes:
        ratios={}
        alternatives=['B10','B01','B11'] if study=='main' else ['B00']
        baseline='B00' if study=='main' else 'A'
        for variant in alternatives:
            matrix=[]
            for doc in docs:
                observations=[]
                for session in sessions:
                    first=keyed[doc,session,length,output,baseline];second=keyed[doc,session,length,output,variant]
                    assert first['token_output_hash']==second['token_output_hash']
                    assert all(math.isfinite(x['request_ms']) and x['request_ms']>0 for x in [first,second])
                    observations.append(math.log(first['request_ms']/second['request_ms']))
                matrix.append(observations)
            matrix=np.asarray(matrix);article=np.array([sum(x)/len(sessions) for x in matrix])
            draws=np.exp(np.mean(article[indices],axis=1))
            summary=dict(paired_geometric_speedup=float(math.exp(sum(article)/len(docs))),ci95=np.quantile(draws,[.025,.975]).tolist(),per_session={s:math.exp(sum(matrix[:,i])/len(docs)) for i,s in enumerate(sessions)},leave_one_session_out={s:math.exp(sum(matrix[:,[j for j in range(len(sessions)) if j!=i]].ravel())/(len(docs)*(len(sessions)-1))) for i,s in enumerate(sessions)})
            ratios[variant+'/'+baseline]=summary
            article_records.extend(dict(L=length,O=output,comparison=variant+'/'+baseline,doc_id=d,mean_log_ratio=float(article[i])) for i,d in enumerate(docs))
        if study=='main':
            interaction=[]
            for doc in docs:
                z=[]
                for session in sessions:
                    latency=lambda v:keyed[doc,session,length,output,v]['request_ms']
                    z.append(math.log((latency('B11')/latency('B10'))/(latency('B01')/latency('B00'))))
                interaction.append(sum(z)/len(z))
            v=np.asarray(interaction);boot=np.mean(v[indices],axis=1)
            entries.append(dict(L=length,O=output,comparisons=ratios,interaction_log_latency=dict(estimate=float(sum(v)/len(v)),ci95=np.quantile(boot,[.025,.975]).tolist())))
        else:
            value=ratios['B00/A'];value['paired_geometric_speedup_B00_over_A']=value.pop('paired_geometric_speedup');entries.append(dict(L=length,O=output,**value))
    return entries,article_records
def compare(actual,expected,path,errors,seen):
    if isinstance(actual,dict):
        for key,value in actual.items():compare(value,expected[key],path+'.'+key,errors,seen)
    elif isinstance(actual,list):
        assert len(actual)==len(expected)
        for i,value in enumerate(actual):compare(value,expected[i],path+f'[{i}]',errors,seen)
    elif isinstance(actual,(int,float)):
        difference=abs(actual-expected);relative=difference/abs(expected) if expected else difference
        seen.append(dict(path=path,actual=float(actual),expected=float(expected),relative_error=relative))
        if not math.isclose(actual,expected,rel_tol=1e-12,abs_tol=0):errors.append(seen[-1])
    else:assert actual==expected
def main():
    target=OUT/'comparison.json'
    if target.exists():raise RuntimeError('refusing overwrite recomputation')
    result=dict(status='PASS',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),seed=SEED,secondary_seed=SECONDARY_SEED,bootstrap_draws=DRAWS,relative_tolerance=1e-12,absolute_tolerance=0,implementation='Scalar log ratios and arithmetic means plus NumPy seeded cluster indices/quantiles; no summarize/project module imports',source_sha256=sha(pathlib.Path(__file__).relative_to(ROOT)),numpy_version=np.__version__,studies={})
    for study in ['main','mechanism']:
        data,sources=load(study);reference_path=f'results/derived/{study}-formal/report.json';reference=read(reference_path)
        assert reference['status']=='PASS' and reference['seed']==SEED and reference['bootstrap_draws']==DRAWS
        primary,articles=numbers(data,study,SEED);secondary,_=numbers(data,study,SECONDARY_SEED)
        discrepancies=[];checked=[];compare(primary,reference['results'],study,discrepancies,checked)
        result['studies'][study]=dict(status='PASS' if not discrepancies else 'FAIL',rows=len(data),source_hashes=sources,reference_sha256=sha(reference_path),numerical_values_compared=len(checked),max_relative_error=max(x['relative_error'] for x in checked),discrepancies=discrepancies,primary_results=primary,per_article_mean_log_ratios=articles,secondary_seed_sensitivity=secondary,secondary_scope='Sensitivity only; does not replace the preregistered seed, intervals or result')
        if discrepancies:result['status']='FAIL'
    target.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['status','seed','secondary_seed']}))
    print(json.dumps({s:{k:v[k] for k in ['status','rows','numerical_values_compared','max_relative_error']} for s,v in result['studies'].items()}))
    raise SystemExit(0 if result['status']=='PASS' else 1)
if __name__=='__main__':main()
