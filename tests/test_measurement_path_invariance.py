"""Harness v1.3 must not change the timed request path or the inference build inputs.

Compares the current runner against the pre-patch snapshot (evidence/harness-snapshots/pre-v1.3) by AST, checks the
resident client is byte-identical, and checks that every non-Python build input recorded in the kernel-v2 build
manifest is unchanged. Python harness entries recorded in that manifest are expected to differ (harness revision,
not binary rebuild) and are listed rather than failed.
"""
import ast,hashlib,json,pathlib,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SNAP=ROOT/'evidence/harness-snapshots/pre-v1.3'
BUILD=ROOT/'build/kernel-v2/build-manifest.json'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def main_body(path):
 tree=ast.parse(pathlib.Path(path).read_text(encoding='utf8'));return next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
def find(node,predicate):return [n for n in ast.walk(node) if predicate(n)]

class MeasurementPath(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  if not (SNAP/'manifest.json').exists():raise unittest.SkipTest('pre-v1.3 harness snapshot unavailable')
  cls.manifest=json.loads((SNAP/'manifest.json').read_text(encoding='utf8'))
  cls.old=main_body(SNAP/'scripts/run_experiments.py');cls.new=main_body(ROOT/'scripts/run_experiments.py')
 def test_snapshot_matches_its_manifest(self):
  for item in self.manifest['files']:
   with self.subTest(path=item['path']):self.assertEqual(sha(SNAP/item['path']),item['snapshot_sha256'])
 def test_client_byte_identical(self):
  self.assertEqual(sha(ROOT/'scripts/persistent_benchmark.py'),self.manifest['roles']['client']['sha256'])
 def test_warm_function_ast_identical(self):
  pick=lambda tree:[ast.dump(n) for n in find(tree,lambda n:isinstance(n,ast.FunctionDef) and n.name=='warm')]
  old,new=pick(self.old),pick(self.new);self.assertEqual(len(old),1);self.assertEqual(old,new)
 def test_measured_request_loop_ast_identical(self):
  pick=lambda tree:[ast.dump(n) for n in find(tree,lambda n:isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='r' and isinstance(n.iter,ast.Name) and n.iter.id=='session_rows')]
  old,new=pick(self.old),pick(self.new);self.assertEqual(len(old),1);self.assertEqual(old,new)
 def test_session_warmup_schedule_and_pairing_identical(self):
  module=lambda p:ast.parse(pathlib.Path(p).read_text(encoding='utf8'))
  for name in ('equivalent','append','token_hash','rows'):
   pick=lambda tree:[ast.dump(n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name]
   with self.subTest(function=name):self.assertEqual(pick(module(SNAP/'scripts/run_experiments.py')),pick(module(ROOT/'scripts/run_experiments.py')))
  warm_loop=lambda tree:[ast.dump(n) for n in find(tree,lambda n:isinstance(n,ast.If) and 'tile-selection' in ast.dump(n.test) and any(isinstance(x,ast.For) for x in n.body))]
  self.assertEqual(warm_loop(self.old),warm_loop(self.new))

class BuildInputs(unittest.TestCase):
 def test_non_python_build_inputs_unchanged(self):
  if not BUILD.exists():raise unittest.SkipTest('kernel-v2 build manifest unavailable on this machine')
  build=json.loads(BUILD.read_text(encoding='utf8'))
  self.assertEqual(sha(BUILD),'099f61fc5dce92e4e6459a834bb7d982a6e15244677894dccc1759654407ee6c')
  self.assertEqual(sha(BUILD.parent/'Release/benchmark_server.exe'),build['executables']['Release/benchmark_server.exe'])
  inference={k:v for k,v in build['source_sha256'].items() if not k.endswith('.py')}
  self.assertTrue(any(k.startswith('src/') for k in inference))
  changed=[k for k,v in inference.items() if sha(ROOT/k)!=v];self.assertEqual(changed,[])

if __name__=='__main__':unittest.main()
