"""Quarantined input-only contrast scorer. Never authorizes a BCE truth cell."""
import hashlib,json,math,re
from pathlib import Path
CATS=('mammal','bird','fish','insect')
SOURCE='d0386799561f006f10059dbe4c5ce1a75169c55fcaf2adac103aa641b9009a17'
MODES=('category','identity','char')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def keys(subject,category,mode):
    if type(subject) is not str or not re.fullmatch('[a-z]{1,40}',subject) or category not in CATS or mode not in MODES:raise ValueError('unsupported input')
    result=['c:'+category]
    if mode=='identity':result.append('i:'+category+':'+subject)
    if mode=='char':
        s='^'+subject+'$'
        result.extend('g:'+category+':'+g for g in sorted({s[i:i+n] for n in (1,2,3) for i in range(len(s)-n+1)}))
    return result
class Candidate:
    def __init__(self,path,digest,experimental=False):
        raw=Path(path).read_bytes()
        if len(raw)>262144 or hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('custody')
        self.a=json.loads(raw);a=self.a
        if experimental is not True or a.get('scope')!='QUARANTINED' or a.get('source')!=SOURCE or a.get('mode') not in MODES or a.get('admitted')!=0:raise ValueError('no production admission')
        self.w=a['weights'];self.mode=a['mode']
        if not isinstance(self.w,dict) or len(self.w)>4096 or any(type(v) not in (int,float) or not math.isfinite(v) for v in self.w.values()):raise ValueError('invalid weights')
    def score(self,s,c):return sum(self.w.get(k,0.) for k in keys(s,c,self.mode))
    def compare(self,s,a,b):
        if a==b:return None
        d=self.score(s,a)-self.score(s,b)
        return None if abs(d)<=1e-10 else (a if d>0 else b)
    def truth(self,*_):return None
class Query:
    """One source family, duplicate suppression; no probabilistic multiplication."""
    def __init__(self,candidate):self.c=candidate;self.memo={};self.muted=set();self.seen=0
    def compare(self,s,a,b):
        if a==b:return None
        p=(s,*sorted((a,b)))
        if p in self.muted:return None
        if p not in self.memo:
            if len(self.memo)>=64:return None
            self.memo[p]=self.c.compare(*p);self.seen|=1<<(len(self.memo)-1)
        return self.memo[p]
    def mute(self,s,a,b,verified):
        p=(s,*sorted((a,b)))
        if verified is not True or p not in self.memo:return False
        self.muted.add(p);return True
    def restore(self,s,a,b,verified):
        p=(s,*sorted((a,b)))
        if verified is not True or p not in self.muted:return False
        self.muted.remove(p);return True
