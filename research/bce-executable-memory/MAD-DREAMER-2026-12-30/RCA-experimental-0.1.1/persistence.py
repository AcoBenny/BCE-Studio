"""Single-writer local checkpoint adapter; trusted local storage only."""
import json, os, tempfile, hashlib
from pathlib import Path
from governor import Governor

class PersistentGovernor(Governor):
    def __init__(self, path, lock, limit=3):
        super().__init__(limit)
        self.path=Path(path); self.lock=lock; self.queue=[]
        self.anchor=self.path.with_suffix(self.path.suffix+".anchor")
        self.depths={}; self.active=None
        if self.path.exists()!=self.anchor.exists(): raise ValueError("checkpoint/anchor mismatch")
        if self.path.exists():
            raw=self.path.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=self.anchor.read_text(): raise ValueError('checkpoint integrity mismatch')
            d=json.loads(raw)
            self.depths=d['depths']; self.active=d['active']
            if d['lock']!=lock or d['limit']!=limit: raise ValueError('contract mismatch')
            self.spent=d['spent']; self.pending=d['pending']; self.stagnant=d['stagnant']; self.best=tuple(d['best']) if d['best'] is not None else None
            self.seen=set(d['seen']); self.stop=d['stop']; self.queue=d['queue']
            if not 0<=self.spent<=limit or len(self.seen)!=self.spent: raise ValueError('invalid checkpoint')
            if self.pending is not None: self.stop='HOLD_PENDING'
        else: self.save()
    def save(self):
        d={k:getattr(self,k) for k in ('lock','limit','spent','pending','stagnant','best','stop','queue','depths','active')}; d['seen']=sorted(self.seen)
        fd,p=tempfile.mkstemp(dir=self.path.parent)
        try:
            with os.fdopen(fd,'w') as f: json.dump(d,f,allow_nan=False); f.flush(); os.fsync(f.fileno())
            os.replace(p,self.path)
            self.anchor.write_text(hashlib.sha256(self.path.read_bytes()).hexdigest())
        finally:
            if os.path.exists(p): os.unlink(p)
    def reserve(self,issue,depth=0):
        derived=next((x['depth'] for x in self.queue if x['issue']==issue),0)
        if depth!=derived: raise ValueError('depth mismatch')
        t=super().reserve(issue,derived); self.depths[issue]=derived; self.active=issue; self.save(); return t
    def finish(self,ticket,candidate,score,verifier):
        if self.stop: raise RuntimeError('stopped')
        if type(score) not in (int,float) or not __import__('math').isfinite(score): raise ValueError('invalid score')
        json.dumps(candidate,allow_nan=False)
        r=super().finish(ticket,candidate,score,verifier); self.active=None; self.save(); return r
    def cancel(self):
        super().cancel(); self.save()
    def discover(self,parent,children,depth,evidence):
        if self.stop or self.pending is None or parent not in self.seen or not evidence or type(depth) is not int or not 1<=depth<=2 or len(children)>2: raise ValueError('invalid discovery')
        if parent!=self.active or depth!=self.depths[parent]+1: raise ValueError('invalid parent depth')
        if any(x['parent']==parent for x in self.queue): raise ValueError('already expanded')
        known=self.seen|{x['issue'] for x in self.queue}
        if any(not isinstance(c,str) or not c.strip() or c in known for c in children) or len(set(children))!=len(children): raise ValueError('duplicate discovery')
        self.queue.extend(dict(issue=c,parent=parent,depth=depth,evidence=evidence) for c in children); self.save()
