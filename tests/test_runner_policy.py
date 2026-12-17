"""Synthetic and fake-process tests for operational amendment v1.3 runner policy. No inference runs."""
import ast,datetime,hashlib,json,math,os,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import run_policy as rp
from session_validation import validate_session,sha

UTC=datetime.timezone.utc
def iso(text):return datetime.datetime.fromisoformat(text).astimezone(UTC)
HASH='a'*64

class TimeoutPolicy(unittest.TestCase):
 def test_registered_values_only(self):
  self.assertEqual(rp.validate_timeout(300,'main'),300);self.assertEqual(rp.validate_timeout(1200,'mechanism'),1200);self.assertEqual(rp.validate_timeout(1200.0,'mechanism'),1200)
  for value,kind in [(True,'main'),('300','main'),(None,'main'),(math.nan,'mechanism'),(math.inf,'mechanism'),(0,'main'),(-1,'main'),(1201,'mechanism'),(1200,'main'),(300,'mechanism'),(600,'mechanism'),(300,'other')]:
   with self.subTest(value=value,kind=kind),self.assertRaises(ValueError):rp.validate_timeout(value,kind)
 def test_stage_classes(self):
  self.assertEqual(rp.study_kind_for('mechanism-pilot'),'mechanism');self.assertEqual(rp.study_kind_for('long-pilot'),'main');self.assertEqual(rp.study_kind_for('tile-selection'),'main')
  self.assertEqual(rp.study_kind_for('formal',{'study_kind':'mechanism'}),'mechanism');self.assertEqual(rp.study_kind_for('formal',{'study_kind':'main'}),'main')
  for stage,freeze in [('formal',None),('formal',{'study_kind':'x'}),('unknown',None)]:
   with self.subTest(stage=stage),self.assertRaises(ValueError):rp.study_kind_for(stage,freeze)
 def test_binding_from_acceptance_or_freeze(self):
  good={'timeout_seconds':1200,'operational_amendment_sha256':HASH}
  self.assertEqual(rp.resolve_run_policy('mechanism-pilot',acceptance=good,amendment_hash=HASH),1200)
  self.assertEqual(rp.resolve_run_policy('long-pilot',acceptance={**good,'timeout_seconds':300},amendment_hash=HASH),300)
  bad=[('mechanism-pilot',{'timeout_seconds':1200}),('mechanism-pilot',{**good,'operational_amendment_sha256':'b'*64}),('mechanism-pilot',{'operational_amendment_sha256':HASH}),('mechanism-pilot',{**good,'timeout_seconds':300}),('long-pilot',good),('long-pilot',{**good,'timeout_seconds':float('nan')})]
  for stage,acceptance in bad:
   with self.subTest(stage=stage,acceptance=acceptance),self.assertRaises(ValueError):rp.resolve_run_policy(stage,acceptance=acceptance,amendment_hash=HASH)
  self.assertEqual(rp.resolve_run_policy('formal',freeze={'study_kind':'mechanism','timeout_seconds':1200},amendment_hash=HASH),1200)
  for freeze in [{'study_kind':'main','timeout_seconds':1200},{'study_kind':'mechanism'},None]:
   with self.subTest(freeze=freeze),self.assertRaises(ValueError):rp.resolve_run_policy('formal',freeze=freeze,amendment_hash=HASH)
  with self.assertRaises(ValueError):rp.resolve_run_policy('mechanism-pilot',acceptance=good,amendment_hash=None)
 def test_runner_cli_cannot_override_and_uses_bound_timeout(self):
  import run_experiments
  parser=run_experiments.build_parser()
  self.assertFalse([s for action in parser._actions for s in action.option_strings if 'timeout' in s])
  with open(os.devnull,'w') as sink:
   stderr=sys.stderr;sys.stderr=sink
   try:
    with self.assertRaises(SystemExit):parser.parse_args(['--out','x','--acceptance','y','--timeout','5'])
   finally:sys.stderr=stderr
  tree=ast.parse((ROOT/'scripts/run_experiments.py').read_text(encoding='utf8'));calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call)]
  client=[n for n in calls if getattr(n.func,'id',None)=='BenchmarkClient'];self.assertEqual(len(client),1)
  kw={k.arg:k.value for k in client[0].keywords};self.assertIsInstance(kw['timeout'],ast.Name);self.assertEqual(kw['timeout'].id,'timeout')
  self.assertTrue(any(getattr(n.func,'id',None)=='resolve_run_policy' for n in calls))
  memory=ast.parse((ROOT/'scripts/measure_memory.py').read_text(encoding='utf8'))
  mclient=[n for n in ast.walk(memory) if isinstance(n,ast.Call) and getattr(n.func,'id',None)=='BenchmarkClient'];self.assertTrue(mclient and all(any(k.arg=='timeout' and isinstance(k.value,ast.Name) for k in c.keywords) for c in mclient))

