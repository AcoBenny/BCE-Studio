import numpy as np, itertools as it
from collections import defaultdict
from sklearn.tree import DecisionTreeClassifier
D=6; X=np.array(list(it.product((0,1),repeat=D)),dtype=np.int8); n=len(X)
# Model class fixed before sampling. Literal, conjunction, or guarded exception.
lits=[(X[:,i]==v,1) for i in range(D) for v in (0,1)]
terms=lits+[(a&b,2) for (a,_),(b,_) in it.combinations(lits,2) if (a&b).any()]
h={}
def add(p,c):
 k=p.tobytes(); h[k]=min(c,h.get(k,999))
for v in (False,True): add(np.full(n,v),0)
for a,c in terms:
 add(a,c)
 for b,d in terms: add(a&~b,c+d+1)
items=sorted(h.items(),key=lambda z:(z[1],z[0])); H=np.array([np.frombuffer(k,dtype=bool) for k,c in items]); cost=np.array([c for k,c in items]); print('hypotheses',len(H),'cost counts',np.unique(cost,return_counts=True))
R=np.random.default_rng(20261214); groups={'in':R.choice(np.flatnonzero(cost>=3),size=40,replace=False),'out':list(range(20))}; rows=defaultdict(list); steps=[4,8,16,24,32]; work=defaultdict(list)
for group,targets in groups.items():
 for t in targets:
  if group=='in': y=H[t]
  else:
   idx=R.choice(D,size=4,replace=False);y=(X[:,idx].sum(1)%2).astype(bool);assert not np.any(np.all(H==y,axis=1))
  perm=R.permutation(n); pool=perm[:48]; test=perm[48:]; order=R.permutation(pool)
  for mode in ('active','random'):
   live=np.arange(len(H)); remaining=list(order); seen=[]; scoring=0
   for k in range(1,33):
    if mode=='active' and len(live)>0:
     p=H[np.ix_(live,remaining)].sum(0); scoring+=len(live)*len(remaining); j=int(np.argmax(np.minimum(p,len(live)-p)))
    else: j=0
    x=remaining.pop(j); seen.append(x);live=live[H[live,x]==y[x]]
    if k not in steps: continue
    if len(live):
     q=H[np.ix_(live,test)]; cert=np.all(q==q[0],axis=0); good=(q[0]==y[test]); acc=good.mean(); wrong=(cert & ~good).sum(); covered=cert.sum()
    else: acc=0.;wrong=0;covered=0
    tree=DecisionTreeClassifier(random_state=0).fit(X[seen],y[seen]); tree_acc=(tree.predict(X[test])==y[test]).mean()
    rows[group,mode,k].append((acc,covered,wrong,not len(live),tree_acc,scoring))
for g in groups:
 for mode in ('active','random'):
  for k in steps:
   a=np.array(rows[g,mode,k]);print(g,mode,k,'best acc incl abstain',round(a[:,0].mean()*100,2),'consensus coverage',round(a[:,1].mean()/16*100,2),'wrong consensus',int(a[:,2].sum()),'empty',int(a[:,3].sum()),'tree',round(a[:,4].mean()*100,2),'avg score evals',round(a[:,5].mean()))
