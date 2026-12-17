"""Figures derived from a gated formal analysis report; does not run inference."""
import argparse,csv,hashlib,json,pathlib,platform,sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--report',required=True);p.add_argument('--out',required=True);a=p.parse_args();source=pathlib.Path(a.report);report=json.loads(source.read_text());out=pathlib.Path(a.out)
 if report.get('status')!='PASS' or report.get('phase')!='formal' or not report.get('freeze_sha256'):raise ValueError('requires gated formal main analysis')
 if out.exists():raise ValueError('refusing overwrite figures')
 out.mkdir(parents=True);results=sorted(report['results'],key=lambda r:(r['L'],r['O']));labels=[f"L{r['L']} / O{r['O']}" for r in results];colors=['#707a89','#387e9a','#b65240'];variants=['B10/B00','B01/B00','B11/B00'];table=[]
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
 fig,ax=plt.subplots(figsize=(8.4,4.8),layout='constrained')
 for k,(variant,color) in enumerate(zip(variants,colors)):
  estimates=[r['comparisons'][variant]['paired_geometric_speedup'] for r in results];ci=[r['comparisons'][variant]['ci95'] for r in results];positions=[i+(k-1)*.2 for i in range(len(results))]
  ax.scatter(positions,estimates,color=color,label=variant);ax.vlines(positions,[c[0] for c in ci],[c[1] for c in ci],color=color,linewidth=1.2)
  for r,x,c in zip(results,estimates,ci):table.append(dict(L=r['L'],O=r['O'],comparison=variant,speedup=x,ci_low=c[0],ci_high=c[1]))
 ax.axhline(1,color='black',linewidth=1);ax.axhline(1.05,color='gray',linewidth=.8,linestyle=':');ax.set_xticks(range(len(labels)),labels);ax.set_ylabel('Paired geometric speed ratio (baseline / path)');ax.set_title('Workspace and blocked-kernel effects by workload');ax.legend(frameon=False);ax.grid(axis='y',alpha=.2);fig.savefig(out/'workload-speedups.png',dpi=200);plt.close(fig)
 primary=next(r for r in results if r['primary_endpoint']);entry=primary['comparisons']['B11/B00'];names=list(entry['per_session']);values=list(entry['per_session'].values());fig,ax=plt.subplots(figsize=(6.8,3.8),layout='constrained');ax.bar(names,values,color='#b65240',width=.55);ax.axhline(1,color='black',linewidth=1);ax.set_ylabel('Paired geometric speed ratio');ax.set_title('Primary L128 / O128 result by recorded session');ax.grid(axis='y',alpha=.2);fig.savefig(out/'primary-sessions.png',dpi=200);plt.close(fig)
 interactions=[r['interaction_log_latency'] for r in results];fig,ax=plt.subplots(figsize=(8.4,3.8),layout='constrained');ax.scatter(range(len(results)),[r['estimate'] for r in interactions],color='#387e9a');ax.vlines(range(len(results)),[r['ci95'][0] for r in interactions],[r['ci95'][1] for r in interactions],color='#387e9a');ax.axhline(0,color='black',linewidth=1);ax.set_xticks(range(len(labels)),labels);ax.set_ylabel('Log-latency interaction');ax.set_title('W x K interaction: negative values favor the combination');ax.grid(axis='y',alpha=.2);fig.savefig(out/'interaction.png',dpi=200);plt.close(fig)
 with (out/'plotted-values.csv').open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=list(table[0]));writer.writeheader();writer.writerows(table)
 metadata=dict(source_report_sha256=sha(source),freeze_sha256=report['freeze_sha256'],script_sha256=sha(__file__),python_executable=sys.executable,python_version=platform.python_version(),matplotlib_version=matplotlib.__version__,outputs={f.name:sha(f) for f in out.iterdir() if f.is_file()},caption_scope='Article bootstrap95% intervals conditional on observed sessions/device; secondary intervals exploratory and not simultaneous;1.05 is a practical reference, not an achieved target.')
 (out/'provenance.json').write_text(json.dumps(metadata,indent=2));print('FIGURES_CREATED',str(out))
if __name__=='__main__':main()
