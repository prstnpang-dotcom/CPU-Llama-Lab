"""Windows keep-awake helper for long timed runs (orchestration only; not part of the frozen harness).

Holds ES_CONTINUOUS | ES_SYSTEM_REQUIRED via SetThreadExecutionState in its own process, so idle-timeout system
sleep is suppressed while it runs. It never requests ES_DISPLAY_REQUIRED and never changes power plans or settings.

LIMITATION: this request does NOT block an explicit sleep request made by a user (Start menu, power button, lid)
or by an application calling a suspend API. The 2026-12-05 interruption was logged with sleep reason
"Application API", which this helper cannot prevent; only the operator can avoid such requests.

The request is released when the first of these happens:
- the stop file appears;
- the tracked process (pid plus exact creation time) exits;
- the finite safety expiry (--max-seconds) is reached;
- an error occurs.

If the helper process itself is killed, Windows drops the thread's execution-state request with the thread.

Evidence is written to --log-dir: identity.json, events.jsonl, ready.json after a successful acquire, and
release.json on every exit path after validation.

Exit codes:
- 0: released normally;
- 2: invalid arguments, nothing acquired;
- 3: acquire failed;
- 4: error while held (released).
"""
import argparse,ctypes,datetime,hashlib,json,os,pathlib,sys,time
from ctypes import wintypes

ES_CONTINUOUS=0x80000000;ES_SYSTEM_REQUIRED=0x00000001;ES_DISPLAY_REQUIRED=0x00000002
MAX_EXPIRY_SECONDS=12*3600
def utc_now():return datetime.datetime.now(datetime.timezone.utc).isoformat()

class Log:
 def __init__(self,folder):self.folder=pathlib.Path(folder)
 def event(self,kind,**fields):
  with (self.folder/'events.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'utc':utc_now(),'event':kind,**fields})+'\n');f.flush();os.fsync(f.fileno())
 def write(self,name,obj):(self.folder/name).write_text(json.dumps(obj,indent=2)+'\n',encoding='utf8')

def kernel32():
 k=ctypes.WinDLL('kernel32',use_last_error=True)
 k.SetThreadExecutionState.argtypes=[wintypes.DWORD];k.SetThreadExecutionState.restype=wintypes.DWORD
 k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];k.OpenProcess.restype=wintypes.HANDLE
 k.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4;k.GetProcessTimes.restype=wintypes.BOOL
 k.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)];k.GetExitCodeProcess.restype=wintypes.BOOL
 k.CloseHandle.argtypes=[wintypes.HANDLE];k.GetCurrentProcess.restype=wintypes.HANDLE;k.GetCurrentProcess.argtypes=[]
 return k

