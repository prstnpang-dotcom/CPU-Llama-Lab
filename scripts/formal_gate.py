"""Shared fail-closed formal gate. A frozen file alone never authorizes execution."""
import hashlib,itertools,json,pathlib
import run_policy
from run_policy import validate_timeout
MODE='fp32-storage-fp64-linear-v1'
def sha(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def load_freeze(path,authorization,check_files=True):
 path=pathlib.Path(path);freeze=json.loads(path.read_text());auth=json.loads(pathlib.Path(authorization).read_text());digest=sha(path)
 if freeze.get('schema_version')!=1 or freeze.get('status')!='FROZEN':raise ValueError('invalid formal freeze')
 if freeze.get('study_kind') not in ('main','mechanism'):raise ValueError('unknown study kind')
 if auth.get('status')!='PASS' or auth.get('formal_allowed') is not True or auth.get('freeze_sha256')!=digest:raise ValueError('missing independent freeze authorization')
 if freeze.get('numerical_mode')!=MODE or freeze.get('tile') not in [16,32,64] or not freeze.get('kernel_id'):raise ValueError('invalid frozen mode/kernel/tile')
 if freeze.get('sessions')!=['session-1','session-2','session-3']:raise ValueError('expected three nominal sessions')
 mechanism=freeze.get('study_kind')=='mechanism'
 allowed=['mechanism'] if mechanism else ['full','reduced']
 if freeze.get('design') not in allowed or freeze.get('expected_rows')!={'full':2160,'reduced':720,'mechanism':72}[freeze['design']]:raise ValueError('frozen matrix mismatch')
 policy=freeze.get('session_policy',{})
 if policy.get('min_cooldown_seconds')!=600 or policy.get('warmups_per_shape_path')!=2 or policy.get('restart_policy')!='whole_session_attempt':raise ValueError('session policy mismatch')
 validate_timeout(freeze.get('timeout_seconds'),freeze['study_kind'])
 required=['exe_hash','build_manifest_hash','source_hash','git_commit','dirty_diff_hash','model_hash','model_revision','dataset_revision','manifest_hash','tokenizer_hash','protocol_hash','runner_hash','analysis_hash','amendment_hash','run_policy_hash','session_validation_hash']
 if any(not freeze.get('identity',{}).get(k) for k in required):raise ValueError('incomplete frozen identity')
 endpoint={'L':[32,128],'O':32,'comparison':'B00/A','metric':'request_ms'} if mechanism else {'L':128,'O':128,'comparison':'B11/B00','metric':'request_ms'}
 if freeze.get('primary_endpoint')!=endpoint:raise ValueError('primary endpoint changed')
 if freeze.get('numerical_tolerances')!={'operator_atol':1e-5,'operator_rtol':1e-4,'logit_atol':1e-4,'logit_rtol':1e-3}:raise ValueError('numerical tolerances changed')
 if check_files:
  required_roles={'exe','build_manifest','model_manifest','dataset_manifest','protocol','selection_protocol','runner','analysis','schedule','selection','budget','correctness_acceptance','tokenizer','tokenizer_config','client','formal_gate','formal_analysis','session_validation','doctor','operational_amendment','run_policy'}
  if mechanism:required_roles.update(('mechanism_analysis','memory_probe'))
  bound=freeze.get('bound_files',[]);roles={item.get('role'):item for item in bound}
  if len(roles)!=len(bound) or not required_roles.issubset(roles):raise ValueError('missing/duplicate frozen file roles')
  for item in bound:
   if sha(item['path'])!=item['sha256']:raise ValueError('bound formal file changed: '+item['path'])
  if roles['formal_gate']['sha256']!=sha(__file__):raise ValueError('formal gate implementation mismatch')
  if roles['run_policy']['sha256']!=sha(run_policy.__file__):raise ValueError('run policy implementation mismatch')
  if roles['run_policy']['sha256']!=freeze['identity']['run_policy_hash'] or roles['session_validation']['sha256']!=freeze['identity']['session_validation_hash']:raise ValueError('helper role/identity mismatch')
  if roles['operational_amendment']['sha256']!=freeze['identity']['amendment_hash']:raise ValueError('operational amendment role/identity mismatch')
  selection=json.loads(pathlib.Path(roles['selection']['path']).read_text());budget=json.loads(pathlib.Path(roles['budget']['path']).read_text());acceptance=json.loads(pathlib.Path(roles['correctness_acceptance']['path']).read_text())
  if selection.get('status')!='PASS' or selection.get('selected_tile')!=freeze['tile']:raise ValueError('selection result mismatch')
  if budget.get('status')!='PASS' or budget.get('selected_design')!=freeze['design']:raise ValueError('budget result mismatch')
  for result in (selection,budget):
   for key in ('exe_hash','build_manifest_hash','manifest_hash'):
    if result.get('identity',{}).get(key)!=freeze['identity'][key]:raise ValueError('development result identity mismatch '+key)
  if acceptance.get('status')!='PASS' or acceptance.get('exe_hash')!=freeze['identity']['exe_hash']:raise ValueError('correctness acceptance mismatch')
  for role,key in [('exe','exe_hash'),('build_manifest','build_manifest_hash'),('dataset_manifest','manifest_hash'),('protocol','protocol_hash'),('runner','runner_hash'),('analysis','analysis_hash')]:
   if roles[role]['sha256']!=freeze['identity'][key]:raise ValueError('frozen role/identity mismatch: '+role)
  if pathlib.Path(roles['dataset_manifest']['path']).resolve()!=pathlib.Path(freeze['dataset_manifest']).resolve():raise ValueError('dataset role path mismatch')
  if roles['schedule']['sha256']!=freeze['schedule']['sha256'] or pathlib.Path(roles['schedule']['path']).resolve()!=pathlib.Path(freeze['schedule']['path']).resolve():raise ValueError('schedule role mismatch')
  model=json.loads(pathlib.Path(roles['model_manifest']['path']).read_text())
  if model.get('weights_sha256')!=freeze['identity']['model_hash'] or model.get('source_revision')!=freeze['identity']['model_revision']:raise ValueError('model role identity mismatch')
  schedule=pathlib.Path(freeze['schedule']['path'])
  if sha(schedule)!=freeze['schedule']['sha256']:raise ValueError('formal schedule changed')
  rows=[json.loads(x) for x in schedule.read_text().splitlines() if x.strip()]
  if len(rows)!=freeze['expected_rows'] or len({r['run_id'] for r in rows})!=len(rows):raise ValueError('formal schedule count/IDs invalid')
  if any(r.get('phase')!='formal' or r.get('session_id') not in freeze['sessions'] or r.get('numerical_mode')!=MODE for r in rows):raise ValueError('invalid scheduled phase/session/mode')
  articles=freeze.get('articles',[]);shapes=freeze.get('shapes',[])
  expected_n=6 if mechanism else 30 if freeze['design']=='full' else 15
  expected_shapes=set(itertools.product((32,128,512) if freeze['design']=='full' else (32,128),(32,) if mechanism else (32,128)))
  if len(articles)!=expected_n or len({d['id'] for d in articles})!=expected_n or any(not d.get('doc_hash') for d in articles):raise ValueError('invalid frozen article selection')
  if {tuple(s) for s in shapes}!=expected_shapes or len(shapes)!=len(expected_shapes):raise ValueError('invalid frozen shapes')
  docs={d['id']:d['doc_hash'] for d in articles}
  manifest_path=freeze.get('dataset_manifest')
  if not manifest_path or sha(manifest_path)!=freeze['identity']['manifest_hash']:raise ValueError('frozen dataset manifest mismatch')
  manifest=json.loads(pathlib.Path(manifest_path).read_text());pool=manifest['formal']
  tokenizers=manifest.get('tokenizer_sha256',{})
  if hashlib.sha256(json.dumps(tokenizers,sort_keys=True).encode()).hexdigest()!=freeze['identity']['tokenizer_hash'] or manifest.get('revision')!=freeze['identity']['dataset_revision']:raise ValueError('dataset/tokenizer identity mismatch')
  for role,name in [('tokenizer','tokenizer.json'),('tokenizer_config','tokenizer_config.json')]:
   if roles[role]['sha256']!=tokenizers.get(name):raise ValueError('tokenizer file mismatch')
  build=json.loads(pathlib.Path(roles['build_manifest']['path']).read_text())
  if build.get('status')!='PASS' or build.get('mode')!=MODE:raise ValueError('build gate/mode mismatch')
  if build.get('git_commit')!=freeze['identity']['git_commit'] or build.get('dirty_diff_sha256')!=freeze['identity']['dirty_diff_hash'] or hashlib.sha256(json.dumps(build.get('source_sha256',{}),sort_keys=True).encode()).hexdigest()!=freeze['identity']['source_hash']:raise ValueError('build source identity mismatch')
  if freeze['identity']['exe_hash'] not in build.get('executables',{}).values():raise ValueError('executable absent from frozen build')
  selected=sorted(pool,key=lambda d:(d['doc_hash'],d['id']))[:6] if mechanism else pool[:expected_n]
  if docs!={d['id']:d['doc_hash'] for d in selected}:raise ValueError('article selection differs from frozen dataset rule')
  keys=[(r['doc_id'],r['session_id'],r['L'],r['O'],r['variant']) for r in rows]
  variants=('A','B00') if mechanism else ('B00','B10','B01','B11')
  expected={(d,s,l,o,v) for d in docs for s in freeze['sessions'] for l,o in expected_shapes for v in variants}
  if len(set(keys))!=len(keys) or set(keys)!=expected:raise ValueError('incomplete/duplicate formal matrix')
  if any(r.get('doc_hash')!=docs[r['doc_id']] or r.get('warmup') is not False or r.get('tile')!=freeze['tile'] for r in rows):raise ValueError('scheduled document/tile/warmup mismatch')
  if [r.get('order_index') for r in rows]!=list(range(len(rows))):raise ValueError('formal schedule order mismatch')
  width=len(variants)
  for start in range(0,len(rows),width):
   block=rows[start:start+width]
   if len({(r['doc_id'],r['session_id'],r['L'],r['O']) for r in block})!=1 or {r['variant'] for r in block}!=set(variants) or [r.get('position_in_block') for r in block]!=list(range(width)):raise ValueError('invalid contiguous paired block')
  for session in freeze['sessions']:
   for v in variants:
    counts=[sum(r['session_id']==session and r['variant']==v and r['position_in_block']==p for r in rows) for p in range(width)]
    if max(counts)-min(counts)>1:raise ValueError('unbalanced path positions')
 return freeze,digest
