"""CPU eager FP32 fixed-prefix logits: numerical reference, not benchmark."""
import argparse,json,pathlib,hashlib
import transformers
import numpy as np
import torch
from transformers import AutoModelForCausalLM

def main():
    p=argparse.ArgumentParser();p.add_argument('--model-dir',required=True);p.add_argument('--ids',required=True,help='comma-separated token IDs');p.add_argument('--out',required=True);a=p.parse_args()
    ids=[int(x) for x in a.ids.split(',')]; torch.set_num_threads(1)
    model=AutoModelForCausalLM.from_pretrained(a.model_dir,local_files_only=True,dtype=torch.float32,attn_implementation='eager').cpu().eval()
    with torch.inference_mode(): output=model(torch.tensor([ids]),use_cache=False,output_hidden_states=True)
    out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
    # Save all-position logits and layer boundaries so the first divergence can be found.
    logits=output.logits[0].numpy();logits.astype('<f4').tofile(out/'logits.bin')
    np.savez(out/'hidden_states.npz',**{str(i):x[0].numpy() for i,x in enumerate(output.hidden_states)})
    report=dict(ids=ids,shape=list(logits.shape),argmax=logits.argmax(-1).tolist(),dtype='float32',device='cpu',attention='eager',threads=1,torch=torch.__version__,transformers=transformers.__version__,source_hashes={name:hashlib.sha256((pathlib.Path(a.model_dir)/name).read_bytes()).hexdigest() for name in ['model.safetensors','config.json','tokenizer.json','tokenizer_config.json']})
    (out/'reference.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
