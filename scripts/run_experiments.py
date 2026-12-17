"""Resident CPU study execution. Formal runs require a frozen, independently authorized identity."""
import argparse,hashlib,json,math,os,sys,time,subprocess
from pathlib import Path
from datetime import datetime,timezone
from export_weights import verify_export
from persistent_benchmark import BenchmarkClient
from formal_gate import load_freeze
from session_validation import validate_session
from run_policy import AMENDMENT_PATH,LOCK_PATH,resolve_run_policy,inspect_stale_running,check_resume_permit,cooldown_anchor,anchor_provenance,parse_utc,acquire_lock,release_lock,helper_hashes,check_pilot_acceptance
MODE='fp32-storage-fp64-linear-v1';KERNEL='decode-fallback-v2'
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def object_hash(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def append(path,row):
 with Path(path).open('a',encoding='utf8') as f:f.write(json.dumps(row)+'\n');f.flush();os.fsync(f.fileno())
def save(path,obj):Path(path).write_text(json.dumps(obj,indent=2),encoding='utf8')
def rows(path):return [json.loads(s) for s in Path(path).read_text().splitlines() if s.strip()]
def token_hash(ids):return hashlib.sha256(json.dumps(ids,separators=(',',':')).encode()).hexdigest()
def equivalent(records,stage):
 groups={}
 for r in records:groups.setdefault((r['doc_id'],r['session_id'],r['L'],r['O']),[]).append(r)
 for g in groups.values():
  if len({r['token_output_hash'] for r in g})!=1:return False
  if stage=='tile-selection':
   if sorted(r['tile'] for r in g)!=[16,32,64] or any(r['variant']!='B11' for r in g):return False
  elif stage=='mechanism-pilot':
   if sorted(r['variant'] for r in g)!=['A','B00']:return False
  elif sorted(r['variant'] for r in g)!=['B00','B01','B10','B11']:return False
 return bool(groups)
def build_parser():
 # No timeout option by design: the bounded request timeout comes only from the bound acceptance/freeze.
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',choices=['tile-selection','long-pilot','mechanism-pilot','formal'],default='long-pilot');p.add_argument('--phase',choices=['pilot','formal']);p.add_argument('--schedule');p.add_argument('--out',required=True);p.add_argument('--manifest',default='data/manifests/wikitext-v1/manifest.json');p.add_argument('--private-dir',default='data/wikitext-private');p.add_argument('--build-manifest',default='build/kernel-v2/build-manifest.json');p.add_argument('--weights',default='models/smollm2-fp32');p.add_argument('--protocol',default='docs/development-selection-v1.2.md');p.add_argument('--acceptance',required=True);p.add_argument('--freeze');p.add_argument('--tile',type=int,choices=[16,32,64],default=32);p.add_argument('--resume',action='store_true');p.add_argument('--resume-permit');p.add_argument('--orphan-record',help='reviewed orphan observation for a stale RUNNING attempt; the resume permit must bind its sha256');return p
def main():
 p=build_parser();a=p.parse_args()
 if a.phase=='formal':a.stage='formal'
 formal=a.stage=='formal';freeze=None;freeze_hash=None
 if formal:
  if not a.freeze:p.error('formal requires --freeze and independently scoped authorization')
  freeze,freeze_hash=load_freeze(a.freeze,a.acceptance);a.schedule=freeze['schedule']['path'];a.tile=freeze['tile']
  roles={item['role']:item for item in freeze['bound_files']};a.protocol=roles['protocol']['path']
 comparison_stage='mechanism-pilot' if formal and freeze.get('study_kind')=='mechanism' else a.stage
 if not a.schedule:p.error('schedule required')
 build_path=Path(a.build_manifest);build=json.loads(build_path.read_text());exe=build_path.parent/'Release/benchmark_server.exe';exe_hash=digest(exe)
 if build.get('status')!='PASS' or build.get('mode')!=MODE or build.get('executables',{}).get('Release/benchmark_server.exe')!=exe_hash:raise ValueError('build identity mismatch')
 version=json.loads(subprocess.check_output([str(exe.resolve()),'--version'],text=True))
 if version!={'numerical_mode':MODE,'kernel_id':KERNEL}:raise ValueError('binary mode/kernel mismatch')
 verify_export(Path(a.weights));weights=json.loads((Path(a.weights)/'manifest.json').read_text());manifest=json.loads(Path(a.manifest).read_text());schedule=rows(a.schedule)
 if not schedule or len({r['run_id'] for r in schedule})!=len(schedule):raise ValueError('empty/duplicate schedule')
 identity=dict(numerical_mode=MODE,kernel_id=KERNEL,git_commit=build['git_commit'],dirty_diff_hash=build['dirty_diff_sha256'],source_hash=object_hash(build['source_sha256']),exe_hash=exe_hash,build_manifest_hash=digest(build_path),protocol_hash=digest(a.protocol),model_hash=weights['weights_sha256'],model_revision=weights['source_revision'],dataset_revision=manifest['revision'],manifest_hash=digest(a.manifest),tokenizer_hash=object_hash(manifest['tokenizer_sha256']),threads=1,schedule_hash=digest(a.schedule),acceptance_hash=digest(a.acceptance),runner_hash=digest(__file__),analysis_hash=digest('scripts/analyze.py'),client_hash=digest('scripts/persistent_benchmark.py'))
 if a.stage!='tile-selection':identity['tile']=a.tile
 amendment_hash=digest(AMENDMENT_PATH);timeout=resolve_run_policy('formal' if formal else a.stage,acceptance=None if formal else json.loads(Path(a.acceptance).read_text()),freeze=freeze,amendment_hash=amendment_hash)
 identity.update(timeout_seconds=timeout,amendment_hash=amendment_hash,**helper_hashes())
 if formal:
  if any(identity.get(k)!=v for k,v in freeze['identity'].items()):raise ValueError('current identity differs from formal freeze')
  if freeze['kernel_id']!=KERNEL:raise ValueError('frozen kernel mismatch')
 else:
  auth=json.loads(Path(a.acceptance).read_text())
  expected={'stage':a.stage,'schedule_hash':digest(a.schedule),'expected_rows':len(schedule),'build_manifest_hash':digest(build_path),'exe_hash':exe_hash,'kernel_id':KERNEL,'runner_hash':identity['runner_hash'],'client_hash':identity['client_hash'],'run_policy_hash':identity['run_policy_hash'],'session_validation_hash':identity['session_validation_hash'],'timeout_seconds':timeout,'operational_amendment_sha256':amendment_hash}
  check_pilot_acceptance(auth,expected,a.stage,a.tile)
 docs={d['id']:d for d in manifest['formal' if formal else 'development']};inputs={};planned=[]
 for r in schedule:
  if r.get('phase')!=('formal' if formal else 'pilot') or r.get('numerical_mode')!=MODE or r.get('warmup') is not False or r.get('doc_id') not in docs:raise ValueError('schedule scope')
  if type(r['L']) is not int or type(r['O']) is not int or r['L'] not in [32,128,512] or r['O'] not in [32,128]:raise ValueError('shape outside protocol')
  if not formal and r.get('stage')!=a.stage:raise ValueError('stage mismatch')
  tile=r.get('tile',a.tile)
  if tile not in [16,32,64] or (a.stage!='tile-selection' and tile!=a.tile):raise ValueError('tile mismatch')
  d=docs[r['doc_id']]
  if r['doc_hash']!=d['doc_hash']:raise ValueError('document hash mismatch')
  ids=json.loads((Path(a.private_dir)/d['private_file']).read_text())['ids'][:r['L']]
  if len(ids)!=r['L'] or token_hash(ids)!=d['prefix_hashes'][str(r['L'])]:raise ValueError('input prefix changed')
  inputs[r['run_id']]=ids;planned.append({**r,'tile':tile,'token_output_hash':'preflight'})
 if not equivalent(planned,comparison_stage):raise ValueError('incomplete/duplicate planned pairing')
 out=Path(a.out);out.mkdir(parents=True,exist_ok=True);state_path=out/'state.json';state=json.loads(state_path.read_text()) if state_path.exists() else {'identity':identity,'accepted_sessions':{},'attempts':[]}
 if state_path.exists() and not a.resume:raise ValueError('existing run requires explicit --resume')
 if state['identity']!=identity:raise ValueError('resume identity changed')
 orphan=inspect_stale_running(state,out,a.orphan_record)
 if orphan:
  stale=state['attempts'][-1];check_resume_permit(a.resume_permit,identity_hash=object_hash(identity),freeze_hash=freeze_hash,session_id=stale['session_id'],next_attempt=sum(x['session_id']==stale['session_id'] for x in state['attempts'])+1,previous_report_hash=digest(out/stale['attempt_id']/'report.json'),orphan_record_hash=orphan[1])
 elif state.get('attempts') and state['attempts'][-1]['status'] in ['PASS','INVALIDATED'] and state['attempts'][-1].get('invalidation')!='orphan':
  last_report=json.loads((out/state['attempts'][-1]['attempt_id']/'report.json').read_text())
  if state.get('last_process_end_utc')!=last_report.get('session_end_utc'):raise ValueError('resume state end time drift')
 lock_token=acquire_lock(LOCK_PATH,{'stage':a.stage,'out':str(out),'identity_hash':object_hash(identity),'runner_hash':identity['runner_hash']})
 client=None
 try:
  if orphan:
   # Explicit, reviewed invalidation; the stale report bytes stay as bound by the permit, the exit time stays unknown.
   note=out/stale['attempt_id']/'orphan-invalidation.json'
   if note.exists():raise ValueError('orphan invalidation note already exists')
   save(note,{'status':'INVALIDATED','invalidation':'orphan','session_id':stale['session_id'],'attempt_id':stale['attempt_id'],'orphan_record':str(a.orphan_record),'orphan_record_sha256':orphan[1],'observed_absent_utc':orphan[0]['observed_absent_utc'],'actual_process_end_utc':None,'attempt_report_sha256':orphan[0]['attempt_report_sha256'],'analysis_eligible':False,'stitching_allowed':False,'recorded_utc':now()})
   stale.update(status='INVALIDATED',invalidation='orphan',orphan_record=str(a.orphan_record),orphan_record_sha256=orphan[1],observed_absent_utc=orphan[0]['observed_absent_utc'],actual_process_end_utc=None)
  save(out/'build-manifest.json',build);save(out/'report.json',{'status':'RUNNING','identity':identity});save(state_path,state)
  sessions=freeze['sessions'] if formal else list(dict.fromkeys(r['session_id'] for r in schedule))
  for session_index,session_id in enumerate(sessions):
   previous_nominal_end=None
   if session_index:
    previous_nominal_report=json.loads(Path(state['accepted_sessions'][sessions[session_index-1]]).read_text());previous_nominal_end=previous_nominal_report['session_end_utc']
   if session_id in state['accepted_sessions']:
    accepted_report,_=validate_session(state['accepted_sessions'][session_id],[r for r in schedule if r['session_id']==session_id],identity,freeze_hash,a.stage,manifest,600 if formal else 0)
    if accepted_report.get('prev_session_end_utc')!=previous_nominal_end:raise ValueError('previous accepted session link changed')
    continue
   anchor,anchor_source=cooldown_anchor(state)
   if formal and anchor:
    end=parse_utc(anchor,'cooldown anchor').timestamp()
    while time.time()-end<600:
     save(out/'report.json',{'status':'COOLDOWN','identity':identity,'next_session':session_id,'until_utc':datetime.fromtimestamp(end+600,timezone.utc).isoformat()});time.sleep(min(30,600-(time.time()-end)))
   previous_attempts=[x for x in state['attempts'] if x['session_id']==session_id]
   permit_hash=None
   if previous_attempts:
    last_path=out/previous_attempts[-1]['attempt_id']/'report.json'
    permit_hash=check_resume_permit(a.resume_permit,identity_hash=object_hash(identity),freeze_hash=freeze_hash,session_id=session_id,next_attempt=len(previous_attempts)+1,previous_report_hash=digest(last_path),orphan_record_hash=previous_attempts[-1].get('orphan_record_sha256'))
   attempt_id=session_id+'-attempt-'+str(sum(x['session_id']==session_id for x in state['attempts'])+1);attempt=out/attempt_id;attempt.mkdir();raw=attempt/'raw.jsonl';warmraw=attempt/'warmups.jsonl';session_rows=[r for r in schedule if r['session_id']==session_id];started=now();start_wall=time.monotonic();state['attempts'].append({'session_id':session_id,'attempt_id':attempt_id,'status':'RUNNING'});save(state_path,state);save(attempt/'report.json',{'status':'RUNNING','session_id':session_id,'attempt_id':attempt_id,'identity':identity});warmup_total=0.;warmup_wall=0.;completed=[]
   try:
    if digest(exe)!=exe_hash or digest(build_path)!=identity['build_manifest_hash']:raise ValueError('binary/build changed')
    subprocess.run([os.sys.executable,'scripts/doctor.py','--out',str(attempt/'environment.json')],capture_output=True,text=True,check=True,timeout=90)
    environment_id=digest(attempt/'environment.json')
    client=BenchmarkClient(exe.resolve(),Path(a.weights).resolve(),timeout=timeout)
    if any(client.ready.get(k)!=v for k,v in {'numerical_mode':MODE,'kernel_id':KERNEL}.items()):raise ValueError('resident initialization mode')
    def warm(variant,tile,count,ids,label):
     nonlocal warmup_total,warmup_wall
     begin=time.monotonic()
     warm_identity={'warmup':True,'label':label,'session_id':session_id,'attempt_id':attempt_id,'process_id':client.process.pid,'timestamp':now(),'input_prefix_hash':token_hash(ids),'variant':variant,'tile':tile,'L':len(ids),'O':count}
     try:value=client.request(variant,tile,count,ids,True)
     except BaseException as error:
      append(warmraw,{**warm_identity,'status':'failed','error':type(error).__name__,'wall_seconds':time.monotonic()-begin});raise
     warmup_wall+=(time.monotonic()-begin)*1000;warmup_total+=value['request_ms'];value.pop('tokens');append(warmraw,{**value,**warm_identity})
    if a.stage!='tile-selection':
     dev=manifest['development'][0];warm_ids=json.loads((Path(a.private_dir)/dev['private_file']).read_text())['ids']
     for L,O,variant in sorted({(r['L'],r['O'],r['variant']) for r in session_rows}):
      if token_hash(warm_ids[:L])!=dev['prefix_hashes'][str(L)]:raise ValueError('warmup prefix hash mismatch')
      for i in range(2):warm(variant,a.tile,O,warm_ids[:L],f'session-shape-path-{i}')
    for r in session_rows:
     tile=r.get('tile',a.tile);ids=inputs[r['run_id']]
     if a.stage=='tile-selection':
      for i in range(2):warm(r['variant'],tile,r['O'],ids,f'condition-{r["run_id"]}-{i}')
     if digest(exe)!=exe_hash:raise ValueError('binary changed during session')
     record={**r,**identity,'tile':tile,'schema_version':2,'stage':a.stage,'attempt_id':attempt_id,'freeze_sha256':freeze_hash,'process_id':client.process.pid,'environment_id':environment_id,'timestamp':now(),'status':'failed','correctness_status':'NOT_RUN','measurement_design':'resident model; logical reset per request; independent W-path workspaces','warmup_scope':'condition' if a.stage=='tile-selection' else 'session-shape-path'}
     try:
      request_wall_start=time.monotonic();value=client.request(r['variant'],tile,r['O'],ids);tokens=value.pop('tokens');record.update(value,status='ok',correctness_status='PASS',numeric_gate_pass=True,token_equivalence='PENDING',token_output_hash=token_hash(tokens),load_ms=client.ready['load_ms'],warmup_count=2)
     except BaseException as error:
      record['error']=type(error).__name__;record['wall_seconds']=time.monotonic()-request_wall_start;append(raw,record);raise
     append(raw,record);completed.append(record);print(session_id,r['run_id'],'ok',flush=True)
    aligned=equivalent(completed,comparison_stage)
    if not aligned:raise ValueError('within-session token equivalence failed')
    pid=client.process.pid;initialization_ms=client.startup_ms;load_ms=client.ready['load_ms'];client.close();client=None;ended=now();report={'status':'PASS','session_id':session_id,'attempt_id':attempt_id,'freeze_sha256':freeze_hash,'identity':identity,'raw_sha256':digest(raw),'warmups_sha256':digest(warmraw),'warmup_rows':len(rows(warmraw)),'resume_permit_hash':permit_hash,'rows':len(completed),'token_equivalence':True,'session_start_utc':started,'session_end_utc':ended,'process_id':pid,'numerical_mode':MODE,'kernel_id':KERNEL,'prev_session_end_utc':previous_nominal_end,'prev_attempt_end_utc':state.get('last_process_end_utc'),'cooldown_anchor_utc':anchor,'cooldown_anchor_source':anchor_source,'cooldown_anchor_provenance':anchor_provenance(state,anchor_source),'cooldown_seconds':None if not anchor else (parse_utc(started,'session_start_utc')-parse_utc(anchor,'cooldown anchor')).total_seconds(),'timeout_seconds':timeout,'environment_sha256':environment_id,'doctor_sha256':digest('scripts/doctor.py'),'initialization_ms':initialization_ms,'load_ms':load_ms,'warmup_total_ms':warmup_total,'warmup_wall_ms':warmup_wall,'session_wall_seconds':time.monotonic()-start_wall}
    save(attempt/'report.json',report);validate_session(attempt/'report.json',session_rows,identity,freeze_hash,a.stage,manifest,600 if formal else 0);state['accepted_sessions'][session_id]=str(attempt/'report.json');state['attempts'][-1]['status']='PASS';state['last_process_end_utc']=ended;save(state_path,state)
   except BaseException as error:
    if client is not None:client.close(force=True);client=None
    state['attempts'][-1]['status']='INVALIDATED';state['last_process_end_utc']=now();save(state_path,state);save(attempt/'report.json',{'status':'INVALIDATED','session_id':session_id,'attempt_id':attempt_id,'identity':identity,'freeze_sha256':freeze_hash,'error':type(error).__name__,'session_end_utc':state['last_process_end_utc'],'raw_sha256':digest(raw) if raw.exists() else None,'warmups_sha256':digest(warmraw) if warmraw.exists() else None});raise
  accepted_map={s:{'raw':str(Path(path).parent/'raw.jsonl'),'report':path} for s,path in state['accepted_sessions'].items()}
  save(out/'accepted_sessions.json',{'status':'PASS','freeze_sha256':freeze_hash,'accepted_sessions':accepted_map})
  final=[]
  for session_id in sessions:final+=rows(Path(state['accepted_sessions'][session_id]).parent/'raw.jsonl')
  if len(final)!=len(schedule) or len({r['run_id'] for r in final})!=len(final) or not equivalent(final,comparison_stage):raise ValueError('accepted matrix incomplete')
  session_reports=[json.loads(Path(state['accepted_sessions'][s]).read_text()) for s in sessions]
  # This is a derived concatenation; immutable attempt raw files remain authoritative.
  raw_final=out/'raw.jsonl';raw_final.write_text(''.join(json.dumps(r)+'\n' for r in final));report={'status':'PASS','identity':identity,'rows':len(final),'raw_sha256':digest(raw_final),'token_equivalence':True,'freeze_sha256':freeze_hash,'accepted_sessions':state['accepted_sessions'],'initialization_ms':sum(s['initialization_ms'] for s in session_reports),'load_ms':sum(s['load_ms'] for s in session_reports),'warmup_total_ms':sum(s['warmup_total_ms'] for s in session_reports),'session_wall_seconds':sum(s['session_wall_seconds'] for s in session_reports),'raw_role':'derived accepted-attempt concatenation; original per-attempt files append-only','scope':'formal frozen study' if formal else 'development only; not formal evidence'};save(out/'report.json',report)
 except BaseException as error:
  save(out/'report.json',{'status':'NEEDS_RESUME','identity':identity,'freeze_sha256':freeze_hash,'error':type(error).__name__,'accepted_sessions':state['accepted_sessions']});raise
 finally:
  if client is not None:client.close(force=True)
  if not release_lock(LOCK_PATH,lock_token):print('WARNING: run lock no longer carries this process token; left in place for review',file=sys.stderr)
if __name__=='__main__':main()
