"""Supporting figures from retained development/diagnostic/mechanism evidence."""
import argparse,csv,hashlib,json,math,pathlib,platform,statistics,sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def load(path):return json.loads(pathlib.Path(path).read_text())
def verified_raw(directory):
 root=pathlib.Path(directory);report=load(root/'report.json');raw=root/'raw.jsonl'
 if report.get('status')!='PASS' or report.get('raw_sha256')!=sha(raw):raise ValueError('raw/report gate mismatch')
 rows=[json.loads(x) for x in raw.read_text().splitlines() if x.strip()]
 if report.get('rows')!=len(rows):raise ValueError('raw/report count mismatch')
 return rows,report,{str(raw):sha(raw),str(root/'report.json'):sha(root/'report.json')}
def finish(out,sources,values,scope):
 (out/'plotted-values.json').write_text(json.dumps(values,indent=2));(out/'provenance.json').write_text(json.dumps(dict(sources=sources,script_sha256=sha(__file__),python_executable=sys.executable,python_version=platform.python_version(),matplotlib_version=matplotlib.__version__,scope=scope,outputs={f.name:sha(f) for f in out.iterdir() if f.is_file()}),indent=2))
def main():
 p=argparse.ArgumentParser();p.add_argument('kind',choices=['development','margins','mechanism']);p.add_argument('--out',required=True);p.add_argument('--selection',default='results/derived/tile-selection-v1/report.json');p.add_argument('--tile-raw-dir',default='results/tile-selection-v1');p.add_argument('--micro-dir',default='results/micro-kernel-v1');p.add_argument('--margin-report',default='evidence/numerical-margin-kernel-v2/report.json');p.add_argument('--mechanism-report');p.add_argument('--memory-dir');a=p.parse_args();out=pathlib.Path(a.out)
 if out.exists():raise ValueError('refusing overwrite figures')
 out.mkdir(parents=True);plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
 if a.kind=='development':
  rows,report,sources=verified_raw(a.tile_raw_dir);selection=load(a.selection)
  if selection.get('status')!='PASS' or selection['raw_sha256']!=report['raw_sha256'] or len(rows)!=36:raise ValueError('selection binding mismatch')
  sources[a.selection]=sha(a.selection);docs=sorted({r['doc_id'] for r in rows});times={(r['doc_id'],r['tile']):r['request_ms'] for r in rows};tile=selection['selected_tile'];ratios=[[times[d,t]/times[d,tile] for t in (16,32,64)] for d in docs];fig,ax=plt.subplots(figsize=(6.8,3.8),layout='constrained')
  for values in ratios:ax.plot([16,32,64],values,color='#b9c4ca',alpha=.65,marker='o',markersize=3)
  geometric=[math.exp(statistics.mean(math.log(v[i]) for v in ratios)) for i in range(3)];ax.plot([16,32,64],geometric,color='#b65240',linewidth=2,marker='o',label='Equal-article geometric mean');ax.axhline(1.01,color='gray',linestyle=':');ax.set_xticks([16,32,64]);ax.set_xlabel('Tile');ax.set_ylabel('Request time / selected-tile time');ax.set_title('Development B11 tile selection (L128 / O128)');ax.legend(frameon=False);fig.savefig(out/'tile-selection.png',dpi=200);plt.close(fig)
  micro,_,micro_sources=verified_raw(a.micro_dir);sources.update(micro_sources);cells=[r for r in micro if r['M']==1 and r['K']==576 and r['N']==49152];categories={'Baseline':lambda r:not r['tiled'],'Old K: per-call':lambda r:r['tiled'] and r['tile']==tile and r['kernel_id']=='legacy-tiled-v1' and r['scratch']=='per-call','Old K: retained':lambda r:r['tiled'] and r['tile']==tile and r['kernel_id']=='legacy-tiled-v1' and r['scratch']=='retained','New K: fallback':lambda r:r['tiled'] and r['tile']==tile and r['kernel_id']=='decode-fallback-v2'};values={name:[r['ms'] for r in cells if check(r)] for name,check in categories.items()}
  if any(len(v)!=5 for v in values.values()) or any(r['exact_equal'] is not True for r in micro):raise ValueError('micro conditions incomplete')
  fig,ax=plt.subplots(figsize=(7.4,3.8),layout='constrained');ax.bar(list(values),[statistics.mean(v) for v in values.values()],color=['#707a89','#b65240','#a77a56','#387e9a'])
  for i,v in enumerate(values.values()):ax.scatter([i]*len(v),v,color='black',s=12)
  ax.set_ylabel('Milliseconds');ax.set_title('M1 vocabulary projection: five observed repetitions');fig.savefig(out/'micro-m1.png',dpi=200);plt.close(fig);finish(out,sources,dict(tile_ratios=ratios,article_order=docs,tiles=[16,32,64],geometric_ratios=geometric,micro_ms=values),'Development selection and mechanism microbenchmark; not formal speedups; dots are repetitions, not independent articles.')
 elif a.kind=='margins':
  report=load(a.margin_report)
  if report.get('status')!='PASS':raise ValueError('margin diagnostic failed')
  # B00 length128 avoids plotting the same positions four times and nested32-prefix duplicates.
  selected=[r for r in report['records'] if r['variant']=='B00' and len(r['positions'])==128];fig,ax=plt.subplots(figsize=(6.4,4.6),layout='constrained');plotted=[]
  for r in selected:
   x=[2*v['epsilon'] for v in r['positions']];y=[v['top2_margin'] for v in r['positions']]
   if any(v<=0 for v in x+y):raise ValueError('nonpositive log-axis diagnostic')
   ax.scatter(x,y,s=12,alpha=.65,label=r['fixture']);plotted.append(dict(fixture=r['fixture'],twice_epsilon=x,margin=y))
  limits=ax.get_xlim();ax.plot(limits,limits,color='black',linestyle='--',label='margin = 2 epsilon');ax.set_xscale('log');ax.set_yscale('log');ax.set_xlabel('2 x max absolute logit error');ax.set_ylabel('Reference top-two margin');ax.set_title('Fixed-prefix argmax diagnostic: four development texts');ax.legend(frameon=False,fontsize=8);fig.savefig(out/'epsilon-margin.png',dpi=200);plt.close(fig);finish(out,{a.margin_report:sha(a.margin_report)},plotted,'B00, four128-token original AI-assisted development texts; correlated positions, no independence claim; full32/128 x4paths remain in the source diagnostic.')
 else:
  if not a.mechanism_report or not a.memory_dir:p.error('mechanism requires --mechanism-report and --memory-dir')
  report=load(a.mechanism_report);rows,mem,sources=verified_raw(a.memory_dir)
  if report.get('status')!='PASS' or report.get('study_kind')!='mechanism' or report.get('freeze_sha256')!=mem.get('freeze_sha256'):raise ValueError('mechanism/memory freeze mismatch')
  sources[a.mechanism_report]=sha(a.mechanism_report);entries=report['results'];fig,ax=plt.subplots(figsize=(5.8,3.5),layout='constrained');x=[r['L'] for r in entries];ax.scatter(x,[r['paired_geometric_speedup_B00_over_A'] for r in entries],color='#387e9a');ax.vlines(x,[r['ci95'][0] for r in entries],[r['ci95'][1] for r in entries],color='#387e9a');ax.axhline(1,color='black');ax.set_xticks(x);ax.set_xlabel('Prompt length (O32)');ax.set_ylabel('End-to-end speed ratio (A time / B00 time)');ax.set_title('Recomputation vs batched prefill + cached decode');fig.savefig(out/'cache-mechanism.png',dpi=200);plt.close(fig)
  rows=sorted(rows,key=lambda r:(r['L'],r['variant']));labels=[f"L{r['L']} {r['variant']}" for r in rows];fig,axes=plt.subplots(1,2,figsize=(9.2,3.8),layout='constrained')
  for k,key in enumerate(('kv_active_bytes','kv_capacity_bytes')):axes[0].bar([i+(k-.5)*.3 for i in range(4)],[r[key]/2**20 for r in rows],width=.3,label=key.replace('kv_','').replace('_bytes',''))
  axes[0].set_xticks(range(4),labels,rotation=20);axes[0].set_ylabel('MiB');axes[0].set_title('Logical KV vs reserved capacity');axes[0].legend(frameon=False);axes[0].set_ylim(0,max(r['kv_capacity_bytes']/2**20 for r in rows)*1.3)
  for k,key in enumerate(('load_peak_working_set_bytes','peak_working_set_bytes')):axes[1].bar([i+(k-.5)*.3 for i in range(4)],[r[key]/2**20 for r in rows],width=.3,label='After load' if k==0 else 'After request')
  axes[1].set_xticks(range(4),labels,rotation=20);axes[1].set_ylabel('MiB');axes[1].set_title('Fresh-process peak working set');axes[1].legend(frameon=False);axes[1].set_ylim(0,max(r['peak_working_set_bytes']/2**20 for r in rows)*1.3);fig.savefig(out/'cache-memory.png',dpi=200);plt.close(fig);finish(out,sources,dict(mechanism=entries,memory=rows),'E2 six-article paired study; memory is one separate article and one fresh process per path/shape; engine reserves unused KV for A. Memory bars are observations, not uncertainty intervals.')
 print('FIGURES_CREATED',str(out))
if __name__=='__main__':main()
