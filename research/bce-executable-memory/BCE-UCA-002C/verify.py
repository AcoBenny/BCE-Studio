"""Independent target construction AFTER extraction, no model libraries."""
import collections,hashlib,itertools,json,random,subprocess,time
from pathlib import Path
R=Path(__file__).resolve().parent
A='01'
def oracle(task,s):return int(s.endswith('1011')) if task=='suffix' else int(s.count('1')%3==0)
def read(raw):
 if len(raw)<2:raise ValueError('header')
 n,s=raw[:2]
 if not 1<=n<=16 or s>=n or len(raw)!=2+3*n or any(x>=n for x in raw[2:2+2*n]) or any(x>1 for x in raw[2+2*n:]):raise ValueError('shape')
 return n,s,raw[2:2+2*n],raw[2+2*n:]
def proof(task,raw):
 n,s,t,o=read(raw);target_start=' ' if task=='suffix' else 0
 def out(q):return int(q=='1011') if task=='suffix' else int(q==0)
 def advance(q,b):
  if task=='mod3':return (q+int(b))%3
  return max((p for p in ('','1','10','101','1011') if (q+b).endswith(p)),key=len)
 start=(s,target_start if task=='mod3' else '');todo=collections.deque([(start,'')]);seen=set()
 while todo:
  (q,r),w=todo.popleft()
  if (q,r) in seen:continue
  seen.add((q,r))
  if o[q]!=out(r):return {'equivalent':False,'witness':w,'visited':len(seen)}
  for b in A:todo.append(((t[2*q+int(b)],advance(r,b)),w+b))
 return {'equivalent':True,'reachable_pairs':len(seen),'transition_checks':len(seen)*2}
def main():
 results={};rng=random.Random(191);groups=[[''.join(x) for x in itertools.product(A,repeat=n)] for n in (11,12)]+[[''.join(rng.choices(A,k=n)) for _ in range(256)] for n in (32,64,128)];words=sum(groups,[]);stdin=''.join(w+'\n' for w in words).encode()
 for task in ('suffix','mod3'):
  raw=bytes.fromhex((R/(task+'-classical.hex')).read_text());binary=R/(task+'.bin');binary.write_bytes(raw)
  p=proof(task,raw);assert p['equivalent'];n,s,t,o=read(raw);mut=bytearray(raw);mut[2+2*n+s]^=1;negative=proof(task,mut);assert not negative['equivalent']
  (R/(task+'-mut.bin')).write_bytes(mut);t0=time.perf_counter();q=subprocess.run(['/usr/bin/time','-f','%M','-o',str(R/(task+'-rss.txt')),str(R/'reference'),str(binary)],input=stdin,capture_output=True,check=True,timeout=10);ms=(time.perf_counter()-t0)*1000
  ans=list(map(int,q.stdout.splitlines()));assert ans==[oracle(task,w) for w in words]
  bad=[]
  for i,b in enumerate((b'',raw+b'\x00',bytes([0])+raw[1:],raw[:2]+b'\xff'+raw[3:],raw[:1]+bytes([n])+raw[2:])):
   path=R/'bad.bin';path.write_bytes(b);r=subprocess.run([str(R/'reference'),str(path)],input=b'0\n',capture_output=True,timeout=5);assert r.returncode!=0 and not r.stdout;bad.append(r.returncode)
  results[task]={'proof':p,'mutation_counterexample':negative,'C_reference_cases':len(ans),'C_reference_correct':len(ans),'C_reference_wall_ms':ms,'C_reference_peak_rss_kib':int((R/(task+'-rss.txt')).read_text()),'malformed_rejected_exit_codes':bad,'output_sha256':hashlib.sha256(q.stdout).hexdigest()}
 (R/'verification.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results,indent=2))
if __name__=='__main__':main()
