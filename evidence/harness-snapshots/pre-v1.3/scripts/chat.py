"""Python tokenizer bridge; all forward passes and greedy selection run in C++."""
import argparse,subprocess,sys,math
from pathlib import Path
from transformers import AutoTokenizer
from export_weights import verify_export
from chat_utils import generated_tokens,complete_text
p=argparse.ArgumentParser();p.add_argument('--model-dir',default='models/smollm2-135m');p.add_argument('--weights',default='models/smollm2-fp32');p.add_argument('--exe',default='build/release/Release/token_server.exe');p.add_argument('--max-new-tokens',type=int,default=64);p.add_argument('--sampling',choices=['greedy','sample'],default='greedy');p.add_argument('--temperature',type=float,default=1.0);p.add_argument('--top-k',type=int,default=0);p.add_argument('--seed',type=int,default=20261203);a=p.parse_args()
if not math.isfinite(a.temperature) or a.temperature<=0:p.error('temperature must be finite and positive; use --sampling greedy')
if a.top_k<0:p.error('top-k must be nonnegative')
if not 0<=a.max_new_tokens<=256:p.error('max-new-tokens must be 0..256')
verify_export(Path(a.weights))
tok=AutoTokenizer.from_pretrained(a.model_dir,local_files_only=True)
proc=subprocess.Popen([str(Path(a.exe).resolve()),a.weights,str(0 if a.sampling=='greedy' else a.temperature),str(min(a.top_k,49152)),str(a.seed)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
def command(s):
 proc.stdin.write(s+'\n');proc.stdin.flush();reply=proc.stdout.readline().strip()
 if not reply or reply.startswith('ERROR'):raise RuntimeError(reply or 'C++ process terminated')
 return reply
try:
 if proc.stdout.readline().strip()!='READY':raise RuntimeError('C++ initialization failed')
 history=[];print('CPU chat. /reset clears history; /quit exits.')
 while True:
  try:text=input('You: ')
  except EOFError:break
  if text=='/quit':break
  if text=='/reset':history=[];command('reset');print('Session reset.');continue
  if not text.strip():continue
  candidate=history+[{'role':'user','content':text}]
  ids=tok.apply_chat_template(candidate,tokenize=True,add_generation_prompt=True,return_dict=False)
  if len(ids)+a.max_new_tokens>1024:print('Context limit: use /reset or a shorter message.');continue
  command('reset') # Exact chat-template replay avoids multi-turn boundary drift.
  next_id=tok.eos_token_id if a.max_new_tokens==0 else int(command('prefill '+' '.join(map(str,ids))))
  generated=[];shown='';print('Assistant: ',end='',flush=True)
  for next_id in generated_tokens(next_id,lambda token:int(command('token '+str(token))),tok.eos_token_id,a.max_new_tokens):
   generated.append(next_id);decoded=complete_text(tok.decode(generated,skip_special_tokens=True),shown)
   print(decoded[len(shown):],end='',flush=True);shown=decoded
  response=complete_text(tok.decode(generated,skip_special_tokens=True),shown)
  print(response[len(shown):],flush=True)
  history=candidate+[{'role':'assistant','content':response}]
finally:
 if proc.poll() is None:
  try:command('quit')
  except (RuntimeError,BrokenPipeError):pass
  try:proc.wait(timeout=5)
  except subprocess.TimeoutExpired:proc.kill();proc.wait()

