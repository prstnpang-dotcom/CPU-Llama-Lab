"""Known ratio fixture for separate E2 analysis."""
import itertools,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from analyze_mechanism import summarize_mechanism
class MechanismTests(unittest.TestCase):
 def fixture(self):
  return [dict(doc_id=str(d),session_id=str(s),variant=v,L=l,O=32,fixed_length=True,status='ok',generated_count=32,decode_calls=0 if v=='A' else 31,recompute_calls=32 if v=='A' else 0,request_ms=200 if v=='A' else 100,token_output_hash=f'{d}-{s}-{l}') for d,s,l,v in itertools.product(range(6),range(3),(32,128),('A','B00'))]
 def test_known_ratio(self):
  for r in summarize_mechanism(self.fixture())['results']:self.assertAlmostEqual(r['paired_geometric_speedup_B00_over_A'],2);self.assertEqual(r['ci95'],[2,2])
 def test_no_partial_or_wrong_tokens(self):
  rows=self.fixture()
  with self.assertRaises(ValueError):summarize_mechanism(rows[:-1])
  rows[0]['token_output_hash']='wrong'
  with self.assertRaises(ValueError):summarize_mechanism(rows)
if __name__=='__main__':unittest.main()
