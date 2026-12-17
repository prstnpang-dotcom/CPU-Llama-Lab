import unittest,tempfile,json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from session_validation import validate_session,sha
class SessionValidation(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.identity={'numerical_mode':'fp32-storage-fp64-linear-v1','kernel_id':'decode-fallback-v2','tile':32};self.manifest={'development':[{'id':'dev','prefix_hashes':{'32':'abc'}}]};self.schedule=[];self.data=[];self.warm=[]
  for i,v in enumerate(['B00','B10','B01','B11']):
   condition={'run_id':str(i),'session_id':'session-1','doc_id':'doc','L':32,'O':32,'variant':v,'tile':32};self.schedule.append(condition)
   runtime={**condition,**self.identity,'attempt_id':'session-1-attempt-1','process_id':1,'timestamp':'2026-12-04T00:00:10+00:00','status':'ok','generated_count':32,'decode_calls':31,'recompute_calls':0,'prefill_ms':1.,'decode_ms':2.,'request_ms':3.,'token_output_hash':'a'*64,'correctness_status':'PASS'};self.data.append(runtime)
   for j in range(2):self.warm.append({**runtime,'kind':'W','warmup':True,'input_prefix_hash':'abc'})
  for i,r in enumerate(self.warm+self.data):
   r['request_index']=i+1;r['previous_variant']='NONE' if i==0 else (self.warm+self.data)[i-1]['variant']
   if r in self.data:r['kind']='R'
  self.report={'status':'PASS','identity':self.identity,'freeze_sha256':'freeze','session_id':'session-1','attempt_id':'session-1-attempt-1','process_id':1,'rows':4,'warmup_rows':8,'token_equivalence':True,'session_start_utc':'2026-12-04T00:00:00+00:00','session_end_utc':'2026-12-04T00:01:00+00:00','prev_session_end_utc':None}
  self.write()
 def tearDown(self):self.tmp.cleanup()
 def write(self):
  for name,data in [('raw.jsonl',self.data),('warmups.jsonl',self.warm)]: (self.root/name).write_text(''.join(json.dumps(x)+'\n' for x in data))
  self.report.update(raw_sha256=sha(self.root/'raw.jsonl'),warmups_sha256=sha(self.root/'warmups.jsonl'));(self.root/'report.json').write_text(json.dumps(self.report))
 def check(self):return validate_session(self.root/'report.json',self.schedule,self.identity,'freeze','formal',self.manifest,600)
 def test_valid(self):self.check()
 def test_missing_warmup_even_rehashed(self):
  self.warm.pop();self.report['warmup_rows']=7;self.write()
  with self.assertRaises(ValueError):self.check()
 def test_fake_cooldown(self):
  self.report.update(prev_session_end_utc='2026-12-03T23:59:00+00:00',cooldown_seconds=600);self.write()
  with self.assertRaises(ValueError):self.check()
 def test_measurement_is_warm(self):
  self.data[0]['kind']='W';self.write()
  with self.assertRaises(ValueError):self.check()
 def test_duplicate_request_index(self):
  self.data[0]['request_index']=1;self.write()
  with self.assertRaises(ValueError):self.check()
 def test_wrong_process(self):
  self.warm[0]['process_id']=9;self.write()
  with self.assertRaises(ValueError):self.check()
 def test_changed_condition(self):
  self.data[0]['variant']='B11';self.write()
  with self.assertRaises(ValueError):self.check()
if __name__=='__main__':unittest.main()
