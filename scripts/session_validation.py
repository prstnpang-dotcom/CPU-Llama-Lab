"""Shared validation of one complete resident-session attempt."""
import json,hashlib,math
from pathlib import Path
from collections import Counter
from datetime import datetime
from run_policy import validate_report_cooldown

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read_rows(path):return [json.loads(s) for s in Path(path).read_text().splitlines() if s.strip()]
def expected_warmups(schedule,stage,manifest,default_tile):
 result=Counter();docs={d['id']:d for d in manifest['development']}
 if stage=='tile-selection':
  for r in schedule:result[(r['L'],r['O'],r['variant'],r.get('tile',default_tile),docs[r['doc_id']]['prefix_hashes'][str(r['L'])])]+=2
 else:
  dev=manifest['development'][0]
  for L,O,variant,tile in {(r['L'],r['O'],r['variant'],r.get('tile',default_tile)) for r in schedule}:result[(L,O,variant,tile,dev['prefix_hashes'][str(L)])]=2
 return result

def validate_session(report_path,schedule,identity,freeze_hash,stage,manifest,min_cooldown=0):
 report_path=Path(report_path);report=json.loads(report_path.read_text());raw=report_path.parent/'raw.jsonl';warm=report_path.parent/'warmups.jsonl'
 if report.get('status')!='PASS' or report.get('identity')!=identity or report.get('freeze_sha256')!=freeze_hash:raise ValueError('session report identity')
 session_ids={r['session_id'] for r in schedule}
 if len(session_ids)!=1 or report.get('session_id') not in session_ids:raise ValueError('session_id mismatch')
 if report.get('raw_sha256')!=sha(raw) or report.get('warmups_sha256')!=sha(warm):raise ValueError('session raw/warmup hash changed')
 data=read_rows(raw);warmups=read_rows(warm);expected={r['run_id']:r for r in schedule}
 if len(data)!=len(expected) or report.get('rows')!=len(data) or {r['run_id'] for r in data}!=set(expected):raise ValueError('session row count/IDs')
 started=datetime.fromisoformat(report['session_start_utc']);ended=datetime.fromisoformat(report['session_end_utc'])
 if started.tzinfo is None or ended.tzinfo is None or ended<started:raise ValueError('session timestamps')
 # v1.3 reports carry an explicit conservative anchor bounded by every known preceding end; legacy reports keep
 # their previous-end semantics but may not omit or predate a known preceding end.
 try:validate_report_cooldown(report,started,min_cooldown,report_path.parent.parent)
 except ValueError as error:raise ValueError('session cooldown mismatch: '+str(error)) from None
 combined=data+warmups
 if sorted(r.get('request_index',-1) for r in combined)!=list(range(1,len(combined)+1)):raise ValueError('request index sequence')
 previous_variant='NONE'
 for r in sorted(combined,key=lambda r:r['request_index']):
  if r.get('previous_variant')!=previous_variant:raise ValueError('previous variant chain')
  previous_variant=r['variant']
 for r in combined:
  if r.get('process_id')!=report.get('process_id') or r.get('attempt_id')!=report.get('attempt_id') or r.get('session_id')!=report['session_id']:raise ValueError('attempt/process changed')
  if r.get('status')!='ok' or any(r.get(k)!=identity[k] for k in ['numerical_mode','kernel_id']):raise ValueError('invalid runtime mode/status')
  timestamp=datetime.fromisoformat(r['timestamp'])
  if not started<=timestamp<=ended:raise ValueError('row outside session interval')
  if r.get('generated_count')!=r['O'] or r.get('decode_calls')!=(0 if r['variant']=='A' else r['O']-1) or r.get('recompute_calls')!=(r['O'] if r['variant']=='A' else 0):raise ValueError('runtime accounting')
  if any(not math.isfinite(r.get(k,float('nan'))) or r[k]<0 for k in ['prefill_ms','decode_ms','request_ms']):raise ValueError('invalid time')
  if r['request_ms']+1e-6<r['prefill_ms']+r['decode_ms']:raise ValueError('timer boundaries')
 for r in data:
  if r.get('kind')!='R':raise ValueError('measurement kind must be R')
  if r.get('correctness_status')!='PASS' or not isinstance(r.get('token_output_hash'),str) or len(r['token_output_hash'])!=64:raise ValueError('missing correctness/token hash')
  if any(r.get(k)!=v for k,v in expected[r['run_id']].items()) or any(r.get(k)!=v for k,v in identity.items()):raise ValueError('accepted condition/identity changed')
 actual=Counter()
 for r in warmups:
  if r.get('kind')!='W' or r.get('warmup') is not True:raise ValueError('invalid warmup kind')
  actual[(r['L'],r['O'],r['variant'],r['tile'],r.get('input_prefix_hash'))]+=1
 if actual!=expected_warmups(schedule,stage,manifest,identity.get('tile',32)) or report.get('warmup_rows')!=len(warmups):raise ValueError('warmup matrix mismatch')
 groups={}
 for r in data:groups.setdefault((r['doc_id'],r['L'],r['O']),set()).add(r['token_output_hash'])
 if any(len(v)!=1 for v in groups.values()) or report.get('token_equivalence') is not True:raise ValueError('token mismatch')
 return report,data
