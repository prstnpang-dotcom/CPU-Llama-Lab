"""Paired article-cluster analysis; synthetic tests are not empirical findings."""
import argparse,hashlib,json,math,pathlib,sys
import numpy as np
VARIANTS=('B00','B10','B01','B11')
IDENTITY=('numerical_mode','git_commit','exe_hash','protocol_hash','source_hash','model_hash','dirty_diff_hash','dataset_revision','manifest_hash','tokenizer_hash','threads','tile')
def validate(records,allow_formal=False):
 if not records:raise ValueError('empty data')
 seen=set();clean=[]
 for r in records:
  if not r.get('run_id') or r['run_id'] in seen:raise ValueError('missing/duplicate run_id')
  seen.add(r['run_id'])
  if type(r.get('warmup')) is not bool:raise ValueError('warmup must be boolean')
  if r.get('phase')=='formal' and not allow_formal:raise ValueError('FORMAL BLOCKED: use independently authorized formal entry point')
  if r.get('phase') not in (['synthetic','pilot','formal'] if allow_formal else ['synthetic','pilot']):raise ValueError('unsupported phase')
  if r.get('status')!='ok':raise ValueError('failed/censored rows require failure report; no normal speed estimate')
  if r['warmup']:continue
  for key in IDENTITY:
   if key not in r or r[key] is None or r[key]=='':raise ValueError('missing identity '+key)
  if r['numerical_mode']!='fp32-storage-fp64-linear-v1' or r['threads']!=1:raise ValueError('unsupported numerical mode/threads')
  if r.get('variant') not in VARIANTS:raise ValueError('unsupported variant')
  if not r.get('doc_id') or not r.get('doc_hash') or not r.get('session_id'):raise ValueError('missing article/session')
  for key in ['L','O']:
   if type(r.get(key)) is not int or r[key]<1:raise ValueError('invalid shape')
  if r.get('generated_count')!=r['O'] or r.get('decode_calls')!=r['O']-1:raise ValueError('incorrect generation/decode accounting')
  if r.get('fixed_length') is not True or not r.get('token_output_hash'):raise ValueError('missing fixed-length/output identity')
  if r.get('correctness_status')!='PASS':raise ValueError('correctness gate not passed')
  for key in ['request_ms','prefill_ms','decode_ms']:
   if isinstance(r.get(key),bool) or not isinstance(r.get(key),(int,float)) or not math.isfinite(r[key]) or r[key]<0:raise ValueError('invalid time '+key)
  if r['request_ms']<=0 or r['request_ms']+1e-6<r['prefill_ms']+r['decode_ms']:raise ValueError('invalid request boundary')
  clean.append(r)
 if not clean:raise ValueError('no measurement rows')
 for key in IDENTITY+('phase',):
  if len({r[key] for r in clean})!=1:raise ValueError('mixed identity '+key)
 document_hashes={}
 for r in clean:
  document_hashes.setdefault(r['doc_id'],set()).add(r['doc_hash'])
 if any(len(hashes)!=1 for hashes in document_hashes.values()):raise ValueError('mixed document hashes')
 output_groups={}
 for r in clean:
  key=(r['doc_id'],r['session_id'],r['L'],r['O']);output_groups.setdefault(key,set()).add(r['token_output_hash'])
 if any(len(hashes)!=1 for hashes in output_groups.values()):raise ValueError('paired output token hashes differ')
 groups={};docs={r['doc_id'] for r in clean};sessions={r['session_id'] for r in clean};shapes={(r['L'],r['O']) for r in clean}
 for r in clean:
  key=(r['doc_id'],r['session_id'],r['L'],r['O']);g=groups.setdefault(key,{})
  if r['variant'] in g:raise ValueError('duplicate paired condition')
  g[r['variant']]=r['request_ms']
 if len(groups)!=len(docs)*len(sessions)*len(shapes) or any(set(g)!=set(VARIANTS) for g in groups.values()):raise ValueError('missing paired conditions/articles/sessions')
 return clean,groups,sorted(docs),sorted(sessions),sorted(shapes)

def check_schedule(records,schedule):
 measurements=[r for r in records if not r.get("warmup",False)]
 actual={r["run_id"]:r for r in measurements};expected={r["run_id"]:r for r in schedule}
 if len(expected)!=len(schedule) or len(actual)!=len(measurements) or set(actual)!=set(expected):raise ValueError("schedule run IDs missing/extra/duplicated")
 for key,row in expected.items():
  for field in ["doc_id","doc_hash","session_id","L","O","variant","order_index"]:
   if actual[key].get(field)!=row[field]:raise ValueError("schedule condition mismatch")

