"""Fail-closed real-model verification; every attempt retains its own evidence."""
import argparse,subprocess,json,hashlib,sys,time,os,datetime
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--weights',default='models/smollm2-fp32');p.add_argument('--asan',action='store_true');p.add_argument('--preset',choices=['release','asan','research','research-asan','variants','variants-asan','kernel-v2','kernel-v2-asan'],default='release');a=p.parse_args()
preset='asan' if a.asan and a.preset=='release' else a.preset
out=Path(a.out);out.mkdir(parents=True,exist_ok=True);attempt=out/('attempt-'+str(time.time_ns()));attempt.mkdir();records=[]
mode='fp32-storage-fp64-linear-v1' if preset.startswith(('research','variants','kernel-v2')) else 'strict-fp32-v1'
def report(value):
 value.update(preset=preset,numerical_mode=mode,attempt=str(attempt));data=json.dumps(value,indent=2);(out/'report.json').write_text(data);(attempt/'report.json').write_text(data)
report(dict(status='RUNNING'))
def run(cmd,env=None):
 q=subprocess.run(cmd,capture_output=True,text=True,errors='replace',timeout=600,env=env);records.append(dict(command=cmd,exit=q.returncode,stdout=q.stdout,stderr=q.stderr));data=json.dumps(records,indent=2);(attempt/'commands.json').write_text(data);(out/'commands.json').write_text(data)
 if q.returncode:raise RuntimeError('command failed; subsequent steps prohibited')
 return q
try:
 run([str(Path('.venv/Scripts/python.exe').resolve()),'scripts/export_weights.py','--out',a.weights,'--verify-only'])
 run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File','scripts/build.ps1','-Preset',preset])
 build_manifest_path=Path('build')/preset/'build-manifest.json';build_manifest=json.loads(build_manifest_path.read_text())
 if build_manifest.get('status')!='PASS' or build_manifest.get('mode')!=mode:raise RuntimeError('invalid build manifest')
 exe=Path('build')/preset/'Release'/'test_model.exe';before=hashlib.sha256(exe.read_bytes()).hexdigest();env=os.environ.copy()
 if build_manifest['executables'].get('Release/test_model.exe')!=before:raise RuntimeError('binary not bound to build manifest')
 if preset.endswith('asan'):
  vs=subprocess.check_output([r'C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe','-latest','-products','*','-property','installationPath'],text=True).strip()
  runtime=sorted((Path(vs)/'VC/Tools/MSVC').glob('*/bin/Hostx64/x64'))[-1];env['PATH']=str(runtime)+os.pathsep+env['PATH']
 q=run([str(exe.resolve()),a.weights],env)
 if 'mode='+mode not in q.stdout:raise RuntimeError('numerical mode identity mismatch')
 after=hashlib.sha256(exe.read_bytes()).hexdigest()
 if before!=after:raise RuntimeError('binary changed during verification')
 sources=build_manifest['source_sha256']
 report(dict(status='PASS',exe_sha256=after,mtime_ns=exe.stat().st_mtime_ns,build_manifest_sha256=hashlib.sha256(build_manifest_path.read_bytes()).hexdigest(),source_sha256=sources,scope='real 16token full/cache/batch/causal/chunk/reset/capacity'))
 print('PASS')
except Exception as e:
 report(dict(status='FAIL',error=str(e)));print(str(e),file=sys.stderr);sys.exit(1)
