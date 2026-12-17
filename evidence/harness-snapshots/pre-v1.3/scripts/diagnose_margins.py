"""Fixed-prefix margin diagnostics from retained comparison binaries, no inference."""
import argparse,hashlib,json,pathlib
import numpy as np

def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def margins(reference,actual):
 if reference.shape!=actual.shape or reference.ndim!=2 or reference.shape[1]<2 or not np.isfinite(reference).all() or not np.isfinite(actual).all():raise ValueError('invalid/nonfinite logits')
 top=np.argsort(reference,axis=1,kind='stable')[:,-2:];i=np.arange(len(reference));margin=reference[i,top[:,1]]-reference[i,top[:,0]];epsilon=np.max(abs(actual-reference),axis=1);same=reference.argmax(1)==actual.argmax(1);sufficient=margin>2*epsilon
 if np.any(sufficient & ~same):raise ValueError('sufficient-bound contradiction')
 return [dict(position=int(j),reference_top1=int(reference[j].argmax()),actual_top1=int(actual[j].argmax()),top2_margin=float(margin[j]),epsilon=float(epsilon[j]),unique_reference_max=bool(margin[j]>0),sufficient_argmax_bound=bool(sufficient[j]),top1_equal=bool(same[j])) for j in i]
def main():
 p=argparse.ArgumentParser();p.add_argument('--comparison',required=True);p.add_argument('--reference-root',default='evidence/development-english-v1');p.add_argument('--out',required=True);a=p.parse_args();source=pathlib.Path(a.comparison);report=json.loads(source.read_text());refs=pathlib.Path(a.reference_root);out=pathlib.Path(a.out)
 if out.exists():raise ValueError('refusing overwrite')
 if report.get('status')!='PASS':raise ValueError('comparison gate not passed')
 records=[]
 for row in report['records']:
  ref=refs/row['fixture']/'logits.bin';actual=source.parent/(row['fixture']+'-'+row['variant']+'.bin');shape=(row['positions'],-1)
  if sha(ref)!=row['reference_sha256'] or sha(actual)!=row['output_sha256']:raise ValueError('retained array hash mismatch')
  values=margins(np.fromfile(ref,dtype='<f4').reshape(shape).astype(float),np.fromfile(actual,dtype='<f4').reshape(shape).astype(float))
  records.append(dict(fixture=row['fixture'],variant=row['variant'],positions=values))
 result=dict(status='PASS',scope='fixed original AI-assisted development prose; overlapping prefixes and paths are not independent samples; sufficient bound is not necessary',comparison_sha256=sha(source),exe_sha256=report['exe_sha256'],build_manifest_sha256=report['build_manifest_sha256'],script_sha256=sha(__file__),records=records)
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2));print('PASS',len(records),'fixture-path records')
if __name__=='__main__':main()
