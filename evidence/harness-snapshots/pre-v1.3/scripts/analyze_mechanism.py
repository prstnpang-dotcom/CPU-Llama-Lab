"""E2 known-cache mechanism summaries; separate from the W x K main estimand."""
import math
import numpy as np

def summarize_mechanism(records,bootstrap=10000,seed=20261203):
 if len(records)!=72:raise ValueError('E2 requires72 measurements')
 docs=sorted({r['doc_id'] for r in records});sessions=sorted({r['session_id'] for r in records});groups={}
 if len(docs)!=6 or len(sessions)!=3:raise ValueError('E2 requires6articles3sessions')
 for r in records:
  if r.get('variant') not in ('A','B00') or r.get('L') not in (32,128) or r.get('O')!=32 or r.get('fixed_length') is not True or r.get('status')!='ok':raise ValueError('invalid mechanism condition')
  if r.get('generated_count')!=32 or r.get('decode_calls')!=(0 if r['variant']=='A' else 31) or r.get('recompute_calls')!=(32 if r['variant']=='A' else 0):raise ValueError('mechanism generation accounting')
  if not math.isfinite(r['request_ms']) or r['request_ms']<=0:raise ValueError('invalid mechanism time')
  g=groups.setdefault((r['doc_id'],r['session_id'],r['L']),{})
  if r['variant'] in g:raise ValueError('duplicate E2 condition')
  g[r['variant']]=r
 if len(groups)!=36 or any(set(g)!=set(('A','B00')) for g in groups.values()):raise ValueError('missing E2 condition')
 if any(g['A']['token_output_hash']!=g['B00']['token_output_hash'] for g in groups.values()):raise ValueError('cache/recompute generated tokens differ')
 rng=np.random.default_rng(seed);indices=rng.integers(0,len(docs),(bootstrap,len(docs)));results=[]
 for length in (32,128):
  ratios=np.array([[math.log(groups[(d,s,length)]['A']['request_ms']/groups[(d,s,length)]['B00']['request_ms']) for s in sessions] for d in docs]);perarticle=ratios.mean(1);boot=np.exp(perarticle[indices].mean(1))
  results.append(dict(L=length,O=32,paired_geometric_speedup_B00_over_A=float(np.exp(perarticle.mean())),ci95=np.quantile(boot,[.025,.975]).tolist(),per_session={s:float(np.exp(ratios[:,i].mean())) for i,s in enumerate(sessions)},leave_one_session_out={s:float(np.exp(np.delete(ratios,i,axis=1).mean())) for i,s in enumerate(sessions)}))
 return dict(status='PASS',study_kind='mechanism',rows=72,articles=6,sessions=3,bootstrap_draws=bootstrap,seed=seed,results=results,scope='known cache-mechanism replication on six selected articles; not the primary W x K effect; conditional on one device and recorded sessions')
