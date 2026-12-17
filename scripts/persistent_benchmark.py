"""Line protocol for one resident model; timeout kills only the owned process."""
import json,subprocess,threading,queue,time,math
class BenchmarkClient:
 def __init__(self,exe,weights,timeout=300):
  self.timeout=timeout;self.index=0;self.lines=queue.Queue();self.stderr=[];start=time.monotonic()
  self.process=subprocess.Popen([str(exe),str(weights)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
  def read_stdout():
   for line in self.process.stdout:self.lines.put(line)
   self.lines.put(None)
  def read_stderr():
   for line in self.process.stderr:self.stderr.append(line.rstrip())
  threading.Thread(target=read_stdout,daemon=True).start();threading.Thread(target=read_stderr,daemon=True).start()
  try:self.ready=self.receive();self.startup_ms=(time.monotonic()-start)*1000
  except BaseException:self.close(force=True);raise
  if not math.isfinite(self.ready.get('load_ms',float('nan'))) or self.ready['load_ms']<0:self.close();raise ValueError('invalid model load time')
  if self.ready.get('status')!='READY':self.close();raise RuntimeError('resident model failed initialization')
 def receive(self):
  try:line=self.lines.get(timeout=self.timeout)
  except queue.Empty:self.close(force=True);raise TimeoutError('resident request timeout') from None
  if line is None:raise RuntimeError('resident process terminated')
  value=json.loads(line)
  if value.get('status')=='failed':raise RuntimeError('resident inference failed')
  return value
 def request(self,variant,tile,count,ids,warmup=False):
  self.index+=1;kind='W' if warmup else 'R';command=' '.join(map(str,[kind,self.index,variant,tile,count,*ids]))
  self.process.stdin.write(command+'\n');self.process.stdin.flush();result=self.receive()
  expected={'status':'ok','kind':kind,'request_index':self.index,'variant':variant,'tile':tile,'L':len(ids),'O':count,'generated_count':count,'decode_calls':0 if variant=='A' else count-1,'recompute_calls':count if variant=='A' else 0,'generation_steps_after_first':count-1,'fixed_length':True,'kernel_id':'decode-fallback-v2','numerical_mode':'fp32-storage-fp64-linear-v1'}
  if any(result.get(k)!=v for k,v in expected.items()):raise ValueError('resident request accounting mismatch')
  if len(result['tokens'])!=count or any(type(x)!=int or not 0<=x<49152 for x in result['tokens']):raise ValueError('invalid generated IDs')
  if any(not math.isfinite(result[k]) or result[k]<0 for k in ['prefill_ms','decode_ms','request_ms']):raise ValueError('invalid monotonic timing')
  if result['request_ms']+1e-6<result['prefill_ms']+result['decode_ms']:raise ValueError('request timing boundaries')
  return result
 def close(self,force=False):
  if self.process.poll() is None:
   if not force:
    try:self.process.stdin.write('Q\n');self.process.stdin.flush();self.process.wait(timeout=5)
    except (OSError,subprocess.TimeoutExpired):pass
   if self.process.poll() is None:self.process.kill();self.process.wait()
