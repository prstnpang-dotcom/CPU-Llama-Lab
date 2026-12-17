"""Operational run policy (operational amendment v1.3). No timed code lives here.

Small fail-closed helpers used by the resident runner, session validation, the formal gate and the freeze
generator: the bounded request-timeout policy, cooldown anchors and validation, reviewed orphan records,
resume-permit scope, and an ownership-safe JSON run lock.
"""
import datetime,hashlib,json,math,os,pathlib,uuid

AMENDMENT_PATH='docs/operational-amendment-v1.3.md'
TIMEOUT_POLICY={'main':300,'mechanism':1200}
TIMEOUT_MAX_SECONDS=1200
LOCK_PATH='evidence/PILOT_RUNNING.lock'
LOCK_SCHEMA='cpulab-run-lock-v1'
ORPHAN_SCHEMA='orphan-observation-v1'

def sha(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def object_hash(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
def utc_now():return datetime.datetime.now(datetime.timezone.utc)

def parse_utc(value,field):
 """Parse an ISO-8601 timestamp that carries a timezone; anything else is a ValueError."""
 if not isinstance(value,str) or not value:raise ValueError(f'{field} must be a non-empty ISO-8601 timestamp string')
 try:parsed=datetime.datetime.fromisoformat(value.replace('Z','+00:00'))
 except ValueError:raise ValueError(f'{field} is not a valid ISO-8601 timestamp: {value!r}') from None
 if parsed.tzinfo is None:raise ValueError(f'{field} has no timezone: {value!r}')
 return parsed

def finite_number(value,field):
 if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):raise ValueError(f'{field} must be a finite number, got {value!r}')
 return value

# ---- request timeout policy -------------------------------------------------------------------------
def study_kind_for(stage,freeze=None):
 """Timeout policy class: E2/mechanism work uses 'mechanism'; every other stage uses 'main'."""
 if stage=='formal':
  if not isinstance(freeze,dict) or freeze.get('study_kind') not in ('main','mechanism'):raise ValueError('formal timeout policy requires a freeze with study_kind main or mechanism')
  return freeze['study_kind']
 if stage in ('tile-selection','long-pilot'):return 'main'
 if stage=='mechanism-pilot':return 'mechanism'
 raise ValueError(f'unknown stage for timeout policy: {stage!r}')

def validate_timeout(value,kind):
 """Accept exactly the registered bounded timeout for this policy class; no free choice, no override."""
 if kind not in TIMEOUT_POLICY:raise ValueError(f'unknown timeout policy class: {kind!r}')
 finite_number(value,'timeout_seconds')
 if value<=0 or value>TIMEOUT_MAX_SECONDS:raise ValueError(f'timeout_seconds {value!r} outside (0, {TIMEOUT_MAX_SECONDS}]')
 if value!=TIMEOUT_POLICY[kind]:raise ValueError(f'timeout_seconds {value!r} differs from the registered {kind} policy {TIMEOUT_POLICY[kind]}')
 return TIMEOUT_POLICY[kind]

def resolve_run_policy(stage,acceptance=None,freeze=None,amendment_hash=None):
 """Timeout for this run, read only from the bound authorization (pilot acceptance or formal freeze).

 Pilot acceptances must also bind the operational amendment hash; a formal freeze binds it through its
 identity and bound files, which formal_gate.load_freeze checks.
 """
 if not isinstance(amendment_hash,str) or len(amendment_hash)!=64:raise ValueError('operational amendment hash unavailable')
 if stage=='formal':
  return validate_timeout(freeze.get('timeout_seconds') if isinstance(freeze,dict) else None,study_kind_for('formal',freeze))
 if not isinstance(acceptance,dict):raise ValueError('pilot acceptance required for timeout policy')
 if acceptance.get('operational_amendment_sha256')!=amendment_hash:raise ValueError('pilot acceptance does not bind the current operational amendment')
 return validate_timeout(acceptance.get('timeout_seconds'),study_kind_for(stage))

def helper_hashes():
 """Hashes of the imported policy/validation helpers. They enter pilot identity and exact acceptance scope so a
 post-review helper change is rejected before execution (runner_hash/client_hash alone do not cover them)."""
 import session_validation
 return {'run_policy_hash':sha(__file__),'session_validation_hash':sha(session_validation.__file__)}

PILOT_SCOPE_KEYS=('stage','schedule_hash','expected_rows','build_manifest_hash','exe_hash','kernel_id','runner_hash','client_hash','run_policy_hash','session_validation_hash','timeout_seconds','operational_amendment_sha256')
def check_pilot_acceptance(auth,expected,stage,tile):
 """Exact scope of an independently issued pilot acceptance; every key in PILOT_SCOPE_KEYS must be bound."""
 if not isinstance(auth,dict) or auth.get('status')!='PASS' or auth.get('pilot_allowed') is not True:raise ValueError('missing independent pilot authorization')
 if set(expected)!=set(PILOT_SCOPE_KEYS):raise ValueError('internal: pilot scope keys incomplete')
 bad=[k for k in PILOT_SCOPE_KEYS if auth.get(k)!=expected[k] or type(auth.get(k)) is bool]
 if bad:raise ValueError('pilot acceptance scope mismatch: '+','.join(bad))
 if stage=='tile-selection':
  if auth.get('allowed_tiles')!=[16,32,64]:raise ValueError('tile-selection scope')
 elif type(auth.get('allowed_tile')) is not int or auth.get('allowed_tile')!=tile:raise ValueError('selected tile scope')

# ---- cooldown -----------------------------------------------------------------------------------------
def cooldown_anchor(state):
 """Latest of the last known process end and every reviewed orphan observed-absent time.

 An observed-absent time is never earlier than the unknown real exit, so cooling measured from it is
 conservative. Returns (iso_string or None, source label).
 """
 candidates=[]
 if state.get('last_process_end_utc') is not None:candidates.append((parse_utc(state['last_process_end_utc'],'last_process_end_utc'),state['last_process_end_utc'],'last_process_end_utc'))
 for attempt in state.get('attempts',[]):
  if attempt.get('invalidation')=='orphan':candidates.append((parse_utc(attempt.get('observed_absent_utc'),'orphan observed_absent_utc'),attempt['observed_absent_utc'],'orphan_observed_absent:'+attempt['attempt_id']))
 if not candidates:return None,None
 _,text,source=max(candidates,key=lambda item:item[0])
 return text,source

def seconds_until_cooled(anchor,minimum,now=None):
 if anchor is None:return 0.
 elapsed=((now or utc_now())-parse_utc(anchor,'cooldown anchor')).total_seconds()
 return max(0.,minimum-elapsed)

def anchor_provenance(state,source):
 """Provenance block written into a v1.3 session report when cooling is anchored on a reviewed orphan observation."""
 if not isinstance(source,str) or not source.startswith('orphan_observed_absent:'):return None
 attempt_id=source.split(':',1)[1];attempt=next((x for x in state.get('attempts',[]) if x.get('attempt_id')==attempt_id and x.get('invalidation')=='orphan'),None)
 if attempt is None:raise ValueError('cooldown anchor names an orphan attempt that is not in state')
 return {'attempt_id':attempt_id,'orphan_record':attempt.get('orphan_record'),'orphan_record_sha256':attempt.get('orphan_record_sha256'),'observed_absent_utc':attempt.get('observed_absent_utc'),'actual_process_end_utc':None}

def attempt_number(attempt_id):
 text=str(attempt_id or '');head,sep,tail=text.rpartition('-attempt-')
 if not sep or not tail.isdigit() or int(tail)<1:raise ValueError(f'attempt_id without -attempt-N suffix: {text!r}')
 return int(tail)

def verify_orphan_provenance(provenance,anchor,source,attempt_id,out_dir=None):
 """The anchor must equal a reviewed orphan observation whose record bytes are still the reviewed ones."""
 if not isinstance(provenance,dict):raise ValueError('orphan-anchored cooldown lacks cooldown_anchor_provenance')
 orphan_attempt=provenance.get('attempt_id')
 if source!='orphan_observed_absent:'+str(orphan_attempt) or orphan_attempt==attempt_id:raise ValueError('orphan provenance attempt does not match the anchor source')
 if provenance.get('observed_absent_utc')!=anchor:raise ValueError('orphan provenance time differs from the cooldown anchor')
 if 'actual_process_end_utc' not in provenance or provenance['actual_process_end_utc'] is not None:raise ValueError('orphan provenance must keep actual_process_end_utc null')
 path=pathlib.Path(str(provenance.get('orphan_record') or ''))
 if not provenance.get('orphan_record') or not path.is_file():raise ValueError('orphan record named by provenance is missing')
 if sha(path)!=provenance.get('orphan_record_sha256'):raise ValueError('orphan record bytes differ from the bound sha256')
 record=json.loads(path.read_text(encoding='utf8'))
 if record.get('schema')!=ORPHAN_SCHEMA or record.get('status')!='ORPHAN_OBSERVED' or record.get('attempt_id')!=orphan_attempt or record.get('observed_absent_utc')!=anchor or record.get('actual_process_end_utc',0) is not None:raise ValueError('orphan record content does not support the cooldown anchor')
 if out_dir is not None and pathlib.Path(str(record.get('out',''))).resolve()!=pathlib.Path(out_dir).resolve():raise ValueError('orphan record belongs to a different output directory')

def validate_report_cooldown(report,started,min_cooldown,out_dir=None):
 """Cooldown acceptance for one session report.

 Every known preceding end (previous accepted nominal session, last known process end) bounds the anchor from
 below; an absent anchor is accepted only for a first attempt with no known preceding end. An anchor later than
 every known end must be a reviewed orphan observation whose record hash is bound in the report.
 """
 known=[parse_utc(report[k],k) for k in ('prev_session_end_utc','prev_attempt_end_utc') if report.get(k) is not None]
 known_max=max(known) if known else None
 declared=report.get('cooldown_seconds')
 if 'cooldown_anchor_utc' not in report:
  # Legacy (pre-v1.3) report: cooling was measured from the previous attempt end.
  legacy=report.get('prev_attempt_end_utc',report.get('prev_session_end_utc'))
  if known_max is not None and (legacy is None or parse_utc(legacy,'legacy cooldown reference')<known_max):raise ValueError('legacy cooldown reference is absent or precedes a known preceding end')
  return check_cooldown(started,legacy,declared,min_cooldown) if legacy is not None else None
 anchor=report['cooldown_anchor_utc'];source=report.get('cooldown_anchor_source');number=attempt_number(report.get('attempt_id'))
 if anchor is None:
  if known_max is not None:raise ValueError('cooldown anchor is null although a preceding end is known')
  if number>1:raise ValueError('retry attempt has no cooldown anchor; its predecessor ended or vanished')
  if source is not None or report.get('cooldown_anchor_provenance') is not None:raise ValueError('null cooldown anchor with a source or provenance')
  return check_cooldown(started,None,declared,min_cooldown)
 anchor_time=parse_utc(anchor,'cooldown_anchor_utc')
 if known_max is not None and anchor_time<known_max:raise ValueError('cooldown anchor precedes a known preceding end')
 if source=='last_process_end_utc':
  if report.get('prev_attempt_end_utc')!=anchor:raise ValueError('cooldown anchor source last_process_end_utc does not equal prev_attempt_end_utc')
  if report.get('cooldown_anchor_provenance') is not None:raise ValueError('process-end anchor must not carry orphan provenance')
 elif isinstance(source,str) and source.startswith('orphan_observed_absent:'):
  verify_orphan_provenance(report.get('cooldown_anchor_provenance'),anchor,source,report.get('attempt_id'),out_dir)
 else:raise ValueError(f'unknown cooldown anchor source: {source!r}')
 return check_cooldown(started,anchor,declared,min_cooldown)

def check_cooldown(started,anchor,declared,min_cooldown):
 """Validate a session report's declared cooldown against its start time and anchor."""
 if anchor is None:
  if declared is not None:raise ValueError('cooldown_seconds present without a cooldown anchor')
  return None
 anchor_time=parse_utc(anchor,'cooldown anchor')
 if declared is None:raise ValueError('cooldown_seconds is null although a cooldown anchor exists')
 finite_number(declared,'cooldown_seconds')
 actual=(started-anchor_time).total_seconds()
 if abs(actual-declared)>1e-6:raise ValueError('cooldown_seconds does not match the recorded timestamps')
 if actual<min_cooldown:raise ValueError(f'insufficient cooldown: {actual:.3f}s < {min_cooldown}s')
 return actual

# ---- stale RUNNING attempts and reviewed orphan records ----------------------------------------------
def inspect_stale_running(state,out,orphan_record_path):
 """Fail closed on a RUNNING attempt left by a vanished process.

 Returns None when there is no stale attempt, else (record, record_sha256) for the last attempt. The
 runner never infers an exit: a reviewed orphan observation record is required, and the resume permit
 must bind that record's hash. The attempt's own report bytes are bound by hash and left unchanged.
 """
 running=[x for x in state.get('attempts',[]) if x.get('status')=='RUNNING']
 if not running:
  if orphan_record_path:raise ValueError('--orphan-record supplied but no RUNNING attempt exists')
  return None
 if len(running)!=1 or running[0] is not state['attempts'][-1]:raise ValueError('inconsistent RUNNING attempts in state')
 attempt=running[0]
 if not orphan_record_path:raise ValueError(f"stale RUNNING attempt {attempt.get('attempt_id')}: a reviewed --orphan-record and a --resume-permit binding it are required; the runner never infers an exit or reuses rows")
 record=json.loads(pathlib.Path(orphan_record_path).read_text(encoding='utf8'))
 report_path=pathlib.Path(out)/attempt['attempt_id']/'report.json'
 expected={'schema':ORPHAN_SCHEMA,'status':'ORPHAN_OBSERVED','session_id':attempt.get('session_id'),'attempt_id':attempt.get('attempt_id'),'attempt_report_sha256':sha(report_path)}
 bad=[k for k,v in expected.items() if record.get(k)!=v]
 if bad:raise ValueError('orphan record does not match the stale attempt: '+','.join(bad))
 if pathlib.Path(str(record.get('out',''))).resolve()!=pathlib.Path(out).resolve():raise ValueError('orphan record names a different output directory')
 if 'actual_process_end_utc' not in record or record['actual_process_end_utc'] is not None:raise ValueError('orphan record must state actual_process_end_utc as null (unknown)')
 observed=parse_utc(record.get('observed_absent_utc'),'observed_absent_utc')
 if observed>utc_now()+datetime.timedelta(minutes=5):raise ValueError('observed_absent_utc lies in the future')
 pids=record.get('absent_pids')
 if not isinstance(pids,list) or not pids or any(type(p) is not int or p<=0 for p in pids):raise ValueError('orphan record needs a non-empty absent_pids list of positive integers')
 if not isinstance(record.get('observer'),str) or not record['observer'].strip():raise ValueError('orphan record needs an observer')
 return record,sha(orphan_record_path)

def check_resume_permit(permit_path,*,identity_hash,freeze_hash,session_id,next_attempt,previous_report_hash,orphan_record_hash=None):
 """Scope check for a whole-session retry. Returns the permit sha256."""
 if not permit_path:raise ValueError('retry of interrupted/invalidated session requires independent --resume-permit')
 permit=json.loads(pathlib.Path(permit_path).read_text(encoding='utf8'))
 required={'status':'PASS','resume_allowed':True,'identity_hash':identity_hash,'freeze_sha256':freeze_hash,'session_id':session_id,'next_attempt':next_attempt,'previous_attempt_report_hash':previous_report_hash,'orphan_record_sha256':orphan_record_hash}
 bad=[k for k,v in required.items() if permit.get(k)!=v]
 if type(permit.get('next_attempt')) is not int or type(permit.get('resume_allowed')) is not bool:bad.append('types')
 if bad:raise ValueError('resume permit scope mismatch: '+','.join(sorted(set(bad))))
 return sha(permit_path)

# ---- ownership-safe JSON run lock ---------------------------------------------------------------------
def process_creation_utc():
 """Creation time of the current process (Windows GetProcessTimes); None where unavailable."""
 try:
  import ctypes
  from ctypes import wintypes
  creation,exit_,kernel,user=(wintypes.FILETIME() for _ in range(4))
  k32=ctypes.WinDLL('kernel32',use_last_error=True);k32.GetCurrentProcess.restype=wintypes.HANDLE;k32.GetCurrentProcess.argtypes=[]
  k32.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4;k32.GetProcessTimes.restype=wintypes.BOOL
  if not k32.GetProcessTimes(k32.GetCurrentProcess(),ctypes.byref(creation),ctypes.byref(exit_),ctypes.byref(kernel),ctypes.byref(user)):return None
  ticks=(creation.dwHighDateTime<<32)|creation.dwLowDateTime
  return (datetime.datetime(1601,1,1,tzinfo=datetime.timezone.utc)+datetime.timedelta(microseconds=ticks//10)).isoformat()
 except Exception:return None

def describe_lock(path):
 try:text=pathlib.Path(path).read_text(encoding='utf8')
 except OSError as error:return f'unreadable lock ({type(error).__name__})'
 try:body=json.loads(text)
 except ValueError:body=None
 if isinstance(body,dict) and body.get('schema')==LOCK_SCHEMA:
  return f"JSON lock held by pid {body.get('pid')} (process created {body.get('process_creation_utc')}) for {body.get('stage')} -> {body.get('out')} since {body.get('acquired_utc')}"
 return f'legacy/unrecognized lock content {text[:64]!r}; only a reviewed manual removal may clear it'

def acquire_lock(path,info):
 """Create the lock exclusively. An existing lock is never removed or taken over here."""
 path=pathlib.Path(path);path.parent.mkdir(parents=True,exist_ok=True);token=uuid.uuid4().hex
 body={'schema':LOCK_SCHEMA,'token':token,'pid':os.getpid(),'process_creation_utc':process_creation_utc(),'acquired_utc':utc_now().isoformat(),**info}
 try:fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
 except FileExistsError:raise ValueError('run lock exists: '+describe_lock(path)+'. Refusing to run; never delete a lock without verifying its owner is gone and recording a review.') from None
 try:
  with os.fdopen(fd,'w',encoding='utf8') as handle:handle.write(json.dumps(body,indent=2));handle.flush();os.fsync(handle.fileno())
 except BaseException:
  path.unlink(missing_ok=True);raise
 return token

def release_lock(path,token):
 """Remove the lock only if it still carries this owner's token. Returns True when removed."""
 path=pathlib.Path(path)
 try:body=json.loads(path.read_text(encoding='utf8'))
 except (OSError,ValueError):return False
 if not isinstance(body,dict) or body.get('schema')!=LOCK_SCHEMA or body.get('token')!=token:return False
 path.unlink();return True
