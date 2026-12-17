"""Create an immutable candidate freeze. Separate reviewer authorization is mandatory."""
import argparse,hashlib,itertools,json,pathlib,random
from make_schedule import make_schedule
from formal_gate import sha,MODE
from run_policy import AMENDMENT_PATH,TIMEOUT_POLICY

def object_hash(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--study-kind',choices=['main','mechanism'],required=True);p.add_argument('--selection',required=True);p.add_argument('--budget',required=True);p.add_argument('--correctness',required=True);p.add_argument('--build-manifest',default='build/kernel-v2/build-manifest.json');p.add_argument('--manifest',default='data/manifests/wikitext-v1/manifest.json');p.add_argument('--out',required=True);a=p.parse_args();out=pathlib.Path(a.out)
 if out.exists():raise ValueError('refusing overwrite frozen study')
 selection=json.loads(pathlib.Path(a.selection).read_text());budget=json.loads(pathlib.Path(a.budget).read_text());acceptance=json.loads(pathlib.Path(a.correctness).read_text());build=json.loads(pathlib.Path(a.build_manifest).read_text());manifest=json.loads(pathlib.Path(a.manifest).read_text());weights_path=pathlib.Path('models/smollm2-fp32/manifest.json');weights=json.loads(weights_path.read_text());exe=pathlib.Path(a.build_manifest).parent/'Release/benchmark_server.exe'
 if any(x.get('status')!='PASS' for x in (selection,budget,acceptance,build)):raise ValueError('prerequisite not PASS')
 if acceptance.get('exe_hash')!=sha(exe) or build['executables'].get('Release/benchmark_server.exe')!=sha(exe):raise ValueError('accepted server differs from build')
 tile=selection['selected_tile'];mechanism=a.study_kind=='mechanism';design='mechanism' if mechanism else budget['selected_design']
 if mechanism:
  docs=sorted(manifest['formal'],key=lambda d:(d['doc_hash'],d['id']))[:6];shapes=[(32,32),(128,32)];rows=[];rng=random.Random(20261203)
  for s in ['session-1','session-2','session-3']:
   blocks=list(itertools.product(docs,shapes));rng.shuffle(blocks)
   for b,(doc,(l,o)) in enumerate(blocks):
    order=['A','B00'] if b%2==0 else ['B00','A']
    for pos,v in enumerate(order):rows.append(dict(doc_id=doc['id'],doc_hash=doc['doc_hash'],session_id=s,L=l,O=o,variant=v,position_in_block=pos,block_id=f'{s}-{b}',warmup=False,numerical_mode=MODE))
 else:
  rows=make_schedule(manifest,'draft-formal',design);docs=manifest['formal'][:30 if design=='full' else 15];shapes=list(itertools.product((32,128,512) if design=='full' else (32,128),(32,128)))
 for i,r in enumerate(rows):
  r.update(phase='formal',tile=tile,order_index=i);r['run_id']=hashlib.sha256(f'{a.study_kind}|formal|{r["session_id"]}|{r["doc_id"]}|{r["L"]}|{r["O"]}|{r["variant"]}'.encode()).hexdigest()[:24]
 out.mkdir(parents=True);schedule=out/'schedule.jsonl';schedule.write_text(''.join(json.dumps(r)+'\n' for r in rows))
 files=dict(exe=exe,build_manifest=a.build_manifest,model_manifest=weights_path,dataset_manifest=a.manifest,protocol='docs/protocol-v1.1.md',selection_protocol='docs/development-selection-v1.2.md',runner='scripts/run_experiments.py',client='scripts/persistent_benchmark.py',formal_gate='scripts/formal_gate.py',analysis='scripts/analyze.py',formal_analysis='scripts/analyze_formal.py',session_validation='scripts/session_validation.py',schedule=schedule,selection=a.selection,budget=a.budget,correctness_acceptance=a.correctness,tokenizer='models/smollm2-135m/tokenizer.json',tokenizer_config='models/smollm2-135m/tokenizer_config.json',freeze_generator=__file__,doctor='scripts/doctor.py',operational_amendment=AMENDMENT_PATH,run_policy='scripts/run_policy.py')
 if mechanism:files.update(mechanism_analysis='scripts/analyze_mechanism.py',memory_probe='scripts/measure_memory.py')
 identity=dict(exe_hash=sha(exe),build_manifest_hash=sha(a.build_manifest),source_hash=object_hash(build['source_sha256']),git_commit=build['git_commit'],dirty_diff_hash=build['dirty_diff_sha256'],model_hash=weights['weights_sha256'],model_revision=weights['source_revision'],dataset_revision=manifest['revision'],manifest_hash=sha(a.manifest),tokenizer_hash=object_hash(manifest['tokenizer_sha256']),protocol_hash=sha(files['protocol']),runner_hash=sha(files['runner']),analysis_hash=sha(files['analysis']),amendment_hash=sha(files['operational_amendment']),run_policy_hash=sha(files['run_policy']),session_validation_hash=sha(files['session_validation']))
 freeze=dict(schema_version=1,status='FROZEN',study_id=out.name,study_kind=a.study_kind,numerical_mode=MODE,kernel_id='decode-fallback-v2',tile=tile,design=design,expected_rows=len(rows),identity=identity,schedule=dict(path=str(schedule),sha256=sha(schedule)),dataset_manifest=a.manifest,articles=[dict(id=d['id'],doc_hash=d['doc_hash']) for d in docs],shapes=shapes,sessions=['session-1','session-2','session-3'],session_policy=dict(min_cooldown_seconds=600,warmups_per_shape_path=2,restart_policy='whole_session_attempt'),primary_endpoint=dict(L=[32,128] if mechanism else 128,O=32 if mechanism else 128,comparison='B00/A' if mechanism else 'B11/B00',metric='request_ms'),numerical_tolerances=dict(operator_atol=1e-5,operator_rtol=1e-4,logit_atol=1e-4,logit_rtol=1e-3),bound_files=[dict(role=k,path=str(v),sha256=sha(v)) for k,v in files.items()],timeout_seconds=TIMEOUT_POLICY[a.study_kind],operational_amendment_sha256=sha(files['operational_amendment']),authorization='separate independent review required; this file does not authorize execution')
 path=out/'freeze.json';path.write_text(json.dumps(freeze,indent=2));print(json.dumps(dict(freeze=str(path),sha256=sha(path),rows=len(rows),formal_execution_authorized=False)))
if __name__=='__main__':main()
