"""Compare an already successfully built C++ binary with fixed-prefix HF evidence."""
import argparse,hashlib,json,pathlib,subprocess,sys
import numpy as np

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--reference',required=True);p.add_argument('--weights',default='models/smollm2-fp32');p.add_argument('--exe',default='build/release/Release/infer.exe');a=p.parse_args()
 root=pathlib.Path(__file__).resolve().parents[1];ref=pathlib.Path(a.reference).resolve();exe=pathlib.Path(a.exe).resolve();meta=json.loads((ref/'reference.json').read_text());ids=meta['ids'];before=digest(exe)
 subprocess.run([sys.executable,str(root/'scripts/export_weights.py'),'--out',a.weights,'--verify-only'],check=True)
 command=[str(exe),a.weights,str(ref/'cpp-rechecked.bin'),*map(str,ids)]
 result=subprocess.run(command,capture_output=True,text=True,timeout=300)
 (ref/'cpp-rechecked.stdout.txt').write_text(result.stdout);(ref/'cpp-rechecked.stderr.txt').write_text(result.stderr)
 result.check_returncode()
 if before!=digest(exe):raise RuntimeError('executable changed during verification')
 x=np.fromfile(ref/'logits.bin',dtype='<f4').reshape(meta['shape']);y=np.fromfile(ref/'cpp-rechecked.bin',dtype='<f4').reshape(meta['shape'])
 maxabs=float(np.max(np.abs(x-y)));rel=float(np.linalg.norm(x-y)/np.linalg.norm(x));matches=int(np.sum(x.argmax(-1)==y.argmax(-1)));passed=bool(np.isfinite(y).all() and maxabs<1e-3 and rel<1e-4 and matches==len(ids))
 report={'status':'PASS' if passed else 'FAIL','scope':'exploratory smoke; requires successful build before invocation','command':command,'exit_code':result.returncode,'exe_sha256':before,'reference_sha256':digest(ref/'logits.bin'),'source_sha256':{str(f.relative_to(root)):digest(f) for folder in ['src','include','tests'] for f in (root/folder).rglob('*') if f.is_file()},'max_abs':maxabs,'relative_l2':rel,'top1_matches':matches,'positions':len(ids),'thresholds':{'max_abs':1e-3,'relative_l2':1e-4,'top1':'all'}}
 (ref/'comparison-rechecked.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='source_sha256'}));sys.exit(0 if passed else 1)
if __name__=='__main__':main()
