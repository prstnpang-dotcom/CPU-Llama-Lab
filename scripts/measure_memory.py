"""Fresh-process Windows memory observations, separate from all timed requests."""
import argparse,ctypes,hashlib,json,os
from ctypes import wintypes
from pathlib import Path
from formal_gate import load_freeze
from export_weights import verify_export
from persistent_benchmark import BenchmarkClient
from run_policy import LOCK_PATH,validate_timeout,acquire_lock,release_lock

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def memory(pid):
 class Counters(ctypes.Structure):
  _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD),*[(name,ctypes.c_size_t) for name in ['PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage']]]
 kernel=ctypes.WinDLL('kernel32',use_last_error=True);psapi=ctypes.WinDLL('psapi',use_last_error=True);kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];kernel.OpenProcess.restype=wintypes.HANDLE;kernel.CloseHandle.argtypes=[wintypes.HANDLE];psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD];psapi.GetProcessMemoryInfo.restype=wintypes.BOOL
 handle=kernel.OpenProcess(0x0400|0x0010,False,pid)
 if not handle:raise ctypes.WinError(ctypes.get_last_error())
 try:
  counters=Counters();counters.cb=ctypes.sizeof(counters)
  if not psapi.GetProcessMemoryInfo(handle,ctypes.byref(counters),counters.cb):raise ctypes.WinError(ctypes.get_last_error())
  return {'peak_working_set_bytes':int(counters.PeakWorkingSetSize),'working_set_bytes':int(counters.WorkingSetSize),'peak_pagefile_bytes':int(counters.PeakPagefileUsage)}
 finally:kernel.CloseHandle(handle)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--freeze',required=True);p.add_argument('--authorization',required=True);p.add_argument('--out',required=True);p.add_argument('--weights',default='models/smollm2-fp32');p.add_argument('--private-dir',default='data/wikitext-private');p.add_argument('--build-manifest',default='build/kernel-v2/build-manifest.json');a=p.parse_args()
 if os.name!='nt':raise RuntimeError('Windows memory API required')
 freeze,freeze_hash=load_freeze(a.freeze,a.authorization)
 if freeze.get('study_kind')!='mechanism':raise ValueError('memory observation requires mechanism scope freeze')
 roles={x['role']:x for x in freeze['bound_files']}
 if roles.get('memory_probe',{}).get('sha256')!=sha(__file__):raise ValueError('memory probe not frozen')
 timeout=validate_timeout(freeze.get('timeout_seconds'),'mechanism')
 build_path=Path(a.build_manifest);build=json.loads(build_path.read_text());exe=build_path.parent/'Release/benchmark_server.exe'
 if build['status']!='PASS' or 'asan' in build['preset'] or sha(exe)!=freeze['identity']['exe_hash'] or sha(build_path)!=freeze['identity']['build_manifest_hash']:raise ValueError('memory binary identity')
 verify_export(Path(a.weights));weights=json.loads((Path(a.weights)/'manifest.json').read_text())
 if weights['weights_sha256']!=freeze['identity']['model_hash'] or weights['source_revision']!=freeze['identity']['model_revision']:raise ValueError('memory model mismatch')
 manifest=json.loads(Path(freeze['dataset_manifest']).read_text());doc_id=freeze['articles'][0]['id'];doc=next(d for d in manifest['formal'] if d['id']==doc_id);all_ids=json.loads((Path(a.private_dir)/doc['private_file']).read_text())['ids']
 out=Path(a.out);out.mkdir(parents=True,exist_ok=False);raw=out/'raw.jsonl';lock_token=acquire_lock(LOCK_PATH,{'stage':'memory','out':str(out),'freeze_sha256':freeze_hash});records=[]
 try:
  for L in [32,128]:
   ids=all_ids[:L]
   if hashlib.sha256(json.dumps(ids,separators=(',',':')).encode()).hexdigest()!=doc['prefix_hashes'][str(L)]:raise ValueError('memory input identity')
   for variant in ['A','B00']:
    if sha(exe)!=freeze['identity']['exe_hash'] or sha(build_path)!=freeze['identity']['build_manifest_hash']:raise ValueError('memory binary changed')
    client=None
    try:
     client=BenchmarkClient(exe.resolve(),Path(a.weights).resolve(),timeout=timeout)
     before=memory(client.process.pid);value=client.request(variant,freeze['tile'],32,ids);after=memory(client.process.pid)
     row={'status':'ok','phase':'memory','freeze_sha256':freeze_hash,'exe_hash':sha(exe),'doc_id':doc_id,'doc_hash':doc['doc_hash'],'variant':variant,'L':L,'O':32,'process_id':client.process.pid,'load_peak_working_set_bytes':before['peak_working_set_bytes'],**after,'kv_active_bytes':value['kv_active_bytes'],'kv_capacity_bytes':value['kv_capacity_bytes'],'expected_active_kv_bytes':0 if variant=='A' else 2*30*(L+31)*192*4,'token_output_hash':hashlib.sha256(json.dumps(value['tokens'],separators=(',',':')).encode()).hexdigest(),'scope':'fresh C++ process per path; resident engine reserves KV capacity even for A; not timed study'}
     if row['kv_active_bytes']!=row['expected_active_kv_bytes']:raise ValueError('active KV formula mismatch')
     with raw.open('a') as f:f.write(json.dumps(row)+'\n');f.flush();os.fsync(f.fileno())
     records.append(row)
    except BaseException as error:
     failed={'status':'FAIL','phase':'memory','freeze_sha256':freeze_hash,'doc_id':doc_id,'L':L,'O':32,'variant':variant,'error':type(error).__name__,'message':str(error)}
     with raw.open('a') as f:f.write(json.dumps(failed)+'\n');f.flush();os.fsync(f.fileno())
     raise
    finally:
     if client is not None:client.close()
  if any(len({r['token_output_hash'] for r in records if r['L']==L})!=1 for L in [32,128]):raise ValueError('memory A/B token mismatch')
  (out/'report.json').write_text(json.dumps({'status':'PASS','rows':4,'raw_sha256':sha(raw),'freeze_sha256':freeze_hash,'timing_claim':False},indent=2))
 except BaseException as error:
  (out/'report.json').write_text(json.dumps({'status':'FAIL','error':type(error).__name__,'freeze_sha256':freeze_hash}));raise
 finally:
  if not release_lock(LOCK_PATH,lock_token):print('WARNING: run lock no longer carries this process token; left in place for review')
if __name__=='__main__':main()