class StaleRunning(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.out=pathlib.Path(self.tmp.name)/'out';att=self.out/'s-attempt-1';att.mkdir(parents=True)
  (att/'report.json').write_text(json.dumps({'status':'RUNNING','session_id':'s','attempt_id':'s-attempt-1'}))
  self.state={'identity':{},'accepted_sessions':{},'attempts':[{'session_id':'s','attempt_id':'s-attempt-1','status':'RUNNING'}]}
  self.record={'schema':'orphan-observation-v1','status':'ORPHAN_OBSERVED','out':str(self.out),'session_id':'s','attempt_id':'s-attempt-1','attempt_report_sha256':sha(att/'report.json'),'observed_absent_utc':'2026-12-03T21:32:10.4650855Z','actual_process_end_utc':None,'absent_pids':[17940,57080],'observer':'test'}
 def tearDown(self):self.tmp.cleanup()
 def write(self,record):
  p=pathlib.Path(self.tmp.name)/'orphan.json';p.write_text(json.dumps(record));return p
 def test_running_without_record_is_rejected(self):
  with self.assertRaisesRegex(ValueError,'stale RUNNING'):rp.inspect_stale_running(self.state,self.out,None)
 def test_valid_record(self):
  p=self.write(self.record);record,digest=rp.inspect_stale_running(self.state,self.out,p);self.assertEqual(digest,sha(p));self.assertIsNone(record['actual_process_end_utc'])
 def test_invalid_records(self):
  mutations={'report_hash':{'attempt_report_sha256':'0'*64},'end_known':{'actual_process_end_utc':'2026-12-03T20:35:08Z'},'future':{'observed_absent_utc':'2999-01-01T00:00:00Z'},'naive_time':{'observed_absent_utc':'2026-12-03T21:32:10'},'bad_time':{'observed_absent_utc':None},'other_out':{'out':str(self.out)+'-other'},'no_pids':{'absent_pids':[]},'bool_pid':{'absent_pids':[True]},'attempt':{'attempt_id':'s-attempt-2'},'status':{'status':'PASS'},'observer':{'observer':' '}}
  for name,change in mutations.items():
   with self.subTest(name=name),self.assertRaises(ValueError):rp.inspect_stale_running(self.state,self.out,self.write({**self.record,**change}))
  missing={k:v for k,v in self.record.items() if k!='actual_process_end_utc'}
  with self.assertRaises(ValueError):rp.inspect_stale_running(self.state,self.out,self.write(missing))
 def test_record_without_running_and_inconsistent_states(self):
  done={**self.state,'attempts':[{'session_id':'s','attempt_id':'s-attempt-1','status':'INVALIDATED'}]}
  self.assertIsNone(rp.inspect_stale_running(done,self.out,None))
  with self.assertRaises(ValueError):rp.inspect_stale_running(done,self.out,self.write(self.record))
  two={**self.state,'attempts':self.state['attempts']+[{'session_id':'t','attempt_id':'t-attempt-1','status':'RUNNING'}]}
  with self.assertRaises(ValueError):rp.inspect_stale_running(two,self.out,self.write(self.record))

class ResumePermit(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.args=dict(identity_hash='i'*64,freeze_hash=None,session_id='s',next_attempt=2,previous_report_hash='p'*64,orphan_record_hash='o'*64)
  self.permit={'status':'PASS','resume_allowed':True,'identity_hash':'i'*64,'freeze_sha256':None,'session_id':'s','next_attempt':2,'previous_attempt_report_hash':'p'*64,'orphan_record_sha256':'o'*64}
 def tearDown(self):self.tmp.cleanup()
 def path(self,permit):
  p=pathlib.Path(self.tmp.name)/'permit.json';p.write_text(json.dumps(permit));return p
 def test_valid_whole_session_retry(self):
  p=self.path(self.permit);self.assertEqual(rp.check_resume_permit(p,**self.args),sha(p))
 def test_scope_mismatches(self):
  with self.assertRaises(ValueError):rp.check_resume_permit(None,**self.args)
  for key,value in [('status','FAIL'),('resume_allowed',False),('identity_hash','x'),('freeze_sha256','f'),('session_id','t'),('next_attempt',3),('next_attempt','2'),('previous_attempt_report_hash','q'*64),('orphan_record_sha256',None)]:
   with self.subTest(key=key),self.assertRaises(ValueError):rp.check_resume_permit(self.path({**self.permit,key:value}),**self.args)
  ordinary={**self.args,'orphan_record_hash':None}
  with self.assertRaises(ValueError):rp.check_resume_permit(self.path(self.permit),**ordinary)
  plain={k:v for k,v in self.permit.items() if k!='orphan_record_sha256'};rp.check_resume_permit(self.path(plain),**ordinary)
  with self.assertRaises(ValueError):rp.check_resume_permit(self.path({**plain,'next_attempt':True}),**{**ordinary,'next_attempt':1})

class CooldownAnchor(unittest.TestCase):
 def test_orphan_observation_extends_anchor(self):
  state={'last_process_end_utc':'2026-12-04T10:00:00+00:00','attempts':[{'attempt_id':'x','invalidation':'orphan','observed_absent_utc':'2026-12-04T10:30:00Z'}]}
  anchor,source=rp.cooldown_anchor(state);self.assertEqual(anchor,'2026-12-04T10:30:00Z');self.assertTrue(source.startswith('orphan_observed_absent'))
  early={**state,'attempts':[{'attempt_id':'x','invalidation':'orphan','observed_absent_utc':'2026-12-04T09:00:00Z'}]}
  self.assertEqual(rp.cooldown_anchor(early),('2026-12-04T10:00:00+00:00','last_process_end_utc'))
  self.assertEqual(rp.cooldown_anchor({'attempts':[]}),(None,None))
  self.assertAlmostEqual(rp.seconds_until_cooled(anchor,600,iso('2026-12-04T10:35:00+00:00')),300)
  self.assertEqual(rp.seconds_until_cooled(anchor,600,iso('2026-12-04T10:41:00+00:00')),0)
  with self.assertRaises(ValueError):rp.cooldown_anchor({'attempts':[{'attempt_id':'x','invalidation':'orphan','observed_absent_utc':None}]})
 def test_anchor_provenance_from_state(self):
  state={'last_process_end_utc':'2026-12-04T10:00:00+00:00','attempts':[{'attempt_id':'s-attempt-1','invalidation':'orphan','orphan_record':'rec.json','orphan_record_sha256':'h'*64,'observed_absent_utc':'2026-12-04T10:30:00Z'}]}
  self.assertEqual(rp.anchor_provenance(state,'orphan_observed_absent:s-attempt-1'),{'attempt_id':'s-attempt-1','orphan_record':'rec.json','orphan_record_sha256':'h'*64,'observed_absent_utc':'2026-12-04T10:30:00Z','actual_process_end_utc':None})
  self.assertIsNone(rp.anchor_provenance(state,'last_process_end_utc'));self.assertIsNone(rp.anchor_provenance(state,None))
  with self.assertRaises(ValueError):rp.anchor_provenance(state,'orphan_observed_absent:s-attempt-9')
  self.assertEqual(rp.attempt_number('session-1-attempt-12'),12)
  for bad in (None,'session-1','session-1-attempt-0','session-1-attempt-x'):
   with self.subTest(bad=bad),self.assertRaises(ValueError):rp.attempt_number(bad)
 def test_check_cooldown(self):
  anchor='2026-12-04T10:30:00Z'
  self.assertAlmostEqual(rp.check_cooldown(iso('2026-12-04T10:40:00+00:00'),anchor,600.0,600),600)
  with self.assertRaises(ValueError):rp.check_cooldown(iso('2026-12-04T10:39:59+00:00'),anchor,599.0,600)
  with self.assertRaises(ValueError):rp.check_cooldown(iso('2026-12-04T10:40:00+00:00'),anchor,700.0,600)
  for declared in [None,'600',math.nan,math.inf,True]:
   with self.subTest(declared=declared),self.assertRaises(ValueError):rp.check_cooldown(iso('2026-12-04T10:40:00+00:00'),anchor,declared,600)
  self.assertIsNone(rp.check_cooldown(iso('2026-12-04T10:40:00+00:00'),None,None,600))
  with self.assertRaises(ValueError):rp.check_cooldown(iso('2026-12-04T10:40:00+00:00'),None,5.0,600)

def session_fixture(root,report_extra,session='session-2',attempt='session-2-attempt-2'):
 """One complete synthetic session; files live in <root>/out/<attempt>/ so the output directory is <root>/out."""
 folder=root/'out'/attempt;folder.mkdir(parents=True)
 identity={'numerical_mode':'fp32-storage-fp64-linear-v1','kernel_id':'decode-fallback-v2','tile':32};manifest={'development':[{'id':'dev','prefix_hashes':{'32':'abc'}}]};schedule=[];data=[];warm=[]
 for i,v in enumerate(['B00','B10','B01','B11']):
  condition={'run_id':str(i),'session_id':session,'doc_id':'doc','L':32,'O':32,'variant':v,'tile':32};schedule.append(condition)
  runtime={**condition,**identity,'attempt_id':attempt,'process_id':1,'timestamp':'2026-12-04T11:00:10+00:00','status':'ok','generated_count':32,'decode_calls':31,'recompute_calls':0,'prefill_ms':1.,'decode_ms':2.,'request_ms':3.,'token_output_hash':'a'*64,'correctness_status':'PASS','kind':'R'};data.append(runtime)
  for _ in range(2):warm.append({**runtime,'kind':'W','warmup':True,'input_prefix_hash':'abc'})
 previous='NONE'
 for i,r in enumerate(warm+data):r['request_index']=i+1;r['previous_variant']=previous;previous=r['variant']
 for name,rows in [('raw.jsonl',data),('warmups.jsonl',warm)]:(folder/name).write_text(''.join(json.dumps(x)+'\n' for x in rows))
 report={'status':'PASS','identity':identity,'freeze_sha256':'freeze','session_id':session,'attempt_id':attempt,'process_id':1,'rows':4,'warmup_rows':8,'token_equivalence':True,'session_start_utc':'2026-12-04T11:00:00+00:00','session_end_utc':'2026-12-04T11:01:00+00:00','raw_sha256':sha(folder/'raw.jsonl'),'warmups_sha256':sha(folder/'warmups.jsonl'),**report_extra}
 (folder/'report.json').write_text(json.dumps(report));return folder/'report.json',schedule,identity,manifest

CODEX_COUNTEREXAMPLES=ROOT/'evidence/verification/operational-v1.3-codex-partial-review/adversarial-cooldown.json'
class SessionCooldown(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name);self.count=0
 def tearDown(self):self.tmp.cleanup()
 def run_case(self,extra,session='session-2',attempt='session-2-attempt-2'):
  self.count+=1;root=self.root/str(self.count);root.mkdir(exist_ok=True)
  report,schedule,identity,manifest=session_fixture(root,extra,session,attempt)
  return validate_session(report,schedule,identity,'freeze','formal',manifest,600)
 def orphan(self,observed,attempt_id='session-2-attempt-1',out=None,**override):
  """Write a reviewed orphan record for <root>/<next case>/out and return report fields anchored on it."""
  root=self.root/str(self.count+1);root.mkdir(exist_ok=True);path=root/'orphan.json'
  record={'schema':'orphan-observation-v1','status':'ORPHAN_OBSERVED','out':str(out or root/'out'),'session_id':attempt_id.rsplit('-attempt-',1)[0],'attempt_id':attempt_id,'attempt_report_sha256':'r'*64,'observed_absent_utc':observed,'actual_process_end_utc':None,'absent_pids':[4242],'observer':'test',**override}
  path.write_text(json.dumps(record))
  return {'cooldown_anchor_utc':observed,'cooldown_anchor_source':'orphan_observed_absent:'+attempt_id,'cooldown_anchor_provenance':{'attempt_id':attempt_id,'orphan_record':str(path),'orphan_record_sha256':sha(path),'observed_absent_utc':observed,'actual_process_end_utc':None}}
 def test_codex_counterexamples_now_rejected(self):
  if not CODEX_COUNTEREXAMPLES.exists():self.skipTest('Codex counterexample evidence unavailable')
  cases=json.loads(CODEX_COUNTEREXAMPLES.read_text(encoding='utf8'))['cases'];self.assertEqual(len(cases),2)
  for case in cases:
   with self.subTest(name=case['name']),self.assertRaisesRegex(ValueError,'precedes|null although'):self.run_case(case['extra'])
 def test_known_preceding_end_bounds_the_anchor(self):
  end='2026-12-04T10:00:00Z'
  self.run_case({'prev_session_end_utc':end,'prev_attempt_end_utc':end,'cooldown_anchor_utc':end,'cooldown_anchor_source':'last_process_end_utc','cooldown_anchor_provenance':None,'cooldown_seconds':3600.0})
  rejected={'null_with_session_end':{'prev_session_end_utc':end,'cooldown_anchor_utc':None,'cooldown_seconds':None},
   'null_with_attempt_end':{'prev_attempt_end_utc':end,'cooldown_anchor_utc':None,'cooldown_seconds':None},
   'older_than_session_end':{'prev_session_end_utc':end,'prev_attempt_end_utc':'2026-12-04T09:00:00Z','cooldown_anchor_utc':'2026-12-04T09:00:00Z','cooldown_anchor_source':'last_process_end_utc','cooldown_seconds':7200.0},
   'later_but_process_source':{'prev_attempt_end_utc':end,'cooldown_anchor_utc':'2026-12-04T10:10:00Z','cooldown_anchor_source':'last_process_end_utc','cooldown_seconds':3000.0},
   'unknown_source':{'prev_attempt_end_utc':end,'cooldown_anchor_utc':end,'cooldown_anchor_source':'manual','cooldown_seconds':3600.0},
   'missing_source':{'prev_attempt_end_utc':end,'cooldown_anchor_utc':end,'cooldown_seconds':3600.0},
   'process_source_with_provenance':{'prev_attempt_end_utc':end,'cooldown_anchor_utc':end,'cooldown_anchor_source':'last_process_end_utc','cooldown_anchor_provenance':{'attempt_id':'x'},'cooldown_seconds':3600.0},
   'null_with_source':{'cooldown_anchor_utc':None,'cooldown_anchor_source':'last_process_end_utc','cooldown_seconds':None}}
  for name,extra in rejected.items():
   with self.subTest(name=name),self.assertRaises(ValueError):self.run_case(extra,'session-1','session-1-attempt-1')
 def test_legacy_reports_cannot_hide_a_known_end(self):
  self.run_case({'prev_session_end_utc':'2026-12-04T09:00:00Z','prev_attempt_end_utc':'2026-12-04T10:00:00Z','cooldown_seconds':3600.0})
  for name,extra in {'explicit_null_attempt_end':{'prev_session_end_utc':'2026-12-04T10:55:00Z','prev_attempt_end_utc':None,'cooldown_seconds':None},'attempt_end_before_session_end':{'prev_session_end_utc':'2026-12-04T10:55:00Z','prev_attempt_end_utc':'2026-12-04T10:00:00Z','cooldown_seconds':3600.0},'null_cooldown':{'prev_session_end_utc':'2026-12-04T10:00:00Z','cooldown_seconds':None},'missing_cooldown':{'prev_session_end_utc':'2026-12-04T10:00:00Z'}}.items():
   with self.subTest(name=name),self.assertRaises(ValueError):self.run_case(extra)
 def test_orphan_anchor_requires_bound_provenance(self):
  base={'prev_session_end_utc':'2026-12-04T09:00:00+00:00','prev_attempt_end_utc':'2026-12-04T09:00:00+00:00'}
  # Previous session ended 2 h before start, but the orphan was observed absent 600 s / 300 s before start.
  self.run_case({**base,**self.orphan('2026-12-04T10:50:00Z'),'cooldown_seconds':600.0})
  with self.assertRaisesRegex(ValueError,'insufficient cooldown'):self.run_case({**base,**self.orphan('2026-12-04T10:55:00Z'),'cooldown_seconds':300.0})
  def tamper(fields):
   pathlib.Path(fields['cooldown_anchor_provenance']['orphan_record']).write_text('{"edited": true}');return fields
  def provenance(change):
   def apply(fields):fields['cooldown_anchor_provenance'].update(change);return fields
   return apply
  mutations={'record_bytes_changed':tamper,'hash_wrong':provenance({'orphan_record_sha256':'0'*64}),'record_missing':provenance({'orphan_record':str(self.root/'absent.json')}),
   'provenance_time_differs':provenance({'observed_absent_utc':'2026-12-04T10:40:00Z'}),'provenance_end_known':provenance({'actual_process_end_utc':'2026-12-04T10:49:00Z'}),
   'provenance_attempt_differs':provenance({'attempt_id':'session-2-attempt-9'}),'no_provenance':lambda f:{**f,'cooldown_anchor_provenance':None}}
  for name,mutate in mutations.items():
   with self.subTest(name=name),self.assertRaises(ValueError):self.run_case({**base,**mutate(self.orphan('2026-12-04T10:50:00Z')),'cooldown_seconds':600.0})
  record_mismatch={'record_time_differs':{'observed_absent_utc':'2026-12-04T10:40:00Z'},'record_end_known':{'actual_process_end_utc':'2026-12-04T10:49:00Z'},'record_other_out':{'out':str(self.root/'elsewhere')},'record_status':{'status':'PASS'}}
  for name,override in record_mismatch.items():
   fields=self.orphan('2026-12-04T10:50:00Z',**override);fields['cooldown_anchor_utc']='2026-12-04T10:50:00Z';fields['cooldown_anchor_provenance']['observed_absent_utc']='2026-12-04T10:50:00Z'
   with self.subTest(name=name),self.assertRaises(ValueError):self.run_case({**base,**fields,'cooldown_seconds':600.0})
  with self.subTest(name='self_reference'),self.assertRaises(ValueError):self.run_case({**base,**self.orphan('2026-12-04T10:50:00Z',attempt_id='session-2-attempt-2'),'cooldown_seconds':600.0})
 def test_first_session_orphan_restart(self):
  # session-1 attempt-1 vanished before any process end was recorded; attempt-2 must cool from the observation.
  self.run_case({'prev_session_end_utc':None,'prev_attempt_end_utc':None,**self.orphan('2026-12-04T10:49:00Z','session-1-attempt-1'),'cooldown_seconds':660.0},'session-1','session-1-attempt-2')
  with self.assertRaisesRegex(ValueError,'insufficient cooldown'):self.run_case({'prev_session_end_utc':None,'prev_attempt_end_utc':None,**self.orphan('2026-12-04T10:55:00Z','session-1-attempt-1'),'cooldown_seconds':300.0},'session-1','session-1-attempt-2')
  with self.assertRaisesRegex(ValueError,'retry attempt has no cooldown anchor'):self.run_case({'prev_session_end_utc':None,'prev_attempt_end_utc':None,'cooldown_anchor_utc':None,'cooldown_anchor_source':None,'cooldown_anchor_provenance':None,'cooldown_seconds':None},'session-1','session-1-attempt-2')
  self.run_case({'prev_session_end_utc':None,'prev_attempt_end_utc':None,'cooldown_anchor_utc':None,'cooldown_anchor_source':None,'cooldown_anchor_provenance':None,'cooldown_seconds':None},'session-1','session-1-attempt-1')
 def test_null_or_invalid_cooldown_is_value_error(self):
  anchored={'prev_attempt_end_utc':'2026-12-04T10:00:00Z','cooldown_anchor_utc':'2026-12-04T10:00:00Z','cooldown_anchor_source':'last_process_end_utc'}
  for extra in [{**anchored,'cooldown_seconds':None},{**anchored,'cooldown_seconds':'3600'},{**anchored,'cooldown_seconds':float('nan')},{**anchored,'cooldown_seconds':True},{'prev_attempt_end_utc':'not-a-time','cooldown_anchor_utc':'not-a-time','cooldown_anchor_source':'last_process_end_utc','cooldown_seconds':3600.0},{'cooldown_anchor_utc':None,'cooldown_seconds':3600.0}]:
   with self.subTest(extra=extra),self.assertRaises(ValueError):self.run_case(extra,'session-1','session-1-attempt-1')

class PilotAcceptanceScope(unittest.TestCase):
 def expected(self):
  return {'stage':'mechanism-pilot','schedule_hash':'s'*64,'expected_rows':8,'build_manifest_hash':'b'*64,'exe_hash':'e'*64,'kernel_id':'decode-fallback-v2','runner_hash':'r'*64,'client_hash':'c'*64,**rp.helper_hashes(),'timeout_seconds':1200,'operational_amendment_sha256':HASH}
 def auth(self,expected):return {'status':'PASS','pilot_allowed':True,'formal_allowed':False,'allowed_tile':32,**expected}
 def test_exact_scope_including_helper_hashes(self):
  expected=self.expected();rp.check_pilot_acceptance(self.auth(expected),expected,'mechanism-pilot',32)
  for key in rp.PILOT_SCOPE_KEYS:
   with self.subTest(missing=key),self.assertRaisesRegex(ValueError,key):
    auth=self.auth(expected);auth.pop(key);rp.check_pilot_acceptance(auth,expected,'mechanism-pilot',32)
  for name,auth in {'not_pass':{**self.auth(expected),'status':'FAIL'},'not_allowed':{**self.auth(expected),'pilot_allowed':'true'},'tile_bool':{**self.auth(expected),'allowed_tile':True},'tile_other':{**self.auth(expected),'allowed_tile':16}}.items():
   with self.subTest(name=name),self.assertRaises(ValueError):rp.check_pilot_acceptance(auth,expected,'mechanism-pilot',32)
  with self.assertRaises(ValueError):rp.check_pilot_acceptance(self.auth(expected),{k:v for k,v in expected.items() if k!='run_policy_hash'},'mechanism-pilot',32)
 def test_post_review_helper_mutation_rejected_before_execution(self):
  import session_validation
  reviewed=self.expected();auth=self.auth(reviewed)
  for module,key in ((rp,'run_policy_hash'),(session_validation,'session_validation_hash')):
   with tempfile.TemporaryDirectory() as d:
    mutated=pathlib.Path(d)/pathlib.Path(module.__file__).name;mutated.write_text(pathlib.Path(module.__file__).read_text(encoding='utf8')+'\n# post-review edit\n',encoding='utf8')
    original=module.__file__
    try:
     module.__file__=str(mutated);current={**reviewed,**rp.helper_hashes()}
     self.assertNotEqual(current[key],reviewed[key])
     with self.subTest(helper=key),self.assertRaisesRegex(ValueError,key):rp.check_pilot_acceptance(auth,current,'mechanism-pilot',32)
    finally:module.__file__=original
 def test_runner_binds_helpers_into_identity_and_scope(self):
  tree=ast.parse((ROOT/'scripts/run_experiments.py').read_text(encoding='utf8'))
  scope=[n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(getattr(t,'id',None)=='expected' for t in n.targets) and isinstance(n.value,ast.Dict)]
  self.assertEqual(len(scope),1);self.assertEqual({k.value for k in scope[0].value.keys},set(rp.PILOT_SCOPE_KEYS))
  updates=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and getattr(n.func,'attr',None)=='update' and getattr(n.func.value,'id',None)=='identity']
  self.assertTrue(any(any(k.arg is None and isinstance(k.value,ast.Call) and getattr(k.value.func,'id',None)=='helper_hashes' for k in u.keywords) for u in updates))
  self.assertTrue(any(isinstance(n,ast.Call) and getattr(n.func,'id',None)=='check_pilot_acceptance' for n in ast.walk(tree)))
  self.assertIn("'cooldown_anchor_provenance':anchor_provenance(state,anchor_source)",(ROOT/'scripts/run_experiments.py').read_text(encoding='utf8'))

CHILD=r'''
import os,sys
sys.path.insert(0,sys.argv[1])
import run_policy
token=run_policy.acquire_lock(sys.argv[2],{'stage':'fake','out':'fake'})
if sys.argv[3]=='crash':os._exit(3)
run_policy.release_lock(sys.argv[2],token)
'''
class RunLock(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.lock=pathlib.Path(self.tmp.name)/'evidence'/'PILOT_RUNNING.lock'
 def tearDown(self):self.tmp.cleanup()
 def test_exclusive_json_lock_and_owner_release(self):
  token=rp.acquire_lock(self.lock,{'stage':'long-pilot','out':'results/x'});body=json.loads(self.lock.read_text(encoding='utf8'))
  self.assertEqual((body['schema'],body['pid'],body['token'],body['stage']),(rp.LOCK_SCHEMA,os.getpid(),token,'long-pilot'))
  if os.name=='nt':self.assertIsInstance(body['process_creation_utc'],str);rp.parse_utc(body['process_creation_utc'],'creation')
  with self.assertRaisesRegex(ValueError,'JSON lock held by pid'):rp.acquire_lock(self.lock,{'stage':'other','out':'y'})
  self.assertFalse(rp.release_lock(self.lock,'not-the-owner'));self.assertTrue(self.lock.exists())
  self.assertTrue(rp.release_lock(self.lock,token));self.assertFalse(self.lock.exists());self.assertFalse(rp.release_lock(self.lock,token))
 def test_legacy_lock_requires_manual_review(self):
  self.lock.parent.mkdir(parents=True);self.lock.write_text('17940')
  with self.assertRaisesRegex(ValueError,'legacy'):rp.acquire_lock(self.lock,{'stage':'x','out':'y'})
  self.assertFalse(rp.release_lock(self.lock,'anything'));self.assertEqual(self.lock.read_text(),'17940')
 def test_crashed_owner_leaves_lock_that_others_cannot_take_or_remove(self):
  child=subprocess.run([sys.executable,'-c',CHILD,str(ROOT/'scripts'),str(self.lock),'crash'],capture_output=True,text=True,timeout=60)
  self.assertEqual(child.returncode,3,child.stderr);body=json.loads(self.lock.read_text(encoding='utf8'));self.assertNotEqual(body['pid'],os.getpid())
  with self.assertRaisesRegex(ValueError,'pid '+str(body['pid'])):rp.acquire_lock(self.lock,{'stage':'x','out':'y'})
  self.assertFalse(rp.release_lock(self.lock,'guess'));self.assertTrue(self.lock.exists())
 def test_clean_owner_releases(self):
  child=subprocess.run([sys.executable,'-c',CHILD,str(ROOT/'scripts'),str(self.lock),'clean'],capture_output=True,text=True,timeout=60)
  self.assertEqual(child.returncode,0,child.stderr);self.assertFalse(self.lock.exists())
 def test_runner_and_memory_probe_use_owned_lock(self):
  for script in ('run_experiments.py','measure_memory.py'):
   text=(ROOT/'scripts'/script).read_text(encoding='utf8')
   with self.subTest(script=script):
    self.assertIn('acquire_lock(LOCK_PATH',text);self.assertIn('release_lock(LOCK_PATH',text);self.assertNotIn("PILOT_RUNNING.lock')",text);self.assertNotIn('lock.unlink',text)

if __name__=='__main__':unittest.main()
