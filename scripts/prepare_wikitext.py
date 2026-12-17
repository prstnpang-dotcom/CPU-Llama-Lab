"""Reconstruct WikiText articles and freeze disjoint manifests; never run inference."""
import argparse,hashlib,json,pathlib,re,unicodedata
import pyarrow.parquet as pq
from transformers import AutoTokenizer
REV='b08601e04326c79dfdd32d625aee71d232d685c3'
SOURCE_HASHES={'README.md': 'd5aabf145d341366745ac703b5844c442c143943b6c77929481395c822b1c28c', 'test.parquet': '5f1bea067869d04849c0f975a2b29c4ff47d867f484f5010ea5e861eab246d91', 'train.parquet': 'e83889baabc497075506f91975be5fac0d45c5290b6b20582c8cd1e853d0c9f7', 'validation.parquet': '204929b7ff9d6184953f867dedb860e40aa69c078fc1e54b3baaa8fb28511c4c'}
def h(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def normalize(s):return ' '.join(unicodedata.normalize('NFC',s).split())
def articles(rows,split):
 result=[];title=None;body=[];start=None
 def flush(end):
  if title is not None:
   text=normalize('\n'.join(body));normtitle=normalize(title).casefold();result.append({'article_id':f'{start}:{normtitle}','title':title,'title_hash':h(normtitle),'doc_hash':h(text),'text':text,'row_start':start,'row_end_exclusive':end,'split':split})
 for i,line in enumerate(rows):
  # A top-level title has exactly one surrounding equals sign. Subheadings remain body.
  match=re.fullmatch(r'\s*=\s+([^=].*?)\s+=\s*',line)
  if match and not match.group(1).rstrip().endswith('='):
   flush(i);title=match.group(1).strip();body=[];start=i
  elif title is not None:body.append(line)
 flush(len(rows));return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',default='data/wikitext-source');p.add_argument('--model-dir',default='models/smollm2-135m');p.add_argument('--out',default='data/manifests/wikitext-v1');p.add_argument('--private-out',default='data/wikitext-private');a=p.parse_args();src=pathlib.Path(a.source);out=pathlib.Path(a.out);private=pathlib.Path(a.private_out)
 if out.exists():raise RuntimeError('refusing overwrite frozen manifest directory')
 for name,expected in SOURCE_HASHES.items():
  if hashlib.sha256((src/name).read_bytes()).hexdigest()!=expected:raise ValueError('source digest differs from frozen revision: '+name)
 tok=AutoTokenizer.from_pretrained(a.model_dir,local_files_only=True);pools={};counts={}
 for split in ['train','test','validation']:
  pool=articles(pq.read_table(src/(split+'.parquet'))['text'].to_pylist(),split);eligible=[]
  for item in pool:
   ids=tok.encode(item['text'],add_special_tokens=False)
   if len(ids)>=640:item['ids']=ids;item['token_count']=len(ids);item['selection_hash']=h('20261203|'+split+'|'+item['article_id']);eligible.append(item)
  pools[split]=sorted(eligible,key=lambda x:x['selection_hash']);counts[split]={'articles':len(pool),'eligible':len(eligible)}
 def select(pool,n,excluded_titles=None,excluded_docs=None):
  titles=set(excluded_titles or []);docs=set(excluded_docs or []);chosen=[]
  for row in pool:
   if row['title_hash'] in titles or row['doc_hash'] in docs:continue
   chosen.append(row);titles.add(row['title_hash']);docs.add(row['doc_hash'])
   if len(chosen)==n:break
  return chosen
 dev=select(pools['train'],12)
 if len(dev)!=12:raise ValueError('insufficient development articles')
 formal=select(pools['test'],30,{x['title_hash'] for x in dev},{x['doc_hash'] for x in dev})
 if len(formal)<30:formal+=select(pools['validation'],30-len(formal),{x['title_hash'] for x in dev+formal},{x['doc_hash'] for x in dev+formal})
 if len(formal)!=30:raise ValueError('insufficient formal articles')
 out.mkdir(parents=True);private.mkdir(parents=True,exist_ok=True);manifest={'schema_version':1,'dataset':'Salesforce/wikitext','config':'wikitext-2-raw-v1','revision':REV,'license_from_card':['cc-by-sa-3.0','gfdl'],'source_files':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in src.iterdir() if f.is_file()},'tokenizer_sha256':{n:hashlib.sha256((pathlib.Path(a.model_dir)/n).read_bytes()).hexdigest() for n in ['tokenizer.json','tokenizer_config.json']},'normalization':'NFC plus whitespace collapse; exclude top-level title, retain section headings; no BOS; add_special_tokens=False','selection':'sha256(20261203|split|article_id); article_id=row_start:casefolded normalized title; unique title/doc hashes; test first then validation if needed','counts':counts,'formal_performance_observed':False,'development':[],'formal':[]}
 for label,rows in [('development',dev),('formal',formal)]:
  for index,item in enumerate(rows):
   key=f'{label}-{index:02d}';payload={'ids':item['ids'],'text':item['text']};private_file=private/(key+'.json');serialized=json.dumps(payload,ensure_ascii=False)
   if private_file.exists() and private_file.read_text(encoding='utf8')!=serialized:raise RuntimeError('private corpus file differs: '+str(private_file))
   private_file.write_text(serialized,encoding='utf8');record={k:v for k,v in item.items() if k not in ['text','ids']};record['id']=key;record['private_file']=key+'.json';record['prefix_hashes']={str(n):h(json.dumps(item['ids'][:n],separators=(',',':'))) for n in [32,128,512]};manifest[label].append(record)
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf8');print(json.dumps({'counts':counts,'dev':len(dev),'formal':len(formal),'formal_splits':sorted(set(x['split'] for x in formal)),'manifest_sha256':hashlib.sha256((out/'manifest.json').read_bytes()).hexdigest()}))
if __name__=='__main__':main()
