import pathlib,sys,unittest
import numpy as np
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from diagnose_margins import margins
class MarginTests(unittest.TestCase):
 def test_sufficient_not_necessary(self):
  ref=np.array([[1.,3.],[1.,1.1],[1.,1.]])
  actual=np.array([[1.1,2.9],[1.1,1.2],[1.,1.]])
  rows=margins(ref,actual)
  self.assertTrue(rows[0]['sufficient_argmax_bound']);self.assertFalse(rows[1]['sufficient_argmax_bound']);self.assertTrue(rows[1]['top1_equal']);self.assertFalse(rows[2]['unique_reference_max'])
 def test_flip_is_not_sufficient(self):
  row=margins(np.array([[1.,1.1]]),np.array([[1.2,1.]]))[0]
  self.assertFalse(row['top1_equal']);self.assertFalse(row['sufficient_argmax_bound'])
if __name__=='__main__':unittest.main()
