"""Bounded comparative neural->DFA research. No target labels in either extractor."""
import hashlib,itertools,json,random,time,resource,sys,platform
from pathlib import Path
import numpy as np
import torch
from torch import nn
from sklearn.cluster import KMeans
ROOT=Path(__file__).resolve().parent
ALPH='01'
def words(n):return [''.join(x) for k in range(n+1) for x in itertools.product(ALPH,repeat=k)]
def fixed(n):return [''.join(x) for x in itertools.product(ALPH,repeat=n)]
def oracle(task,w):return int(w.endswith('1011')) if task=='suffix' else int(w.count('1')%3==0)
class Teacher(nn.Module):
 def __init__(self):
  super().__init__();self.rnn=nn.GRU(2,12,batch_first=True);self.out=nn.Linear(12,1)
 def forward(self,x):
  h,_=self.rnn(x);h=torch.cat((torch.zeros(x.shape[0],1,12),h),1);return self.out(h).squeeze(-1),h
def tensor(ws):return torch.nn.functional.one_hot(torch.tensor([[int(x) for x in w] for w in ws]),2).float()
def train(task):
 torch.manual_seed(42);m=Teacher();w=fixed(10);x=tensor(w);y=torch.tensor([[oracle(task,s[:i]) for i in range(11)] for s in w],dtype=torch.float32);opt=torch.optim.Adam(m.parameters(),lr=.025);t=time.perf_counter()
 for epoch in range(220):
  opt.zero_grad();z,_=m(x);loss=nn.functional.binary_cross_entropy_with_logits(z,y);loss.backward();opt.step()
  if epoch>=40 and ((z>=0)==y.bool()).all().item():break
 m.eval();return m,{'epochs':epoch+1,'last_preupdate_loss':loss.item(),'seconds':time.perf_counter()-t,'parameters':sum(p.numel() for p in m.parameters())}
@torch.no_grad()
def observe(m,ws):
 z,h=m(tensor(ws));return (z>=0).int().numpy(),h.numpy()
def predict(d,w):
 q=d[0]
 for b in w:q=d[1][q][int(b)]
 return d[2][q]
def minimize(d):
 start,t,o=d;parts=list(o)
 while True:
  keys=[(o[i],parts[t[i][0]],parts[t[i][1]]) for i in range(len(o))];ks={k:j for j,k in enumerate(dict.fromkeys(keys))};p=[ks[k] for k in keys]
  if p==parts:break
  parts=p
 rep={c:parts.index(c) for c in set(parts)};order=[parts[start]]
 for c in order:
  for a in t[rep[c]]:
   if parts[a] not in order:order.append(parts[a])
 return 0,[[order.index(parts[x]) for x in t[rep[c]]] for c in order],[o[rep[c]] for c in order]
def from_labels(labels,ys):
 n=max(labels.values())+1;t=[[None,None] for _ in range(n)];o=[None]*n
 for w,q in labels.items():
  if o[q] is not None and o[q]!=ys[w]:return None,'output conflict'
  o[q]=ys[w]
  for b in ALPH:
   if w+b in labels:
    j=int(b);v=labels[w+b]
    if t[q][j] is not None and t[q][j]!=v:return None,'transition conflict'
    t[q][j]=v
 if any(x is None for row in t for x in row) or any(x is None for x in o):return None,'incomplete'
 return minimize((labels[''],t,o)),'ok'
def valid(d,ys):return all(predict(d,w)==y for w,y in ys.items())
def classic(ys):
 # Bounded passive observation-table baseline, inspired by L*, not full L*.
 attempts=[]
 for depth in range(5):
  suffix=words(depth);access=words(4);ext=words(5)
  sig=lambda w:tuple(ys[w+s] for s in suffix)
  ids={s:i for i,s in enumerate(dict.fromkeys(sig(w) for w in access))}
  if any(sig(w) not in ids for w in ext):attempts.append([depth,'not closed']);continue
  lab={w:ids[sig(w)] for w in ext};d,reason=from_labels(lab,ys)
  if d is not None and valid(d,ys):return d,attempts+[[depth,'ok',len(d[2])]]
  attempts.append([depth,reason if d is None else 'sample mismatch'])
 return None,attempts
