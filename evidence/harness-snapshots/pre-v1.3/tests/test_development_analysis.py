"""Synthetic selector checks, never empirical performance evidence."""
import copy, pathlib, sys, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from analyze import IDENTITY
from analyze_development import select

class SelectionTests(unittest.TestCase):
 manifest={'development':[{'id':str(i),'doc_hash':str(i)} for i in range(12)]}
 def fixture(self):
  rows=[]
  for d in range(12):
   for tile,time in [(16,100.5),(32,100),(64,110)]:
    r={k:'fixed' for k in IDENTITY};r.update(run_id=f'{d}-{tile}',doc_id=str(d),doc_hash=str(d),session_id='selection',order_index=len(rows),warmup=False,phase='pilot',stage='tile-selection',variant='B11',L=128,O=128,tile=tile,status='ok',correctness_status='PASS',generated_count=128,decode_calls=127,fixed_length=True,request_ms=time,prefill_ms=30,decode_ms=60,token_output_hash=str(d),kernel_id='v2',build_manifest_hash='build');rows.append(r)
  report=dict(status='PASS',token_equivalence=True,raw_sha256='raw',rows=36,identity={k:rows[0][k] for k in tuple(k for k in IDENTITY if k!='tile')+('kernel_id','build_manifest_hash')})
  return rows,copy.deepcopy(rows),report
 def test_tie_chooses_smallest(self):
  rows,schedule,report=self.fixture();self.assertEqual(select(rows,schedule,report,'raw',self.manifest)['selected_tile'],16)
 def test_missing_or_failed_blocks(self):
  for mutation in ('missing','failure','token','tile','identity','order'):
   rows,schedule,report=self.fixture()
   if mutation=='missing': rows.pop()
   elif mutation=='failure':rows[0]['status']='fail'
   elif mutation=='token':rows[0]['token_output_hash']='wrong'
   elif mutation=='tile':rows[0]['tile']=32
   elif mutation=='identity':rows[0]['exe_hash']='wrong'
   else:rows[0]['order_index']=90
   with self.subTest(mutation=mutation),self.assertRaises(ValueError):select(rows,schedule,report,'raw',self.manifest)
 def test_unfinished_report(self):
  rows,schedule,report=self.fixture();report['status']='RUNNING'
  with self.assertRaises(ValueError):select(rows,schedule,report,'raw',self.manifest)
 def test_one_percent_boundary(self):
  for ratio,winner in [(1.009,16),(1.011,32)]:
   rows,schedule,report=self.fixture()
   for row in rows:
    if row['tile']==16:row['request_ms']=100*ratio
   self.assertEqual(select(rows,schedule,report,'raw',self.manifest)['selected_tile'],winner)
 def test_wrong_manifest_or_report(self):
  rows,schedule,report=self.fixture();bad=copy.deepcopy(self.manifest);bad['development'][0]['id']='different'
  with self.assertRaises(ValueError):select(rows,schedule,report,'raw',bad)
  report['identity']['exe_hash']='wrong'
  with self.assertRaises(ValueError):select(rows,schedule,report,'raw',self.manifest)
if __name__=='__main__': unittest.main()
