"""Hand-computable budget tests; synthetic only."""
import copy,itertools,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from estimate_budget import estimate,choose_design
from test_analysis import fixture

def rows(time=1000):
 base=fixture()[0];result=[]
 for d,l,o,v in itertools.product(range(2),(32,128,512),(32,128),('B00','B10','B01','B11')):
  r=copy.deepcopy(base);r.update(run_id=f'{d}-{l}-{o}-{v}',doc_id=str(d),doc_hash=str(d),session_id='pilot',L=l,O=o,variant=v,request_ms=time,prefill_ms=time/2,decode_ms=time/2,generated_count=o,decode_calls=o-1,token_output_hash=f'{d}-{l}-{o}');result.append(r)
 return result
class BudgetTests(unittest.TestCase):
 def test_hand_computation(self):
  report=estimate(rows(),1000,2000)
  self.assertEqual(report['full']['request_seconds'],2160)
  self.assertEqual(report['full']['initialization_and_warmup_seconds'],9)
  self.assertAlmostEqual(report['full']['total_seconds'],3802.8)
  self.assertEqual(report['selected_design'],'full')
 def test_24hour_boundary(self):
  # 24 cell maxima *90* t /1000 *1.2 +1200 =86400.
  boundary=85200*1000/(2160*1.2)
  for delta,choice in [(-.001,'full'),(.001,'reduced')]:self.assertEqual(estimate(rows(boundary+delta),0,0)['selected_design'],choice)
  equal=estimate(rows(boundary),0,0)
  self.assertAlmostEqual(equal['full']['total_seconds'],86400)
  self.assertEqual(choose_design(86400),'full');self.assertEqual(choose_design(86400.001),'reduced')
 def test_invalid_cost_or_missing_cell(self):
  with self.assertRaises(ValueError):estimate(rows()[:-1],0,0)
  for a,b in [(-1,0),(0,-1),(float('nan'),0),(0,float('inf'))]:
   with self.assertRaises(ValueError):estimate(rows(),a,b)
if __name__=='__main__':unittest.main()
