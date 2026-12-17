"""Layer-by-layer fixed-prefix differential validation; debug path only."""
import argparse,hashlib,json,pathlib,subprocess,sys
import numpy as np

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--reference',required=True);p.add_argument('--weights',default='models/smollm2-fp32');p.add_argument('--exe',default='build/release/Release/trace.exe');a=p.parse_args();root=pathlib.Path(__file__).resolve().parents[1];ref=pathlib.Path(a.reference);exe=pathlib.Path(a.exe);meta=json.loads((ref/'reference.json').read_text());ids=meta['ids'];before=sha(exe)
 subprocess.run([sys.executable,str(root/'scripts/export_weights.py'),'--out',a.weights,'--verify-only'],check=True)
 command=[str(exe.resolve()),a.weights,str(ref/'trace-logits.bin'),str(ref/'trace-hidden.bin'),*map(str,ids)];result=subprocess.run(command,capture_output=True,text=True,timeout=300);(ref/'trace.stdout.txt').write_text(result.stdout);(ref/'trace.stderr.txt').write_text(result.stderr);result.check_returncode()
 if before!=sha(exe):raise RuntimeError('binary changed during execution')
 expected=np.load(ref/'hidden_states.npz');actual=np.fromfile(ref/'trace-hidden.bin',dtype='<f4').reshape(31,len(ids),576);rows=[]
 # Provisional smoke tolerances declared before inspecting this new trace.
 atol=1e-3;rtol=1e-4
 for i in range(31):
  x=expected[str(i)].astype(np.float64);y=actual[i].astype(np.float64);delta=np.abs(x-y);finite=bool(np.isfinite(y).all());passed=finite and bool(np.all(delta<=atol+rtol*np.abs(x)));rows.append({'layer':i,'boundary':'embedding' if i==0 else 'final_norm' if i==30 else f'after_block_{i-1}','finite':finite,'max_abs':float(delta.max()),'relative_l2':float(np.linalg.norm(delta)/max(np.linalg.norm(x),1e-30)),'max_error_index':list(map(int,np.unravel_index(np.argmax(delta),delta.shape))),'passed':passed})
 x=np.fromfile(ref/'logits.bin',dtype='<f4').reshape(meta['shape']).astype(np.float64);y=np.fromfile(ref/'trace-logits.bin',dtype='<f4').reshape(meta['shape']).astype(np.float64);delta=np.abs(x-y);logit_atol=1e-4;logit_rtol=1e-3;lp=bool(np.isfinite(y).all() and np.all(delta<=logit_atol+logit_rtol*np.abs(x)));logits={'max_abs':float(delta.max()),'relative_l2':float(np.linalg.norm(delta)/np.linalg.norm(x)),'top1_matches':int(np.sum(x.argmax(-1)==y.argmax(-1))),'finite':bool(np.isfinite(y).all()),'passed':lp,'atol':logit_atol,'rtol':logit_rtol}
 report={'status':'PASS' if all(r['passed'] for r in rows) and lp else 'FAIL','scope':'exploratory synthetic fixed-prefix trace; not formal tolerance freeze','atol':atol,'rtol':rtol,'positions':len(ids),'exe_sha256':before,'reference_hidden_sha256':sha(ref/'hidden_states.npz'),'source_sha256':{str(f.relative_to(root)):sha(f) for folder in ['src','include'] for f in (root/folder).rglob('*') if f.is_file()},'layers':rows,'first_failed_layer':next((r['layer'] for r in rows if not r['passed']),None),'logits':logits,'command':command};(ref/'layer-comparison.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['layers','source_sha256','command']}));sys.exit(0 if report['status']=='PASS' else 1)
if __name__=='__main__':main()
