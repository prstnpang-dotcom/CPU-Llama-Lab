"""Pre-result long-pilot budget rule; max of two is not a statistical upper bound."""
import argparse,hashlib,itertools,json,math,pathlib
from analyze import validate,check_schedule,check_run_report

def choose_design(total_seconds):return 'reduced' if total_seconds>86400 else 'full'

def estimate(rows,initialization_ms,warmup_total_ms):
 clean,groups,docs,sessions,shapes=validate(rows)
 if len(clean)!=48 or len(docs)!=2 or len(sessions)!=1 or set(shapes)!=set(itertools.product((32,128,512),(32,128))):raise ValueError('expected complete48-row long pilot')
 for value in (initialization_ms,warmup_total_ms):
  if type(value) not in (int,float) or not math.isfinite(value) or value<0:raise ValueError('invalid initialization/warmup cost')
 maximum={}
 for row in clean:
  key=(row['L'],row['O'],row['variant']);maximum[key]=max(maximum.get(key,0),row['request_ms'])
 def budget(n,lengths):
  request_ms=n*3*sum(v for (l,o,p),v in maximum.items() if l in lengths)
  overhead_ms=3*(initialization_ms+warmup_total_ms)
  return dict(request_seconds=request_ms/1000,initialization_and_warmup_seconds=overhead_ms/1000,operational_allowance_seconds=.2*(request_ms+overhead_ms)/1000,cooldown_seconds=1200,total_seconds=1.2*(request_ms+overhead_ms)/1000+1200)
 full=budget(30,(32,128,512));reduced=budget(15,(32,128))
 return dict(status='PASS',selected_design=choose_design(full['total_seconds']),full=full,reduced=reduced,scope='development budget only; maximum of two articles is not a statistical bound; reduced overhead conservatively retains all-shape warmup cost')
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',required=True);p.add_argument('--schedule',required=True);p.add_argument('--out',required=True);a=p.parse_args();raw=pathlib.Path(a.raw);report=json.loads((raw.parent/'report.json').read_text());rows=[json.loads(x) for x in raw.read_text().splitlines() if x.strip()];schedule=[json.loads(x) for x in pathlib.Path(a.schedule).read_text().splitlines() if x.strip()];digest=hashlib.sha256(raw.read_bytes()).hexdigest()
 check_run_report(rows,report,digest);check_schedule(rows,schedule)
 # initialization_ms includes model load once; do not add load_ms again.
 result=estimate(rows,report['initialization_ms'],report['warmup_total_ms']);result.update(identity=report['identity'],raw_sha256=digest,report_sha256=hashlib.sha256((raw.parent/'report.json').read_bytes()).hexdigest(),script_sha256=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest());out=pathlib.Path(a.out)
 if out.exists():raise ValueError('refusing overwrite')
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
