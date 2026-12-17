"""Fixed development-manifest batch-prefill comparisons; no performance claims."""
import argparse,hashlib,json,pathlib,subprocess,sys
import numpy as np

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--reference-root',default='evidence/development-english-v1');p.add_argument('--weights',default='models/smollm2-fp32');p.add_argument('--exe',default='build/research/Release/batch_trace.exe');p.add_argument('--out',default='evidence/verification/natural-batch-v1');a=p.parse_args();root=pathlib.Path(__file__).resolve().parents[1];refs=pathlib.Path(a.reference_root);manifest=json.loads((refs/'manifest.json').read_text());out=pathlib.Path(a.out)
 if out.exists():raise RuntimeError('output exists; use a new evidence directory')
 out.mkdir(parents=True);exe=pathlib.Path(a.exe);binary=digest(exe);records=[]
 subprocess.run([sys.executable,str(root/'scripts/export_weights.py'),'--out',a.weights,'--verify-only'],check=True)
 for fixture in manifest['records']:
  ref=refs/fixture['id'];meta=json.loads((ref/'reference.json').read_text())
  if meta['ids']!=fixture['ids']:raise ValueError('IDs differ from frozen manifest')
  x=np.fromfile(ref/'logits.bin',dtype='<f4').reshape(meta['shape']).astype('float64');outputs=[]
  for chunk in [fixture['length'],7]:
   stem=fixture['id']+'-chunk'+str(chunk);dest=out/(stem+'.bin');cmd=[str(exe.resolve()),a.weights,str(dest),str(chunk),*map(str,fixture['ids'])];q=subprocess.run(cmd,capture_output=True,text=True,timeout=300);(out/(stem+'.stdout.txt')).write_text(q.stdout);(out/(stem+'.stderr.txt')).write_text(q.stderr)
   if q.returncode:raise RuntimeError('batch process failed '+str(q.returncode))
   if 'fp32-storage-fp64-linear-v1' not in q.stdout or binary!=digest(exe):raise RuntimeError('mode/binary mismatch')
   y=np.fromfile(dest,dtype='<f4').reshape(x.shape).astype('float64');d=abs(x-y);tol=1e-4+1e-3*abs(x);finite=bool(np.isfinite(y).all());bad=np.argwhere(d>tol);outputs.append(y);record={'fixture':fixture['id'],'chunk':chunk,'mode':'fp32-storage-fp64-linear-v1','command':cmd,'exit_code':q.returncode,'finite':finite,'max_abs':float(d.max()),'relative_l2':float(np.linalg.norm(d)/max(np.linalg.norm(x),1e-30)),'top1_matches':int(np.sum(x.argmax(-1)==y.argmax(-1))),'positions':len(y),'failed_elements':len(bad),'first_failure':bad[0].tolist() if len(bad) else None,'passed':finite and len(bad)==0,'reference_sha256':digest(ref/'logits.bin'),'output_sha256':digest(dest)};records.append(record);print(stem,record['passed'],record['max_abs'],flush=True)
   (out/'partial-records.json').write_text(json.dumps(records,indent=2))
  if not np.array_equal(outputs[0],outputs[1]):raise RuntimeError('whole/chunk numerical mismatch '+fixture['id'])
 report={'status':'PASS' if all(r['passed'] for r in records) else 'FAIL','scope':'eight frozen original English development prefixes, not formal articles','exe_sha256':binary,'manifest_sha256':digest(refs/'manifest.json'),'source_sha256':{str(f.relative_to(root)):digest(f) for folder in ['src','include'] for f in (root/folder).rglob('*') if f.is_file()},'atol':1e-4,'rtol':1e-3,'records':records};(out/'report.json').write_text(json.dumps(report,indent=2));print(report['status']);sys.exit(0 if report['status']=='PASS' else 1)
if __name__=='__main__':main()
