"""Synthetic freeze gate tests; no formal data or execution authorization."""
import copy,hashlib,itertools,json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from formal_gate import load_freeze,sha,MODE

class FreezeTests(unittest.TestCase):
 def build(self,root,mechanism=False):
  write=lambda name,obj:(root/name).write_text(json.dumps(obj))
  docs=[dict(id=str(i),doc_hash=f'{i:064x}') for i in range(30)];write('data.json',dict(formal=docs));selected=docs[:6 if mechanism else 15]
  shapes=list(itertools.product((32,128),(32,) if mechanism else (32,128)));variants=('A','B00') if mechanism else ('B00','B10','B01','B11');rows=[]
  for session in ['session-1','session-2','session-3']:
   for b,(doc,shape) in enumerate(itertools.product(selected,shapes)):
    order=variants[b%len(variants):]+variants[:b%len(variants)]
    for pos,v in enumerate(order):rows.append(dict(run_id=str(len(rows)),phase='formal',doc_id=doc['id'],doc_hash=doc['doc_hash'],session_id=session,L=shape[0],O=shape[1],variant=v,warmup=False,tile=16,numerical_mode=MODE,order_index=len(rows),position_in_block=pos))
  schedule=root/'schedule.jsonl';schedule.write_text(''.join(json.dumps(r)+'\n' for r in rows));files=[]
  roles=['exe','build_manifest','model_manifest','dataset_manifest','protocol','selection_protocol','runner','analysis','schedule','selection','budget','correctness_acceptance','tokenizer','tokenizer_config','client','formal_gate','formal_analysis','session_validation','doctor','operational_amendment','run_policy']
  if mechanism:roles+=['mechanism_analysis','memory_probe']
  for role in roles:
   p=root/role
   if role=='dataset_manifest':p=root/'data.json'
   elif role=='formal_gate':p=pathlib.Path(sys.modules['formal_gate'].__file__)
   elif role=='run_policy':p=pathlib.Path(sys.modules['run_policy'].__file__)
   elif role=='schedule':p=schedule
   elif role=='model_manifest':p.write_text(json.dumps(dict(weights_sha256='test',source_revision='test')))
   else:p.write_text(role)
   files.append(dict(role=role,path=str(p),sha256=sha(p)))
  tokenizers={'tokenizer.json':sha(root/'tokenizer'),'tokenizer_config.json':sha(root/'tokenizer_config')}
  write('data.json',dict(formal=docs,revision='test',tokenizer_sha256=tokenizers));write('build_manifest',dict(status='PASS',mode=MODE,git_commit='test',dirty_diff_sha256='test',source_sha256={},executables={'exe':sha(root/'exe')}))
  write('selection',dict(status='PASS',selected_tile=16));write('budget',dict(status='PASS',selected_design='mechanism' if mechanism else 'reduced'));write('correctness_acceptance',dict(status='PASS',exe_hash=sha(root/'exe')))
  for item in files:item['sha256']=sha(item['path'])
  identity={k:'test' for k in ['exe_hash','build_manifest_hash','source_hash','git_commit','dirty_diff_hash','model_hash','model_revision','dataset_revision','manifest_hash','tokenizer_hash','protocol_hash','runner_hash','analysis_hash']};identity['manifest_hash']=sha(root/'data.json')
  for role,key in [('exe','exe_hash'),('build_manifest','build_manifest_hash'),('protocol','protocol_hash'),('runner','runner_hash'),('analysis','analysis_hash')]:identity[key]=sha(root/role)
  identity['tokenizer_hash']=hashlib.sha256(json.dumps(tokenizers,sort_keys=True).encode()).hexdigest();identity['source_hash']=hashlib.sha256(b'{}').hexdigest();identity['amendment_hash']=sha(root/'operational_amendment');identity['run_policy_hash']=sha(sys.modules['run_policy'].__file__);identity['session_validation_hash']=sha(root/'session_validation')
  for name in ('selection','budget'):
   p=root/name;value=json.loads(p.read_text());value['identity']=identity.copy();p.write_text(json.dumps(value))
  for item in files:item['sha256']=sha(item['path'])
  f=dict(schema_version=1,status='FROZEN',study_kind='mechanism' if mechanism else 'main',timeout_seconds=1200 if mechanism else 300,numerical_mode=MODE,kernel_id='test',tile=16,sessions=['session-1','session-2','session-3'],design='mechanism' if mechanism else 'reduced',expected_rows=len(rows),session_policy=dict(min_cooldown_seconds=600,warmups_per_shape_path=2,restart_policy='whole_session_attempt'),identity=identity,primary_endpoint=dict(L=[32,128] if mechanism else 128,O=32 if mechanism else 128,comparison='B00/A' if mechanism else 'B11/B00',metric='request_ms'),numerical_tolerances=dict(operator_atol=1e-5,operator_rtol=1e-4,logit_atol=1e-4,logit_rtol=1e-3),bound_files=files,schedule=dict(path=str(schedule),sha256=sha(schedule)),articles=selected,shapes=shapes,dataset_manifest=str(root/'data.json'))
  write('freeze.json',f);write('auth.json',dict(status='PASS',formal_allowed=True,freeze_sha256=sha(root/'freeze.json')));return f,rows
 def test_valid_main_and_mechanism(self):
  for mechanism in (False,True):
   with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d);self.build(root,mechanism);load_freeze(root/'freeze.json',root/'auth.json')
 def test_missing_matrix_or_stale_file(self):
  for case in ('matrix','order','article','file','authorization'):
   with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d);f,rows=self.build(root)
    if case=='file':(root/'exe').write_text('changed')
    elif case=='authorization':(root/'auth.json').write_text('{}')
    else:
     if case=='matrix':rows[0]['variant']=rows[1]['variant']
     elif case=='order':rows[0]['order_index']=5
     else:rows[0]['doc_hash']='wrong'
     p=root/'schedule.jsonl';p.write_text(''.join(json.dumps(r)+'\n' for r in rows));f['schedule']['sha256']=sha(p)
     for item in f['bound_files']:
      if item['role']=='schedule':item['sha256']=sha(p)
     (root/'freeze.json').write_text(json.dumps(f));(root/'auth.json').write_text(json.dumps(dict(status='PASS',formal_allowed=True,freeze_sha256=sha(root/'freeze.json'))))
    with self.subTest(case=case),self.assertRaises(ValueError):load_freeze(root/'freeze.json',root/'auth.json')
 def test_false_result_or_role(self):
  for case in ('kind','role','selection','budget','correctness','build'):
   with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d);f,rows=self.build(root)
    if case=='kind':f['study_kind']='unknown'
    elif case=='role':f['bound_files'][0]['role']='arbitrary'
    else:
     name={'selection':'selection','budget':'budget','correctness':'correctness_acceptance','build':'build_manifest'}[case];p=root/name;value=json.loads(p.read_text());value['status']='FAIL';p.write_text(json.dumps(value))
     for item in f['bound_files']:
      if item['role']==name:item['sha256']=sha(p)
     if case=='build':f['identity']['build_manifest_hash']=sha(p)
    (root/'freeze.json').write_text(json.dumps(f));(root/'auth.json').write_text(json.dumps(dict(status='PASS',formal_allowed=True,freeze_sha256=sha(root/'freeze.json'))))
    with self.subTest(case=case),self.assertRaises(ValueError):load_freeze(root/'freeze.json',root/'auth.json')
 def test_timeout_and_amendment_binding(self):
  cases=[('main_1200',False,lambda f:f.update(timeout_seconds=1200)),('mechanism_300',True,lambda f:f.update(timeout_seconds=300)),('missing',False,lambda f:f.pop('timeout_seconds')),('string',False,lambda f:f.update(timeout_seconds='300')),('nan',True,lambda f:f.update(timeout_seconds=float('nan'))),('bool',False,lambda f:f.update(timeout_seconds=True)),
   ('no_amendment_role',False,lambda f:f.update(bound_files=[x for x in f['bound_files'] if x['role']!='operational_amendment'])),('amendment_identity',False,lambda f:f['identity'].update(amendment_hash='0'*64)),('no_amendment_identity',False,lambda f:f['identity'].pop('amendment_hash')),('no_run_policy',True,lambda f:f.update(bound_files=[x for x in f['bound_files'] if x['role']!='run_policy'])),
   ('run_policy_identity',False,lambda f:f['identity'].update(run_policy_hash='0'*64)),('no_run_policy_identity',True,lambda f:f['identity'].pop('run_policy_hash')),('session_validation_identity',False,lambda f:f['identity'].update(session_validation_hash='0'*64))]
  for name,mechanism,mutate in cases:
   with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d);f,rows=self.build(root,mechanism);mutate(f)
    (root/'freeze.json').write_text(json.dumps(f));(root/'auth.json').write_text(json.dumps(dict(status='PASS',formal_allowed=True,freeze_sha256=sha(root/'freeze.json'))))
    with self.subTest(case=name),self.assertRaises(ValueError):load_freeze(root/'freeze.json',root/'auth.json')
 def test_post_freeze_run_policy_mutation_rejected_before_execution(self):
  import run_policy
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);self.build(root);load_freeze(root/'freeze.json',root/'auth.json')
   mutated=root/'run_policy_mutated.py';mutated.write_text(pathlib.Path(run_policy.__file__).read_text(encoding='utf8')+'\n# post-review edit\n',encoding='utf8')
   original=run_policy.__file__
   try:
    run_policy.__file__=str(mutated)
    with self.assertRaisesRegex(ValueError,'run policy implementation mismatch'):load_freeze(root/'freeze.json',root/'auth.json')
   finally:run_policy.__file__=original
if __name__=='__main__':unittest.main()
