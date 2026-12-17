"""Known-effect synthetic checks. These numbers are NOT benchmark results."""
import copy,json,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from analyze import summarize,check_schedule,check_run_report,IDENTITY
from make_schedule import make_schedule

def fixture():
 rows=[]
 for d in range(30):
  for s in range(3):
   for v,t in [('B00',100.),('B10',90.),('B01',90.),('B11',80.)]:
    rows.append(dict(run_id=f'{d}-{s}-{v}',phase='synthetic',doc_id=str(d),doc_hash=f'doc-{d}',order_index=len(rows),session_id=str(s),L=128,O=128,variant=v,request_ms=t,prefill_ms=t/2,decode_ms=t/2,generated_count=128,decode_calls=127,warmup=False,fixed_length=True,token_output_hash=f'tokens-{d}-{s}',status='ok',correctness_status='PASS',numerical_mode='fp32-storage-fp64-linear-v1',git_commit='synthetic',exe_hash='synthetic',protocol_hash='synthetic',source_hash='synthetic',model_hash='synthetic',dirty_diff_hash='synthetic',dataset_revision='synthetic',manifest_hash='synthetic',tokenizer_hash='synthetic',threads=1,tile=32))
 return rows
class AnalysisTests(unittest.TestCase):
 def test_known_effect_and_reverse(self):
  rows=fixture();r=summarize(rows);e=r['results'][0]['comparisons']['B11/B00'];self.assertAlmostEqual(e['paired_geometric_speedup'],1.25);self.assertAlmostEqual(e['ci95'][0],1.25);self.assertAlmostEqual(e['ci95'][1],1.25)
  for x in rows:
   if x['variant'] in ['B00','B11']:x['request_ms']=180-x['request_ms'];x['prefill_ms']=x['request_ms']/2;x['decode_ms']=x['request_ms']/2
  self.assertAlmostEqual(summarize(rows)['results'][0]['comparisons']['B11/B00']['paired_geometric_speedup'],.8)
 def test_fail_closed(self):
  edits=[lambda x:x.pop(),lambda x:x.append(copy.deepcopy(x[0])),lambda x:x[0].update(git_commit='other'),lambda x:x[0].update(numerical_mode='strict-fp32-v1'),lambda x:x[0].update(request_ms=float('nan')),lambda x:x[0].update(status='timeout'),lambda x:x[0].update(decode_calls=128),lambda x:x[0].update(correctness_status='FAIL'),lambda x:x[0].update(phase='formal'),lambda x:x[0].update(doc_hash='other'),lambda x:x[0].update(manifest_hash='other'),lambda x:x[0].update(token_output_hash='other'),lambda x:x[0].update(fixed_length=False)]
  for edit in edits:
   with self.subTest(edit=edit):
    rows=fixture();edit(rows)
    with self.assertRaises(ValueError):summarize(rows)
 def test_geometric_not_arithmetic_and_session_sensitivity(self):
  rows=fixture()
  for r in rows:
   if r['variant']=='B11':r['request_ms']=50 if int(r['doc_id'])<15 else 200;r['prefill_ms']=r['request_ms']/2;r['decode_ms']=r['request_ms']/2
  e=summarize(rows)['results'][0]['comparisons']['B11/B00'];self.assertAlmostEqual(e['paired_geometric_speedup'],1.);self.assertLess(e['ci95'][0],1.);self.assertGreater(e['ci95'][1],1.);self.assertEqual(len(e['leave_one_session_out']),3)
 def test_session_sensitivity_known(self):
  rows=fixture()
  for r in rows:
   if r['variant']=='B11':r['request_ms']=[50,100,200][int(r['session_id'])];r['prefill_ms']=r['request_ms']/2;r['decode_ms']=r['request_ms']/2
  e=summarize(rows)['results'][0]['comparisons']['B11/B00'];self.assertAlmostEqual(e['paired_geometric_speedup'],1.);self.assertAlmostEqual(e['per_session']['0'],2.);self.assertAlmostEqual(e['leave_one_session_out']['0'],2**-.5);self.assertAlmostEqual(e['leave_one_session_out']['2'],2**.5)
 def test_request_boundary_and_o1(self):
  rows=fixture();rows[0]['prefill_ms']=200
  with self.assertRaises(ValueError):summarize(rows)
  rows=fixture()
  for r in rows:r['O']=1;r['generated_count']=1;r['decode_calls']=0;r['decode_ms']=0
  self.assertEqual(summarize(rows)['results'][0]['O'],1)
 def test_missing_whole_article(self):
  rows=fixture();expected=copy.deepcopy(rows);rows=[r for r in rows if r["doc_id"]!="0"]
  with self.assertRaises(ValueError):check_schedule(rows,expected)
 def test_run_report_gate(self):
  rows=fixture();report={'status':'PASS','token_equivalence':True,'raw_sha256':'expected','rows':len(rows),'identity':{key:rows[0][key] for key in IDENTITY}};check_run_report(rows,report,'expected')
  for field,value in [('status','RUNNING'),('status','FAIL'),('token_equivalence',False),('raw_sha256','other'),('rows',2)]:
   bad=copy.deepcopy(report);bad[field]=value
   with self.assertRaises(ValueError):check_run_report(rows,bad,'expected')
 def test_schedule_identity(self):
  rows=fixture();expected=copy.deepcopy(rows)
  for field,value in [('doc_hash','other'),('order_index',999)]:
   bad=copy.deepcopy(rows);bad[0][field]=value
   with self.assertRaises(ValueError):check_schedule(bad,expected)
 def test_schedule(self):
  manifest={kind:[{'id':f'{kind}-{i}','doc_hash':str(i)} for i in range(n)] for kind,n in [('development',12),('formal',30)]}
  for design,n in [('full',2160),('reduced',720)]:
   rows=make_schedule(manifest,'draft-formal',design);self.assertEqual(len(rows),n);self.assertEqual(len({r['run_id'] for r in rows}),n)
   counts={v:[0]*4 for v in ['B00','B10','B01','B11']}
   for r in rows:counts[r['variant']][r['position_in_block']]+=1
   self.assertTrue(all(len(set(x))==1 for x in counts.values()))
  with self.assertRaises(ValueError):make_schedule(manifest,'formal')
if __name__=='__main__':unittest.main()
