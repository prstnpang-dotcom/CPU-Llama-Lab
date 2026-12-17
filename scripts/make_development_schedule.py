"""Frozen development schedules for tile selection and long-pilot budgeting."""
import argparse,hashlib,itertools,json,pathlib,random
from make_schedule import make_schedule

def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',choices=['tile-selection','long-pilot','mechanism-pilot'],required=True);p.add_argument('--manifest',default='data/manifests/wikitext-v1/manifest.json');p.add_argument('--out',required=True);p.add_argument('--tile',type=int,choices=[16,32,64]);a=p.parse_args();source=pathlib.Path(a.manifest);manifest=json.loads(source.read_text());out=pathlib.Path(a.out)
 if out.exists():raise RuntimeError('refusing overwrite')
 rng=random.Random(20261204);rows=[]
 if a.stage=='tile-selection':
  docs=manifest['development'];permutations=list(itertools.permutations([16,32,64]))*2;rng.shuffle(permutations);docs=docs.copy();rng.shuffle(docs)
  if len(docs)!=12:raise ValueError('expected12 development articles')
  for doc,order in zip(docs,permutations):
   for pos,tile in enumerate(order):
    identity=f'tile-selection|{doc["id"]}|{tile}'
    rows.append(dict(run_id=hashlib.sha256(identity.encode()).hexdigest()[:24],phase='pilot',stage=a.stage,doc_id=doc['id'],doc_hash=doc['doc_hash'],session_id='tile-selection-session',L=128,O=128,variant='B11',tile=tile,order_index=len(rows),position_in_block=pos,warmup=False,numerical_mode='fp32-storage-fp64-linear-v1'))
 elif a.stage=='mechanism-pilot':
  if a.tile is None:p.error('--tile required after reviewed selection')
  blocks=list(itertools.product(manifest['development'][:2],[32,128]));rng.shuffle(blocks)
  for b,(doc,length) in enumerate(blocks):
   order=['A','B00'] if b%2==0 else ['B00','A']
   for pos,variant in enumerate(order):
    identity=f'mechanism-pilot|{doc["id"]}|{length}|{variant}'
    rows.append(dict(run_id=hashlib.sha256(identity.encode()).hexdigest()[:24],phase='pilot',stage=a.stage,doc_id=doc['id'],doc_hash=doc['doc_hash'],session_id='mechanism-pilot-session',L=length,O=32,variant=variant,tile=a.tile,order_index=len(rows),position_in_block=pos,warmup=False,numerical_mode='fp32-storage-fp64-linear-v1'))
 else:
  if a.tile is None:p.error('--tile required after reviewed selection')
  selected={x['id'] for x in manifest['development'][:2]};base=make_schedule(manifest,'pilot','full');rows=[r for r in base if r['doc_id'] in selected]
  for index,row in enumerate(rows):row['parent_order_index']=row['order_index'];row['order_index']=index;row['stage']=a.stage;row['tile']=a.tile;row['session_id']='long-pilot-session'
 out.mkdir(parents=True);(out/'schedule.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows));meta={'stage':a.stage,'phase':'pilot','rows':len(rows),'seed':20261204 if a.stage=='tile-selection' else 20261203,'manifest_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'schedule_sha256':hashlib.sha256((out/'schedule.jsonl').read_bytes()).hexdigest(),'formal_execution_enabled':False,'pre_registered_rules':'docs/development-selection-v1.2.md','warmups':'same persistent model; two per shape/path/tile before measured blocks, using development inputs'};(out/'metadata.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta))
if __name__=='__main__':main()
