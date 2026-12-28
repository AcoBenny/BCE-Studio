import ctypes as C, subprocess, tempfile, pathlib, time, statistics, json, random, resource

def run():
 with tempfile.TemporaryDirectory() as d:
  p=pathlib.Path(d); genes=['double','plus3','square','mod5']; ops={'double':'v*=2;','plus3':'v+=3;','square':'v*=v;','mod5':'v=((v%5)+5)%5;'}
  source='#include <stdint.h>\nvoid kernel(const int32_t*x,int32_t*y,int n){for(int i=0;i<n;i++){int64_t v=x[i];'+''.join(ops[g] for g in genes)+'y[i]=v;}}'
  (p/'k.c').write_text(source);t=time.perf_counter_ns();subprocess.run(['cc','-O3','-shared','-fPIC',str(p/'k.c'),'-o',str(p/'k.so')],check=True);compile_ns=time.perf_counter_ns()-t
  f=C.CDLL(str(p/'k.so')).kernel; f.argtypes=[C.POINTER(C.c_int32),C.POINTER(C.c_int32),C.c_int];f.restype=None
  def ref(x):return (2*x+3)**2%5
  def safe(xs):
   if any(type(x)!=int or abs(x)>1000000000 for x in xs):raise ValueError('domain')
   a=(C.c_int32*len(xs))(*xs);b=(C.c_int32*len(xs))();f(a,b,len(xs));return list(b)
  checks=[]
  def attack(name,bad,good):
   assert not bad and good;checks.append({'name':name,'bad_pass':bad,'fixed_pass':good})
  attack('narrow integer wrap',C.c_int32(2**32+1).value==2**32+1, rejected(safe,[2**32+1]))
  attack('float truncation',int(1.5)==1.5,rejected(safe,[1.5]))
  attack('square overflow domain', (2*(2**31-1)+3)**2<=2**63-1,rejected(safe,[2**31-1]))
  xs=list(range(-50000,50000));n=len(xs);a=(C.c_int32*n)(*xs);b=(C.c_int32*n)();assert safe(xs)==list(map(ref,xs));samples=[];rng=random.Random(42)
  for i in range(9):
   funcs=[('native_buffer',lambda:f(a,b,n)),('native_e2e',lambda:safe(xs)),('python',lambda:list(map(ref,xs)))];rng.shuffle(funcs);row={'order':[k for k,_ in funcs]}
   for k,fn in funcs:t=time.perf_counter_ns();fn();row[k]=time.perf_counter_ns()-t
   samples.append(row)
  return dict(checks=checks,parity=n,compile_ns=compile_ns,samples=samples,peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,source=source)
def rejected(fn,x):
 try:fn(x);return False
 except ValueError:return True
if __name__=='__main__':print(json.dumps(run(),indent=2))
