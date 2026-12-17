"""Freeze original AI-assisted English development fixtures before inference."""
import argparse,hashlib,json,pathlib,subprocess,sys
from transformers import AutoTokenizer

def main():
 p=argparse.ArgumentParser();p.add_argument('--model-dir',default='models/smollm2-135m');p.add_argument('--out',default='evidence/development-english-v1');p.add_argument('--generate-reference',action='store_true');a=p.parse_args();root=pathlib.Path(__file__).resolve().parents[1];out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True);tok=AutoTokenizer.from_pretrained(a.model_dir,local_files_only=True);records=[]
 for path in sorted((root/'tests/fixtures/development-english').glob('*.txt')):
  raw=path.read_bytes();text=raw.decode('utf-8-sig');ids=tok.encode(text,add_special_tokens=False)
  if len(ids)<128:raise ValueError('fixture too short '+path.name)
  for length in [32,128]:
   prefix=ids[:length];records.append({'id':path.stem+'-'+str(length),'source':'original AI-assisted English development prose, 2026-12-04; not sampled corpus','text_path':str(path.relative_to(root)).replace('\\','/'),'text_file_sha256':hashlib.sha256(raw).hexdigest(),'normalization':'UTF-8 BOM removed only; no other normalization','add_special_tokens':False,'length':length,'ids':prefix,'token_ids_sha256':hashlib.sha256(json.dumps(prefix,separators=(',',':')).encode()).hexdigest()})
 manifest={'schema_version':1,'scope':'development correctness only; not formal dataset or performance sample','created_date':'2026-12-04','tokenizer_sha256':{name:hashlib.sha256((pathlib.Path(a.model_dir)/name).read_bytes()).hexdigest() for name in ['tokenizer.json','tokenizer_config.json']},'records':records}
 target=out/'manifest.json';serialized=json.dumps(manifest,indent=2)
 if target.exists() and target.read_text()!=serialized:raise RuntimeError('refusing to change frozen manifest')
 target.write_text(serialized);print('FROZEN manifest SHA256 '+hashlib.sha256(target.read_bytes()).hexdigest(),flush=True)
 if a.generate_reference:
  for row in records:
   dest=out/row['id']
   if (dest/'reference.json').exists():raise RuntimeError('reference exists; do not overwrite '+str(dest))
   subprocess.run([sys.executable,str(root/'scripts/reference_model.py'),'--model-dir',a.model_dir,'--ids',','.join(map(str,row['ids'])),'--out',str(dest)],check=True,timeout=300)
if __name__=='__main__':main()
