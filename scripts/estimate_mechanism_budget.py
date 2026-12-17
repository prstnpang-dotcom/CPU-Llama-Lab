"""E2 development feasibility estimate. Never changes the72-request design automatically."""
import argparse,json,math,pathlib
from formal_gate import sha
from analyze import check_run_report,check_schedule
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',required=True);p.add_argument('--schedule',required=True);p.add_argument('--out',required=True);a=p.parse_args();raw=pathlib.Path(a.raw);report=json.loads((raw.parent/'report.json').read_text());rows=[json.loads(x) for x in raw.read_text().splitlines() if x.strip()];schedule=[json.loads(x) for x in pathlib.Path(a.schedule).read_text().splitlines() if x.strip()]
 check_run_report(rows,report,sha(raw));check_schedule(rows,schedule)
 expected={(d,l,v) for d in {r['doc_id'] for r in rows} for l in (32,128) for v in ('A','B00')};keys={(r['doc_id'],r['L'],r['variant']) for r in rows}
 if len(rows)!=8 or len(expected)!=8 or keys!=expected:raise ValueError('expected8 complete mechanism-pilot cells')
 maximum={}
 for r in rows:
  if r.get('phase')!='pilot' or r.get('O')!=32 or r.get('status')!='ok' or r.get('generated_count')!=32 or r.get('decode_calls')!=(0 if r['variant']=='A' else 31) or r.get('recompute_calls')!=(32 if r['variant']=='A' else 0):raise ValueError('invalid mechanism accounting')
  if not math.isfinite(r['request_ms']) or r['request_ms']<=0:raise ValueError('invalid time')
  key=(r['L'],r['variant']);maximum[key]=max(maximum.get(key,0),r['request_ms'])
 costs=[report['initialization_ms'],report['warmup_total_ms']]
 if any(not math.isfinite(c) or c<0 for c in costs):raise ValueError('invalid overhead')
 request=18*sum(maximum.values())/1000;overhead=3*sum(costs)/1000;total=1.2*(request+overhead)+1200
 result=dict(status='PASS',selected_design='mechanism',expected_rows=72,request_seconds=request,initialization_and_warmup_seconds=overhead,operational_allowance_seconds=.2*(request+overhead),cooldown_seconds=1200,total_seconds=total,identity=report['identity'],raw_sha256=sha(raw),report_sha256=sha(raw.parent/'report.json'),script_sha256=sha(__file__),scope='development max-of-two feasibility estimate, not statistical upper bound; no automatic E2 scope reduction')
 out=pathlib.Path(a.out)
 if out.exists():raise ValueError('refusing overwrite')
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
