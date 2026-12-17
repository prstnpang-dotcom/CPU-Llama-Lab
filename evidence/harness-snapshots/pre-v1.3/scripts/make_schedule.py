"""Reproducible blocked schedules. Formal execution is deliberately not enabled."""
import argparse,hashlib,itertools,json,pathlib,random
VARIANTS=['B00','B10','B01','B11']
def make_schedule(manifest,phase='pilot',design='full',seed=20261203):
 if phase=='formal':raise ValueError('FORMAL BLOCKED: P2/P3 acceptance and immutable protocol freeze required')
 if phase not in ['pilot','draft-formal']:raise ValueError('unsupported phase')
 docs=manifest['development'] if phase=='pilot' else manifest['formal'];count=12 if phase=='pilot' else 30 if design=='full' else 15;docs=docs[:count]
 if len(docs)!=count:raise ValueError('insufficient article manifest')
 shapes=list(itertools.product([32,128,512] if design=='full' else [32,128],[32,128]));sessions=[f'session-{i+1}' for i in range(1 if phase=='pilot' else 3)];rng=random.Random(seed);rows=[]
 for session in sessions:
  blocks=list(itertools.product(docs,shapes));rng.shuffle(blocks)
  # Cycle every four shuffled blocks through a randomized Latin order, balancing each path's position.
  base=VARIANTS.copy();rng.shuffle(base)
  for block_index,(doc,(length,output)) in enumerate(blocks):
   if block_index%4==0:rng.shuffle(base)
   offset=block_index%4;order=base[offset:]+base[:offset]
   for position,variant in enumerate(order):
    identity=f'{phase}|{session}|{doc["id"]}|{length}|{output}|{variant}'
    rows.append({'run_id':hashlib.sha256(identity.encode()).hexdigest()[:24],'phase':phase,'doc_id':doc['id'],'doc_hash':doc['doc_hash'],'session_id':session,'L':length,'O':output,'variant':variant,'order_index':len(rows),'block_id':f'{session}-{block_index}','position_in_block':position,'warmup':False,'numerical_mode':'fp32-storage-fp64-linear-v1'})
 return rows

def main():
 p=argparse.ArgumentParser();p.add_argument('--manifest',default='data/manifests/wikitext-v1/manifest.json');p.add_argument('--phase',choices=['pilot','draft-formal','formal'],default='pilot');p.add_argument('--design',choices=['full','reduced'],default='full');p.add_argument('--seed',type=int,default=20261203);p.add_argument('--out',required=True);a=p.parse_args();source=pathlib.Path(a.manifest);rows=make_schedule(json.loads(source.read_text()),a.phase,a.design,a.seed);out=pathlib.Path(a.out)
 if out.exists():raise RuntimeError('refusing to overwrite schedule')
 out.mkdir(parents=True);(out/'schedule.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows));metadata={'phase':a.phase,'formal_execution_enabled':False,'design':a.design,'seed':a.seed,'rows':len(rows),'manifest_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'schedule_sha256':hashlib.sha256((out/'schedule.jsonl').read_bytes()).hexdigest(),'warmup_policy':'two development warmups per shape/path/session before measurement; separate records, not counted here','note':'draft-formal is planning only; no performance execution; pilot may run only after relevant correctness acceptance'};(out/'metadata.json').write_text(json.dumps(metadata,indent=2));print(json.dumps(metadata))
if __name__=='__main__':main()
