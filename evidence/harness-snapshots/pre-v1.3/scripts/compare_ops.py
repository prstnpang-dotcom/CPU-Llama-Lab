"""Independent NumPy FP64 oracle for the fixed C++ operator probe fixtures."""
import argparse,json,hashlib,pathlib,subprocess,sys
import numpy as np

def main():
 p=argparse.ArgumentParser();p.add_argument('--exe',default='build/release/Release/ops_probe.exe');p.add_argument('--out',default='evidence/verification/ops-numpy.json');a=p.parse_args();exe=pathlib.Path(a.exe);digest=hashlib.sha256(exe.read_bytes()).hexdigest();q=subprocess.run([str(exe.resolve())],capture_output=True,text=True,timeout=30,check=True);actual=json.loads(q.stdout)
 x=np.array([1.,-2.,3.,-4.]);z=np.array([1000.,1001.,999.]);e=np.exp(z-z.max());g=np.array([-100.,-1.,0.,1.,100.]);u=np.arange(1.,6.);v=np.arange(64)/64;angle=7*np.power(100000.,-2*np.arange(32)/64);rot=np.r_[v[:32]*np.cos(angle)-v[32:]*np.sin(angle),v[32:]*np.cos(angle)+v[:32]*np.sin(angle)]
 expected={'rmsnorm':x/np.sqrt(np.mean(x*x)+1e-5),'softmax':e/e.sum(),'swiglu':g/(1+np.exp(-g))*u,'rope':rot};rows=[]
 for name,ref in expected.items():
  got=np.array(actual[name],dtype=np.float64)
  if got.shape!=ref.shape:raise ValueError('shape mismatch '+name)
  d=np.abs(got-ref);rows.append({'operator':name,'expected':ref.tolist(),'actual':got.tolist(),'finite':bool(np.isfinite(got).all()),'max_abs':float(d.max()),'relative_l2':float(np.linalg.norm(d)/max(np.linalg.norm(ref),1e-30)),'passed':bool(np.isfinite(got).all() and np.all(d<=1e-5+1e-4*np.abs(ref)))})
 if digest!=hashlib.sha256(exe.read_bytes()).hexdigest():raise RuntimeError('binary changed')
 report={'status':'PASS' if all(r['passed'] for r in rows) else 'FAIL','atol':1e-5,'rtol':1e-4,'scope':'four fixed operator fixtures; not exhaustive','exe_sha256':digest,'rows':rows};out=pathlib.Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2));print(report['status']);sys.exit(0 if report['status']=='PASS' else 1)
if __name__=='__main__':main()
