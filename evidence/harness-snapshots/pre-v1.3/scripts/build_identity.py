"""Bind each binary to the source snapshot observed before the build."""
import argparse,hashlib,json,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('action',choices=['begin','finish']);p.add_argument('--preset',required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];target=root/'build'/a.preset/'build-manifest.json';target.parent.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(args):
 q=subprocess.run(['git',*args],cwd=root,capture_output=True);return q.stdout

def sources():
 fs=[p for folder in ['src','include','tests','scripts'] for p in (root/folder).rglob('*') if p.is_file() and p.suffix in ['.cpp','.hpp','.py','.ps1'] and '__pycache__' not in str(p)]
 fs += [root/'CMakeLists.txt',root/'CMakePresets.json'];return {str(p.relative_to(root)).replace('\\','/'):sha(p) for p in fs}
def compiled(s):return {k:v for k,v in s.items() if k.startswith(('src/','include/')) or k.endswith(('.cpp','CMakeLists.txt','CMakePresets.json','build.ps1','build_identity.py'))}
if a.action=='begin':
 data=dict(status='BUILDING',preset=a.preset,started_ns=time.time_ns(),git_commit=git(['rev-parse','HEAD']).decode().strip(),dirty_diff_sha256=hashlib.sha256(git(['diff','HEAD','--binary'])).hexdigest(),git_status=git(['status','--porcelain']).decode(),source_sha256=sources(),mode='strict-fp32-v1' if a.preset in ['release','asan'] else 'fp32-storage-fp64-linear-v1')
 target.write_text(json.dumps(data,indent=2))
else:
 data=json.loads(target.read_text());now=sources()
 if data.get('status')!='BUILDING':raise SystemExit('finish requires an active BUILDING manifest')
 cache=(target.parent/'CMakeCache.txt').read_text()
 enabled='CPULAB_DOUBLE_ACCUM:BOOL=ON' in cache
 actual_mode='fp32-storage-fp64-linear-v1' if enabled else 'strict-fp32-v1'
 if actual_mode!=data['mode']:raise SystemExit('CMake numerical mode differs from preset identity')
 if compiled(data['source_sha256'])!=compiled(now):
  data['status']='FAIL_SOURCE_CHANGED';target.write_text(json.dumps(data,indent=2));raise SystemExit('compiled source changed during build; reject artifacts')
 data['executables']={str(p.relative_to(target.parent)).replace('\\','/'):sha(p) for p in (target.parent/'Release').glob('*.exe')}
 if not data['executables']:raise SystemExit('no executables produced')
 data['build_config_sha256']={str(p.relative_to(target.parent)).replace('\\','/'):sha(p) for p in [target.parent/'CMakeCache.txt',*target.parent.glob('*.vcxproj')] if p.exists()}
 data['compile_settings']='MSVC /fp:strict; CPULAB_DOUBLE_ACCUM and CPULAB_ASAN recorded in CMakeCache; project hashes bind exact flags'
 data['status']='PASS';data['finished_ns']=time.time_ns();target.write_text(json.dumps(data,indent=2))
print(data['status'])