def activation(ys,hs):
 # Cluster full prefix states; candidates selected ONLY by observed closure/consistency.
 ws=list(ys);x=np.stack([hs[w] for w in ws]);attempts=[]
 for k in range(2,17):
  lab=KMeans(n_clusters=k,random_state=17,n_init=3,max_iter=100).fit_predict(x)
  d,reason=from_labels(dict(zip(ws,map(int,lab))),ys)
  if d is not None and valid(d,ys):return d,attempts+[[k,'ok',len(d[2])]]
  attempts.append([k,reason if d is None else 'sample mismatch'])
 return None,attempts
def encode(d):
 s,t,o=d;return bytes([len(o),s,*[v for r in t for v in r],*o])
def main():
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);rep={'environment':{'python':sys.version,'torch':torch.__version__,'platform':platform.platform()},'tasks':{}}
 for task in ('suffix','mod3'):
  m,meta=train(task);torch.save(m.state_dict(),ROOT/(task+'.pt'));meta['checkpoint_bytes']=(ROOT/(task+'.pt')).stat().st_size
  ws=fixed(9);z,h=observe(m,ws);ys={};hs={}
  for j,w in enumerate(ws):
   for i in range(10):
    p=w[:i];y=int(z[j,i]);assert p not in ys or ys[p]==y;ys[p]=y;hs[p]=h[j,i].copy()
  meta.update({'acquisition_sequences':len(ws),'unique_prefixes':len(ys),'acquisition_oracle_correct':sum(y==oracle(task,w) for w,y in ys.items()),'methods':{}})
  models={}
  for name,fn,args in [('output_only',from_labels,({w:y for w,y in ys.items()},ys)),('classical',classic,(ys,)),('activation',activation,(ys,hs))]:
   t=time.perf_counter();d,a=fn(*args);elapsed=time.perf_counter()-t;row={'attempts':a,'seconds':elapsed,'states':len(d[2]) if d else None}
   if d:
    raw=encode(d);(ROOT/(task+'-'+name+'.hex')).write_text(raw.hex()+'\n');row.update({'hex':raw.hex(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'sample_consistent':valid(d,ys)});models[name]=d
   meta['methods'][name]=row
  rng=random.Random(191);testgroups=[fixed(11),fixed(12)]+[[''.join(rng.choices(ALPH,k=n)) for _ in range(256)] for n in (32,64,128)]
  meta['heldout']=[];native=[]
  for group in testgroups:
   z,_=observe(m,group);teacher=z[:,-1].tolist();truth=[oracle(task,w) for w in group];row={'length':len(group[0]),'count':len(group),'teacher_correct':sum(a==b for a,b in zip(teacher,truth)),'methods':{}}
   for name,d in models.items():
    t=time.perf_counter();pred=[predict(d,w) for w in group];row['methods'][name]={'oracle_correct':sum(a==b for a,b in zip(pred,truth)),'teacher_agree':sum(a==b for a,b in zip(pred,teacher)),'ms':(time.perf_counter()-t)*1000}
   meta['heldout'].append(row)
   if len(group[0]) in (11,32,64):
    for i in (0,1,7,31):native.append({'bits':group[i],'oracle':truth[i],'teacher':teacher[i],'predictions':{name:predict(d,group[i]) for name,d in models.items()}})
  meta['native_cases']=native
  witness=None
  for w in words(3):
   for v in words(3):
    if w!=v and ys[w]==ys[v]:
     for s in words(3):
      if ys[w+s]!=ys[v+s]:witness=[w,v,s,ys[w],ys[w+s],ys[v+s]];break
    if witness:break
   if witness:break
  meta['hidden_state_witness']=witness
  rep['tasks'][task]=meta
  print(task,json.dumps({k:v for k,v in meta.items() if k!='native_cases'}),flush=True)
 rep['process_peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 (ROOT/'extraction.json').write_text(json.dumps(rep,indent=2)+'\n')
if __name__=='__main__':main()
