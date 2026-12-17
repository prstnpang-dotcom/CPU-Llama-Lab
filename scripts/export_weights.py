"""Export stored checkpoint values to explicit little-endian FP32; no quantization."""
import argparse, hashlib, json, pathlib, struct
import numpy as np
from safetensors import safe_open


def verify_export(out):
    """Validate the authoritative manifest AND the index consumed by C++."""
    m=json.loads((out/'manifest.json').read_text(encoding='utf8'))
    if (m['schema_version'],m['dtype'],m['byte_order'],m['weights_file'])!=(1,'float32','little','weights.bin'):
        raise ValueError('unsupported manifest schema/type')
    if m['source_sha256']!='5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c': raise ValueError('unrecognized source')
    if m.get('source_revision')!='5a33ba103645800d7b3790c4448546c1b73efc71': raise ValueError('unrecognized revision')
    if m.get('weights_sha256')!='2d9fbf971d7e10ddf4f2be6d2a34db7cfffaaa54fc01c56f19edefa9e1acae25': raise ValueError('unexpected exported weights digest')
    required={'hidden_size':576,'num_hidden_layers':30,'num_attention_heads':9,'num_key_value_heads':3,'intermediate_size':1536,'vocab_size':49152,'rope_theta':100000,'rms_norm_eps':1e-5,'rope_interleaved':False,'tie_word_embeddings':True}
    if any(m['config'].get(k)!=v for k,v in required.items()): raise ValueError('incompatible model config')
    expected=[]; names=set(); offset=0
    with (out/'weights.bin').open('rb') as f:
        for t in m['tensors']:
            shape=t['shape'];name=t['name']
            if name in names or not shape or any(type(x)!=int or x<=0 for x in shape): raise ValueError('duplicate/invalid tensor')
            names.add(name)
            count=1
            for d in shape: count*=d
            if t['offset']!=offset or t['nbytes']!=count*4: raise ValueError('invalid tensor range')
            data=f.read(t['nbytes'])
            if len(data)!=t['nbytes'] or hashlib.sha256(data).hexdigest()!=t['sha256']: raise ValueError('block hash mismatch')
            expected.append(' '.join(map(str,[name,len(shape),*shape,offset,len(data)])))
            offset+=len(data)
        if f.read(1): raise ValueError('trailing weight data')
    if (out/'index.txt').read_text().splitlines()!=expected: raise ValueError('index differs from manifest')
    if hashlib.sha256((out/'weights.bin').read_bytes()).hexdigest()!=m['weights_sha256']: raise ValueError('whole-file hash mismatch')
    print(json.dumps({'status':'EXPORT_VERIFIED','tensors':len(names),'bytes':offset}))

def main():
    p=argparse.ArgumentParser(); p.add_argument('--model-dir'); p.add_argument('--out',required=True); p.add_argument('--verify-only',action='store_true'); a=p.parse_args()
    if a.verify_only:
        verify_export(pathlib.Path(a.out)); return
    if not a.model_dir: p.error('--model-dir is required for export')
    source=pathlib.Path(a.model_dir); out=pathlib.Path(a.out)
    expected='5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c'
    if hashlib.sha256((source/'model.safetensors').read_bytes()).hexdigest()!=expected:
        raise ValueError('Checkpoint hash differs from pinned SmolLM2 source')
    if hashlib.sha256((source/'config.json').read_bytes()).hexdigest()!='8eb740e8bbe4cff95ea7b4588d17a2432deb16e8075bc5828ff7ba9be94d982a':
        raise ValueError('Config differs from pinned source')
    out.mkdir(parents=True,exist_ok=True)
    tensors=[]; index=[]; offset=0
    with safe_open(source/'model.safetensors',framework='pt',device='cpu') as f, (out/'weights.bin').open('wb') as b:
        for name in sorted(f.keys()):
            t=f.get_tensor(name).float().contiguous().numpy().astype('<f4',copy=False)
            if not np.isfinite(t).all(): raise ValueError('nonfinite weight '+name)
            data=t.tobytes(); b.write(data)
            tensors.append(dict(name=name,shape=list(t.shape),offset=offset,nbytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
            index.append(' '.join(map(str,[name,t.ndim,*t.shape,offset,len(data)])))
            offset+=len(data)
    config=json.loads((source/'config.json').read_text())
    manifest=dict(schema_version=1,dtype='float32',byte_order='little',weights_file='weights.bin',source_revision='5a33ba103645800d7b3790c4448546c1b73efc71',source_sha256=hashlib.sha256((source/'model.safetensors').read_bytes()).hexdigest(),weights_sha256=hashlib.sha256((out/'weights.bin').read_bytes()).hexdigest(),config=config,tensors=tensors)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    (out/'index.txt').write_text('\n'.join(index)+'\n',encoding='utf8')
    print(json.dumps(dict(tensors=len(tensors),bytes=offset,weights_sha256=manifest['weights_sha256'])))
if __name__=='__main__': main()
