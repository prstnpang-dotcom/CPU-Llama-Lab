import argparse, subprocess, json, hashlib, random, sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--suite',choices=['tiny'],default='tiny');p.add_argument('--out',required=True);p.add_argument('--exe',default='build/release/Release/cpu_llama.exe');a=p.parse_args()
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
exe=Path(a.exe).resolve();records=[]
def run(data,expected=None):
 q=subprocess.run([str(exe),'matmul'],input=data,text=True,capture_output=True,timeout=15)
 ok=q.returncode!=0 if expected is None else q.returncode==0 and json.loads(q.stdout)==expected
 records.append(dict(input=data,expected=expected,exit=q.returncode,stdout=q.stdout,stderr=q.stderr,passed=ok));return ok
ok=run('2 3 2 1 2 3 4 5 6 7 8 9 10 11 12',[58,64,139,154])
rng=random.Random(20261203)
for m,k,n in [(1,1,1),(2,7,3),(3,2,4),(5,11,7)]:
 x=[[rng.randint(-5,5) for _ in range(k)] for _ in range(m)];y=[[rng.randint(-5,5) for _ in range(n)] for _ in range(k)]
 expected=[sum(x[i][t]*y[t][j] for t in range(k)) for i in range(m) for j in range(n)]
 data=' '.join(map(str,[m,k,n]+sum(x,[])+sum(y,[])));ok=run(data,expected) and ok
for bad in ['1 1 1 3e38 3e38','0 1 1','-1 2 3','4097 1 1','1 1 1 2','1 1 1 2 3 garbage','18446744073709551615 2 2']:
 ok=run(bad) and ok
sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['src','include','tests','scripts'] for p in Path(folder).rglob('*') if p.is_file() and '__pycache__' not in str(p)}
report=dict(status='PASS' if ok else 'FAIL',exe_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),source_sha256=sources,records=records,scope='integer-valued FP32 matmul; no real model')
(out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(report['status']);sys.exit(0 if ok else 1)
