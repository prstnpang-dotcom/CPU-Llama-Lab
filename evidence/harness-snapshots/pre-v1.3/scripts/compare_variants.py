"""Four runtime paths: frozen natural development inputs, unchanged HF tolerances."""
import argparse,hashlib,json,pathlib,subprocess,sys
import numpy as np

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--reference-root',default='evidence/development-english-v1');p.add_argument('--weights',default='models/smollm2-fp32');p.add_argument('--exe',default='build/research/Release/batch_trace.exe');p.add_argument('--build-manifest',default='build/research/build-manifest.json');p.add_argument('--tile',type=int,default=32);p.add_argument('--out',required=True);a=p.parse_args();refs=pathlib.Path(a.reference_root);out=pathlib.Path(a.out)
 if out.exists():raise RuntimeError('refusing overwrite evidence')
 out.mkdir(parents=True);exe=pathlib.Path(a.exe);build=pathlib.Path(a.build_manifest);identity=json.loads(build.read_text());binary_hash=sha(exe);build_hash=sha(build)
 if identity.get('status')!='PASS' or identity.get('mode')!='fp32-storage-fp64-linear-v1' or identity['executables'].get('Release/'+exe.name)!=binary_hash:raise RuntimeError('build identity invalid')
 manifest=json.loads((refs/'manifest.json').read_text());subprocess.run([sys.executable,'scripts/export_weights.py','--out',a.weights,'--verify-only'],check=True);records=[]
 for f in manifest['records']:
  ref=refs/f['id'];metadata=json.loads((ref/'reference.json').read_text())
  if metadata['ids']!=f['ids']:raise RuntimeError('reference IDs not frozen fixture')
  expected=np.fromfile(ref/'logits.bin',dtype='<f4').reshape(metadata['shape']).astype('float64');baseline=None
  for variant in ['B00','B10','B01','B11']:
   stem=f['id']+'-'+variant;dest=out/(stem+'.bin');cmd=[str(exe.resolve()),a.weights,str(dest),str(f['length']),*map(str,f['ids']),'--variant='+variant,'--tile='+str(a.tile)];q=subprocess.run(cmd,capture_output=True,text=True,timeout=300);(out/(stem+'.stdout.txt')).write_text(q.stdout);(out/(stem+'.stderr.txt')).write_text(q.stderr);q.check_returncode()
   if sha(exe)!=binary_hash or sha(build)!=build_hash:raise RuntimeError('build changed during validation')
   if variant not in q.stdout or 'fp32-storage-fp64-linear-v1' not in q.stdout:raise RuntimeError('runtime path identity absent')
   actual=np.fromfile(dest,dtype='<f4').reshape(expected.shape).astype('float64');delta=abs(expected-actual);finite=bool(np.isfinite(actual).all());bad=np.argwhere(delta>1e-4+1e-3*abs(expected));same=True if baseline is None else bool(np.array_equal(actual,baseline))
   if baseline is None:baseline=actual.copy()
   row={'fixture':f['id'],'variant':variant,'tile':a.tile,'positions':f['length'],'max_abs':float(delta.max()),'relative_l2':float(np.linalg.norm(delta)/max(np.linalg.norm(expected),1e-30)),'finite':finite,'failed_elements':len(bad),'first_failure':bad[0].tolist() if len(bad) else None,'top1_matches':int(np.sum(actual.argmax(-1)==expected.argmax(-1))),'bitwise_numeric_equal_B00':same,'passed':finite and not len(bad) and same,'reference_sha256':sha(ref/'logits.bin'),'output_sha256':sha(dest),'command':cmd};records.append(row);(out/'partial-records.json').write_text(json.dumps(records,indent=2));print(stem,row['passed'],row['max_abs'],flush=True)
 report={'status':'PASS' if all(r['passed'] for r in records) else 'FAIL','scope':'fixed development correctness, not performance','mode':'fp32-storage-fp64-linear-v1','tile':a.tile,'atol':1e-4,'rtol':1e-3,'exe_sha256':binary_hash,'build_manifest_sha256':build_hash,'build_manifest':identity,'fixture_manifest_sha256':sha(refs/'manifest.json'),'records':records};(out/'report.json').write_text(json.dumps(report,indent=2));print(report['status']);sys.exit(0 if report['status']=='PASS' else 1)
if __name__=='__main__':main()
