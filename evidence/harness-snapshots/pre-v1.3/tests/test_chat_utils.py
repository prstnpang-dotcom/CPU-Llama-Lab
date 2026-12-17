import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from chat_utils import generated_tokens,complete_text
class ChatBoundary(unittest.TestCase):
 def test_zero(self):
  self.assertEqual(list(generated_tokens(7,lambda _:self.fail('decode at zero length'),2,0)),[])
 def test_eos_first(self):
  self.assertEqual(list(generated_tokens(2,lambda _:self.fail('decode after EOS'),2,5)),[])
 def test_eos_later(self):
  calls=[]
  def step(t):calls.append(t);return 2
  self.assertEqual(list(generated_tokens(7,step,2,5)),[7]);self.assertEqual(calls,[7])
 def test_limit(self):
  calls=[]
  def step(t):calls.append(t);return t+1
  self.assertEqual(list(generated_tokens(7,step,2,3)),[7,8,9]);self.assertEqual(calls,[7,8])
 def test_unicode(self):
  self.assertEqual(complete_text('hello \ufffd','hello '),'hello ')
  self.assertEqual(complete_text('hello 中','hello '),'hello 中')
if __name__=='__main__':unittest.main()