def check_run_report(records,report,raw_hash):
 if report.get('status')!='PASS' or report.get('token_equivalence') is not True or report.get('raw_sha256')!=raw_hash:raise ValueError('pilot run report incomplete/failed/hash mismatch')
 if report.get('rows')!=len(records):raise ValueError('run report row count mismatch')
 if any(key not in report.get('identity',{}) for key in IDENTITY):raise ValueError('run report identity incomplete')
 for r in records:
  for key,value in report.get('identity',{}).items():
   if r.get(key)!=value:raise ValueError('run report identity mismatch')

def summarize(records,bootstrap=10000,seed=20261203,allow_formal=False):
 clean,groups,docs,sessions,shapes=validate(records,allow_formal)
 if bootstrap<100:raise ValueError('too few bootstrap draws')
 rng=np.random.default_rng(seed);indices=rng.integers(0,len(docs),size=(bootstrap,len(docs)));results=[]
 for length,output in shapes:
  t=np.array([[[groups[(d,s,length,output)][v] for v in VARIANTS] for s in sessions] for d in docs]);logs=np.log(t)
  comparisons={}
  for variant,idx in [('B10',1),('B01',2),('B11',3)]:
   r=logs[:,:,0]-logs[:,:,idx];per_article=r.mean(axis=1);boot=np.exp(per_article[indices].mean(axis=1));entry={'paired_geometric_speedup':float(np.exp(per_article.mean())),'ci95':np.quantile(boot,[.025,.975]).tolist(),'per_session':{s:float(np.exp(r[:,i].mean())) for i,s in enumerate(sessions)},'leave_one_session_out':{s:float(np.exp(np.delete(r,i,axis=1).mean())) for i,s in enumerate(sessions)} if len(sessions)>1 else {},'bootstrap_unit':'article; all sessions and conditions retained'};comparisons[variant+'/B00']=entry
  interaction=logs[:,:,3]-logs[:,:,1]-logs[:,:,2]+logs[:,:,0];per_article=interaction.mean(axis=1);boot=per_article[indices].mean(axis=1)
  results.append({'L':length,'O':output,'primary_endpoint':length==128 and output==128,'comparisons':comparisons,'interaction_log_latency':{'estimate':float(per_article.mean()),'ci95':np.quantile(boot,[.025,.975]).tolist()},'interval_scope':'conditional on observed sessions/device; secondary workload intervals are exploratory, not simultaneous'})
 return {'status':'PASS','phase':clean[0]['phase'],'evidence_kind':'synthetic validation only' if clean[0]['phase']=='synthetic' else 'frozen formal study; conditional on recorded device/sessions' if clean[0]['phase']=='formal' else 'development pilot only, not formal conclusion','articles':len(docs),'sessions':len(sessions),'measurement_rows':len(clean),'bootstrap_draws':bootstrap,'seed':seed,'identity':{k:clean[0][k] for k in IDENTITY},'results':results}

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',required=True);p.add_argument('--out',required=True);p.add_argument('--bootstrap',type=int,default=10000);p.add_argument('--schedule');p.add_argument('--run-report');a=p.parse_args();raw=pathlib.Path(a.raw);out=pathlib.Path(a.out)
 if out.exists():raise RuntimeError('refusing overwrite analysis')
 records=[json.loads(line) for line in raw.read_text().splitlines() if line.strip()]
 if any(r.get('phase')=='pilot' for r in records):
  if not a.schedule:raise ValueError('pilot requires expected schedule to detect whole missing blocks')
  run_path=pathlib.Path(a.run_report) if a.run_report else raw.parent/'report.json'
  check_run_report(records,json.loads(run_path.read_text()),hashlib.sha256(raw.read_bytes()).hexdigest())
 if a.schedule:check_schedule(records,[json.loads(line) for line in pathlib.Path(a.schedule).read_text().splitlines() if line.strip()])
 report=summarize(records,a.bootstrap);report['raw_sha256']=hashlib.sha256(raw.read_bytes()).hexdigest();report['analysis_sha256']=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest();out.mkdir(parents=True);(out/'report.json').write_text(json.dumps(report,indent=2));print(report['evidence_kind'])
if __name__=='__main__':main()