def filetime_utc(ft):
 ticks=(ft.dwHighDateTime<<32)|ft.dwLowDateTime
 return datetime.datetime(1601,1,1,tzinfo=datetime.timezone.utc)+datetime.timedelta(microseconds=ticks//10)

def process_info(k,pid):
 """(creation_utc, alive) for pid, or (None, False) if it cannot be opened."""
 handle=k.OpenProcess(0x1000,False,pid) if pid else k.GetCurrentProcess()  # PROCESS_QUERY_LIMITED_INFORMATION
 if not handle:return None,False
 try:
  times=[wintypes.FILETIME() for _ in range(4)]
  if not k.GetProcessTimes(handle,*[ctypes.byref(t) for t in times]):return None,False
  code=wintypes.DWORD()
  alive=bool(k.GetExitCodeProcess(handle,ctypes.byref(code))) and code.value==259  # STILL_ACTIVE
  return filetime_utc(times[0]),alive
 finally:
  if pid:k.CloseHandle(handle)

def system_execution_state():
 """Aggregate system execution state (CallNtPowerInformation SystemExecutionState); None if unavailable."""
 try:
  power=ctypes.WinDLL('powrprof');value=wintypes.ULONG()
  power.CallNtPowerInformation.argtypes=[ctypes.c_int,ctypes.c_void_p,wintypes.ULONG,ctypes.c_void_p,wintypes.ULONG];power.CallNtPowerInformation.restype=ctypes.c_long
  status=power.CallNtPowerInformation(16,None,0,ctypes.byref(value),ctypes.sizeof(value))
  return {'ntstatus':status,'flags_hex':hex(value.value),'system_required_bit':bool(value.value&ES_SYSTEM_REQUIRED),'display_required_bit':bool(value.value&ES_DISPLAY_REQUIRED)} if status==0 else {'ntstatus':status}
 except Exception as error:return {'error':type(error).__name__}

def parse_args(argv):
 p=argparse.ArgumentParser(description=__doc__.split('\n')[0])
 p.add_argument('--log-dir',required=True);p.add_argument('--max-seconds',type=int,required=True)
 p.add_argument('--stop-file');p.add_argument('--watch-pid',type=int);p.add_argument('--watch-creation-utc')
 p.add_argument('--poll-seconds',type=float,default=2.0)
 p.add_argument('--self-test-acquire-failure',action='store_true',help='test only: treat the acquire call as failed')
 return p.parse_args(argv)

def main(argv=None):
 a=parse_args(argv);folder=pathlib.Path(a.log_dir)
 if os.name!='nt':print('Windows only',file=sys.stderr);return 2
 if folder.exists():print('log dir already exists; refusing',file=sys.stderr);return 2
 folder.mkdir(parents=True);log=Log(folder);k=kernel32()
 me_created,_=process_info(k,0)
 identity={'pid':os.getpid(),'process_creation_utc':me_created.isoformat() if me_created else None,'python':sys.executable,'script':str(pathlib.Path(__file__).resolve()),'script_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),
  'argv':sys.argv if argv is None else argv,'requested_flags':'ES_CONTINUOUS|ES_SYSTEM_REQUIRED','display_required':False,'power_settings_changed':False,
  'limitation':'Does not block explicit user or application sleep requests (Application API, Start menu, power button, lid).'}
 log.write('identity.json',identity);log.event('start',pid=os.getpid())
 def refuse(reason):log.event('refused',reason=reason);log.write('release.json',{'status':'REFUSED_NOT_ACQUIRED','reason':reason,'utc':utc_now()});print(reason,file=sys.stderr);return 2
 if not 1<=a.max_seconds<=MAX_EXPIRY_SECONDS:return refuse(f'--max-seconds must be within 1..{MAX_EXPIRY_SECONDS}')
 if a.poll_seconds<=0 or a.poll_seconds>30:return refuse('--poll-seconds must be within (0,30]')
 if not a.stop_file and a.watch_pid is None:return refuse('need --stop-file and/or --watch-pid (plus the finite --max-seconds)')
 if a.stop_file and pathlib.Path(a.stop_file).exists():return refuse('stop file already exists before acquire')
 watch=None
 if a.watch_pid is not None:
  if not a.watch_creation_utc:return refuse('--watch-pid requires --watch-creation-utc to guard against PID reuse')
  created,alive=process_info(k,a.watch_pid)
  try:expected=datetime.datetime.fromisoformat(a.watch_creation_utc.replace('Z','+00:00'))
  except ValueError:return refuse('invalid --watch-creation-utc')
  if created is None or not alive:return refuse('tracked process is not running')
  if abs((created-expected).total_seconds())>1:return refuse(f'tracked process creation time {created.isoformat()} differs from expected')
  watch={'pid':a.watch_pid,'creation_utc':created.isoformat()}
 before=system_execution_state()
 previous=0 if a.self_test_acquire_failure else k.SetThreadExecutionState(ES_CONTINUOUS|ES_SYSTEM_REQUIRED)
 if previous==0:
  err=ctypes.get_last_error();log.event('acquire_failed',last_error=err,self_test=a.self_test_acquire_failure)
  log.write('release.json',{'status':'ACQUIRE_FAILED','last_error':err,'self_test':a.self_test_acquire_failure,'utc':utc_now()});return 3
 acquired=utc_now();expiry=time.monotonic()+a.max_seconds
 log.write('ready.json',{'status':'HELD','acquired_utc':acquired,'pid':os.getpid(),'previous_thread_state_hex':hex(previous),'system_state_before':before,'system_state_after_acquire':system_execution_state(),'max_seconds':a.max_seconds,'stop_file':a.stop_file,'watch':watch})
 log.event('acquired',previous_thread_state_hex=hex(previous))
 reason='error';code=4;detail=None
 try:
  while True:
   if a.stop_file and pathlib.Path(a.stop_file).exists():reason='stop_file';code=0;break
   if watch:
    created,alive=process_info(k,watch['pid'])
    if not alive or created is None or abs((created-datetime.datetime.fromisoformat(watch['creation_utc'])).total_seconds())>1:reason='tracked_process_exited';code=0;break
   if time.monotonic()>=expiry:reason='safety_expiry';code=0;break
   time.sleep(a.poll_seconds)
 except BaseException as error:detail=f'{type(error).__name__}: {error}';reason='error';code=4
 finally:
  cleared=k.SetThreadExecutionState(ES_CONTINUOUS)
  log.write('release.json',{'status':'RELEASED','reason':reason,'detail':detail,'acquired_utc':acquired,'released_utc':utc_now(),'clear_call_returned_hex':hex(cleared),'system_state_after_release':system_execution_state()})
  log.event('released',reason=reason)
 return code

if __name__=='__main__':sys.exit(main())
