"""Synthetic accepted-attempt validation, not formal inference."""
import json,pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from analyze_formal import collect,validate_accepted
from analyze import IDENTITY
from formal_gate import sha
from test_analysis import fixture
class AcceptedTests(unittest.TestCase):
 def build(self,root):
  rows=fixture();sessions=['session-1','session-2','session-3'];mapping={};ordered=[]
  for i,s in enumerate(sessions):
   group=[r for r in rows if r['session_id']==str(i)]
   for r in group:r.update(phase='formal',session_id=s,attempt_id=f'attempt{i}',process_id=100+i,freeze_sha256='freeze',kernel_id='v2',order_index=len(ordered));ordered.append(r)
   raw=root/f'{s}.jsonl';raw.write_text(''.join(json.dumps(r)+'\n' for r in group));report=dict(status='PASS',rows=len(group),raw_sha256=sha(raw),token_equivalence=True,identity={k:group[0][k] for k in IDENTITY},session_id=s,attempt_id=f'attempt{i}',process_id=100+i,freeze_sha256='freeze',numerical_mode=group[0]['numerical_mode'],kernel_id='v2',session_start_utc=f'2026-12-04T0{i}:00:00+00:00',session_end_utc=f'2026-12-04T0{i}:10:00+00:00',cooldown_seconds=3000,prev_session_end_utc=f'2026-12-04T0{i-1}:10:00+00:00' if i else None);p=root/f'{s}.json';p.write_text(json.dumps(report));mapping[s]=dict(raw=str(raw),report=str(p))
  schedule=root/'schedule';schedule.write_text(''.join(json.dumps(r)+'\n' for r in ordered));f=dict(sessions=sessions,expected_rows=len(rows),identity={k:rows[0][k] for k in IDENTITY},numerical_mode=rows[0]['numerical_mode'],kernel_id='v2',schedule=dict(path=str(schedule)))
  return f,dict(status='PASS',freeze_sha256='freeze',accepted_sessions=mapping)
 def test_complete(self):
  with tempfile.TemporaryDirectory() as d:
   f,a=self.build(pathlib.Path(d));self.assertEqual(len(collect(f,'freeze',a)),360)
 def test_incomplete_or_cooling(self):
  for field,value in [('status','RUNNING'),('cooldown_seconds',599),('cooldown_seconds',None),('cooldown_seconds',float('nan')),('cooldown_seconds','3000'),('attempt_id','attempt0'),('freeze_sha256','wrong')]:
   with tempfile.TemporaryDirectory() as d:
    f,a=self.build(pathlib.Path(d));p=pathlib.Path(a['accepted_sessions']['session-2']['report']);r=json.loads(p.read_text());r[field]=value;p.write_text(json.dumps(r))
    with self.subTest(field=field),self.assertRaises(ValueError):collect(f,'freeze',a)
 def test_shared_validator_three_sessions(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);f,a=self.build(root);manifest=root/'data.json';manifest.write_text(json.dumps(dict(development=[dict(id='dev',prefix_hashes={'128':'prefix'})])));f.update(study_kind='main',dataset_manifest=str(manifest))
   for si,session in enumerate(f['sessions']):
    paths=a['accepted_sessions'][session];report=json.loads(pathlib.Path(paths['report']).read_text());data=[json.loads(x) for x in pathlib.Path(paths['raw']).read_text().splitlines()];warm=[];folder=root/session;folder.mkdir();report['identity']['kernel_id']='v2'
    for v in ('B00','B10','B01','B11'):
     for _ in range(2):warm.append(dict(data[0],variant=v,kind='W',warmup=True,input_prefix_hash='prefix'))
    previous='NONE'
    for i,row in enumerate(warm+data):row.update(timestamp=f'2026-12-04T0{si}:01:00+00:00',request_index=i+1,previous_variant=previous,recompute_calls=0,token_output_hash='a'*64);previous=row['variant']
    for row in data:row['kind']='R'
    for name,values in [('raw.jsonl',data),('warmups.jsonl',warm)]: (folder/name).write_text(''.join(json.dumps(r)+'\n' for r in values))
    report.update(raw_sha256=sha(folder/'raw.jsonl'),warmups_sha256=sha(folder/'warmups.jsonl'),warmup_rows=8,prev_attempt_end_utc=report['prev_session_end_utc']);(folder/'report.json').write_text(json.dumps(report));a['accepted_sessions'][session]=dict(raw=str(folder/'raw.jsonl'),report=str(folder/'report.json'))
   # The schedule is conditions only, as in the real runner.
   p=pathlib.Path(f['schedule']['path']);schedule=[json.loads(x) for x in p.read_text().splitlines()];keep=['run_id','phase','doc_id','doc_hash','session_id','L','O','variant','order_index','warmup','numerical_mode']
   p.write_text(''.join(json.dumps({k:r[k] for k in keep})+'\n' for r in schedule))
   self.assertEqual(len(validate_accepted(f,'freeze',a)),360)
   reportpath=pathlib.Path(a['accepted_sessions']['session-2']['report']);report=json.loads(reportpath.read_text());warm=reportpath.parent/'warmups.jsonl';values=warm.read_text().splitlines()[:-1];warm.write_text('\n'.join(values)+'\n');report.update(warmup_rows=7,warmups_sha256=sha(warm));reportpath.write_text(json.dumps(report))
   with self.assertRaises(ValueError):validate_accepted(f,'freeze',a)
if __name__=='__main__':unittest.main()
