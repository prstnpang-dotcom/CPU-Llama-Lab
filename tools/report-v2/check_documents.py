"""Verify only document provenance and layout structure; never invoke the engine."""
import hashlib,json,re,sys
from datetime import datetime,timezone
from pathlib import Path
import fitz

R=Path(__file__).resolve().parents[2]
E=R/'evidence/report-v2'
def read(p): return json.loads((R/p).read_text(encoding='utf8'))
def sha(p): return hashlib.sha256((R/p).read_bytes()).hexdigest()
def save(name,value):
    with (E/name).open('x',encoding='utf8') as f: json.dump(value,f,indent=2)

old=read('evidence/final/manifest.json')
assert len(old['files'])==100
assert all(sha(p)==v for p,v in old['files'].items()),'Original accepted content changed'
ex=read('evidence/report-v2/examples.json')
assert sha('tools/report-v2/compute_examples.py')==ex['script_sha256']
inputs={p.replace('\\','/'):v for p,v in ex['inputs'].items()}
extra=[
 'results/main-formal-v1/accepted_sessions.json',
 'results/derived/main-formal/report.json',
 'evidence/numerical-margin-kernel-v2/report.json',
 'evidence/verification/formal-analysis-recompute/comparison.json',
 'results/derived/mechanism-formal/report.json',
 'results/mechanism-memory-v1/raw.jsonl',
 'docs/figures/main-formal/workload-speedups.png',
 'docs/reviews/2026-12-06/final-delivery-acceptance.json',
 'evidence/report-v2/examples.json',
 'tools/report-v2/compute_examples.py',
 'tools/report-v2/build_report.py',
]
for p in extra: inputs[p]=sha(p)
assert all(sha(p)==v for p,v in inputs.items())
save('input-provenance.json',dict(status='PASS',scope='Bindings for every directly read empirical input to explanatory arithmetic/report assembly; all other old artifacts remain bound by original manifest.',files=inputs,original_file_count=100,original_manifest_sha256=sha('evidence/final/manifest.json'),checked_utc=datetime.now(timezone.utc).isoformat()))

docs={}
for name,count in [('report',13),('summary',1)]:
    stem=f'docs/report-v2/{name}'
    pdf=fitz.open(R/(stem+'.pdf'))
    assert len(pdf)==count
    log=(R/(stem+'.log')).read_text(encoding='utf8',errors='replace')
    assert not re.search(r'Overfull|undefined references|Missing character|LaTeX Error',log)
    pages=[]
    for i,p in enumerate(pdf):
        words=p.get_text('words'); assert len(words)>150
        outside=[w for w in words if w[0]<-1 or w[1]<-1 or w[2]>p.rect.width+1 or w[3]>p.rect.height+1]
        assert not outside, f'{name} page {i+1}: text outside page'
        image_path=f'evidence/report-v2/pages/{"page" if name=="report" else "summary"}-{i+1}.png'
        pages.append(dict(page=i+1,words=len(words),text_outside_page=0,render_sha256=sha(image_path)))
    text='\n'.join(p.get_text() for p in pdf)
    assert '0.9942916653' in text and '0.9875875436' in text and '1.0008510795' in text
    if name=='report':
        for n in range(1,26): assert f'({n})' in text
        for n in range(1,13): assert f'[{n}]' in text
        assert all(s in text for s in ['2,903,040','7,326,720','0.5741107','1.0101','46,080'])
    docs[name]=dict(pages=pages,pdf_sha256=sha(stem+'.pdf'),tex_sha256=sha(stem+'.tex'),log_sha256=sha(stem+'.log'))
save('document-checks.json',dict(status='PASS',scope='Document structural/provenance checks only; visual and mathematical review are separate.',python=sys.version,pymupdf=fitz.VersionBind,script_sha256=sha('tools/report-v2/check_documents.py'),old100unchanged=True,documents=docs))
print(json.dumps(dict(status='PASS',old_files=100,report_pages=13,summary_pages=1,equations=25,references=12)))
