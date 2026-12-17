"""CER-MBA research planner: finite, supplied typed recipes; no model-derived truth.
All outputs are fixture-scope. No writes to canonical BCE. Python stdlib only.
"""
from collections import defaultdict, deque, Counter
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import hashlib, json, sqlite3

CAPS=('scale','divide','multiply','add','subtract','identity','decoy')
MAX_RULES=128; MAX_WORK=20000
class Hold(Exception): pass
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(b):return hashlib.sha256(b).hexdigest()
# Quantity nodes carry explicit units; all rules are registered, not arbitrary code.
CONVERSIONS={('cm','m'):F(1,100),('min','h'):F(1,60),('W','kW'):F(1,1000)}
PRODUCTS={('m','m'):'m2',('m2','m'):'m3',('kW','h'):'kWh',('kWh','EUR/kWh'):'EUR',('km/h','h'):'km',('km','L/km'):'L',('L','EUR/L'):'EUR'}
def validate(r):
    rid,out,unit,args,units,op,param=r
    if not rid or len(args)!=len(units) or len(set(args))!=len(args) or op not in CAPS:raise Hold('rule shape')
    if op in ('scale','divide'):
        k=CONVERSIONS.get((units[0],unit)) if len(units)==1 else None
        if k is None or F(param)!=(k if op=='scale' else 1/k):raise Hold('conversion')
    elif op=='multiply':
        if PRODUCTS.get(tuple(units))!=unit or param is not None:raise Hold('product units')
    elif op in ('add','subtract'):
        if tuple(units)!=(unit,unit) or param is not None:raise Hold('add units')
    elif op=='identity':
        if tuple(units)!=(unit,) or param is not None:raise Hold('identity units')
    else:raise Hold('unsupported operation')
    return r

def apply(r,vs):
    validate(r);op=r[5];p=r[6]
    if any(v<0 or v>10**12 for v in vs):raise Hold('quantity bounds')
    if op=='scale':x=vs[0]*F(p)
    elif op=='divide':x=vs[0]/F(p)
    elif op=='multiply':x=vs[0]*vs[1]
    elif op=='add':x=vs[0]+vs[1]
    elif op=='subtract':x=vs[0]-vs[1]
    else:x=vs[0]
    if not 0<=x<=10**12 or x.denominator>10**12:raise Hold('result bounds')
    return x

class Catalog:
    """Immutable, disposable recipe projection. No canonical fact/cell authority."""
    def __init__(self,path,rules):
        if len(rules)>MAX_RULES or len({r[0] for r in rules})!=len(rules):raise Hold('catalog bounds')
        self.path=Path(path);self.db=sqlite3.connect(path)
        self.db.execute('PRAGMA cache_size=-64');self.db.execute('PRAGMA mmap_size=0')
        self.db.executescript('CREATE TABLE recipe(id TEXT PRIMARY KEY,head TEXT,body TEXT);CREATE INDEX by_head ON recipe(head);')
        with self.db:
            self.db.executemany('INSERT INTO recipe VALUES(?,?,?)',[(r[0],r[1],canon(validate(r))) for r in rules])
        self.db.execute('PRAGMA query_only=ON')
    def close(self):self.db.close()
    def producers(self,head):return [json.loads(x[0]) for x in self.db.execute('SELECT body FROM recipe WHERE head=? ORDER BY id',(head,))]

class Session:
    def __init__(self,catalog,caps):
        if not set(caps)<=set(CAPS):raise Hold('capability')
        self.catalog=catalog;self.caps=set(caps);self.revision=0;self.events=[]
    def acquire(self,cap,verified):
        if verified is not True or cap not in CAPS or cap in self.caps:return False
        self.caps.add(cap);self.revision+=1;self.events.append(('ACQUIRE',cap,self.revision));return True
    def revoke(self,cap,verified):
        if verified is not True or cap not in self.caps:return False
        self.caps.remove(cap);self.revision+=1;self.events.append(('REVOKE',cap,self.revision));return True
    def query(self,task,limit=MAX_WORK):return Query(self,task,limit)

class Query:
    """Backward demand slice then forward SPARK events; full conservative rebuild on change."""
    def __init__(self,session,task,limit):
        self.s=session;self.task=task;self.rev=session.revision;self.limit=limit;self.muted=set();self.work=0;self.events=[]
        if type(limit)is not int or not 1<=limit<=MAX_WORK:raise Hold('budget')
    def tick(self):
        if self.work>=self.limit:raise Hold('budget')
        self.work+=1
    def mute(self,cap,verified):
        if self.rev!=self.s.revision or verified is not True or cap not in self.s.caps:return False
        self.muted.add(cap);return True
    def restore(self,cap,verified):
        if self.rev!=self.s.revision or verified is not True or cap not in self.muted:return False
        self.muted.remove(cap);return True
    def run(self):
        self.work=0;self.events=[]
        def result(status,**kw):return dict(status=status,work=self.work,revision=self.rev,scope='OVERLAY_FIXTURE' if self.muted else 'FORMAL_FIXTURE',**kw)
        if self.rev!=self.s.revision:return result('HOLD',reason='stale revision')
        try:
            t=self.task;values={k:(u,F(v)) for k,(u,v) in t['inputs'].items()};proof={k:('input',k) for k in values};rules={};needed=set();q=deque([t['goal']]);cons=defaultdict(list)
            # Include all eligible alternative producers, not just first match; no evidence from navigation.
            while q:
                self.tick();node=q.popleft()
                if node in needed:continue
                needed.add(node)
                if len(needed)>MAX_RULES:raise Hold('frontier bounds')
                for r in self.s.catalog.producers(node):
                    self.tick();validate(r)
                    if r[5] not in self.s.caps-self.muted:continue
                    rules[r[0]]=r
                    q.extend(r[3])
            values={k:v for k,v in values.items() if k in needed};proof={k:v for k,v in proof.items() if k in needed}
            pending={rid:set(r[3]) for rid,r in rules.items()}
            for rid,r in rules.items():
                for a in r[3]:cons[a].append(rid)
            agenda=deque(sorted(values));fired=set()
            while agenda:
                self.tick();node=agenda.popleft()
                for rid in cons[node]:
                    self.tick();pending[rid].discard(node)
                    if pending[rid] or rid in fired:continue
                    fired.add(rid);r=rules[rid];args=[values[a] for a in r[3]]
                    if [a[0] for a in args]!=r[4]:raise Hold('input units')
                    v=(r[2],apply(r,[a[1] for a in args]));out=r[1]
                    if out in values and values[out]!=v:return result('CONFLICT')
                    if out not in values:
                        values[out]=v;proof[out]=(rid,tuple(r[3]));agenda.append(out);self.events.append(('SPARK',out,rid,tuple(r[3])))
            if t['goal'] not in values:return result('UNKNOWN')
            # Extract only grounded proof; repeated nodes deduplicated.
            used={};stack=[t['goal']]
            while stack:
                self.tick();n=stack.pop()
                if n in used:continue
                used[n]=proof[n]
                if proof[n][0]!='input':stack.extend(proof[n][1])
            if self.rev!=self.s.revision:return result('HOLD',reason='stale revision')
            u,v=values[t['goal']];return result('OK',unit=u,value=str(v),proof=used)
        except (Hold,ZeroDivisionError,ValueError,KeyError) as e:return result('HOLD',reason=str(e))

# Classical complete forward scan reference for the same finite positive fragment.
def reference(task,rules,caps):
    values={k:(u,F(v)) for k,(u,v) in task['inputs'].items()};change=True
    while change:
        change=False
        for r in rules:
            if r[5] not in caps or not all(a in values for a in r[3]):continue
            args=[values[a] for a in r[3]]
            if [x[0] for x in args]!=list(r[4]):raise Hold('input units')
            v=(r[2],apply(r,[x[1] for x in args]))
            if r[1] in values and values[r[1]]!=v:return ('CONFLICT',None)
            if r[1] not in values:values[r[1]]=v;change=True
    v=values.get(task['goal']);return ('OK',(v[0],str(v[1]))) if v else ('UNKNOWN',None)

def missing_sets(catalog,task,available,limit=256):
    """Backward macro-to-micro refinement over finite alternatives; bounded antichain.
    Plans are acquisition requirements, not proof. Cyclic branches conservatively omitted.
    """
    work=0
    def visit(node,path):
        nonlocal work
        work+=1
        if work>limit:raise Hold('planning budget')
        if node in task['inputs']:return {frozenset()}
        if node in path:return set()
        out=set()
        for r in catalog.producers(node):
            req={frozenset() if r[5] in available else frozenset([r[5]])}
            for a in r[3]:
                req={x|y for x in req for y in visit(a,path|{node})}
                if len(req)>64:raise Hold('plan width')
            out|=req
            if len(out)>64:raise Hold('plan width')
        return {x for x in out if not any(y<x for y in out)}
    return visit(task['goal'],set()),work

def curriculum(catalog,tasks,caps,remaining,width=2):
    # Count task *families* once. Bundle lookahead, no claims of adaptive submodularity.
    if width not in (1,2) or not 0<=remaining<=len(CAPS):raise Hold('curriculum bounds')
    req={};work=0
    for t in tasks:
        plans,n=missing_sets(catalog,t,caps);work+=n;req.setdefault(t['family'],[]).append(plans)
    def utility(b):return sum(all(any(p<=b for p in plans) for plans in group) for group in req.values())
    base=utility(frozenset());best=None
    for size in range(1,min(width,remaining)+1):
        for b in combinations(sorted(set(CAPS)-set(caps)),size):
            bs=frozenset(b);gain=utility(bs)-base
            # secondary progress, per-family missing count, no oracle responses.
            progress=sum(sum(min((len(p) for p in plans),default=100)-min((len(p-bs) for p in plans),default=100) for plans in group) for group in req.values())
            score=(F(gain,size),gain,F(progress,size),-size)
            if best is None or score>best[0]:best=(score,b)
    return {'bundle':list(best[1]) if best and best[0][:3]!=(0,0,0) else [],'planning_visits':work,'base_families':base}

def consolidate(proofs):
    """Exact repeated proof recipe sequences; candidate sharing only if full serialized bytes shrink.
    No speculative macro published; no run-time acceleration claim.
    """
    seq=[tuple(v[0] for _,v in sorted(p.items()) if v[0]!='input') for p in proofs]
    # Share complete exact sequences, not order-dependent semantic substitutions.
    plain=canon([list(s) for s in seq]);counts=Counter(seq)
    defs={str(i):list(s) for i,s in enumerate(sorted(k for k,v in counts.items() if len(k)>1 and v>1))}
    lookup={tuple(v):k for k,v in defs.items()};packed={'defs':defs,'rows':[{'ref':lookup[s]} if s in lookup else {'raw':list(s)} for s in seq]}
    unfolded=[packed['defs'][r['ref']] if 'ref'in r else r['raw'] for r in packed['rows']]
    assert unfolded==[list(s) for s in seq]
    data=canon(packed);return {'plain_bytes':len(plain),'packed_bytes':len(data),'accepted':len(data)<len(plain),'definitions':len(defs),'exact_unfolding':True}

class CompiledPlan:
    """Revision-bound, exact executable proof schedule. Optional derived plan, not a new cell.
    Only eligible with one producer per internal node; otherwise normal query must run.
    """
    def __init__(self,session,task,result):
        if result['status']!='OK' or result.get('scope')!='FORMAL_FIXTURE' or result.get('revision')!=session.revision:raise Hold('no current unmuted proof')
        self.session=session;self.rev=session.revision;self.goal=task['goal'];self.inputs={k:u for k,(u,_) in task['inputs'].items()};self.rows=[];seen=set();visiting=set();proof=result['proof']
        def visit(n):
            if n in seen:return
            if n in visiting or len(seen)+len(visiting)>=MAX_RULES:raise Hold('macro cycle/bound')
            visiting.add(n);rid,parents=proof[n]
            eligible=[r for r in session.catalog.producers(n) if r[5] in session.caps]
            if rid=='input':
                if n not in self.inputs or eligible:raise Hold('ambiguous input')
            else:
                if len(eligible)!=1 or eligible[0][0]!=rid or tuple(eligible[0][3])!=tuple(parents) or n in self.inputs:raise Hold('alternate proof')
                for p in parents:visit(p)
                self.rows.append(eligible[0])
            visiting.remove(n);seen.add(n)
        visit(self.goal)
        if set(proof)!=seen:raise Hold('proof scope')
        self.signature=sha(canon({'goal':self.goal,'inputs':self.inputs,'rows':self.rows,'revision':self.rev}).encode())
    def run(self,task,query=None):
        if self.rev!=self.session.revision or task['goal']!=self.goal or {k:u for k,(u,_) in task['inputs'].items()}!=self.inputs or query is not None:return {'status':'HOLD','reason':'plan scope/revision or overlay'}
        try:
            vals={k:(u,F(v)) for k,(u,v) in task['inputs'].items()}
            for r in self.rows:
                if r[5] not in self.session.caps:raise Hold('inactive capability')
                args=[vals[a] for a in r[3]]
                if [x[0] for x in args]!=r[4]:raise Hold('input units')
                vals[r[1]]=(r[2],apply(r,[x[1] for x in args]))
            u,v=vals[self.goal];return {'status':'OK','unit':u,'value':str(v),'plan':self.signature}
        except (Hold,ValueError,KeyError,ZeroDivisionError) as e:return {'status':'HOLD','reason':str(e)}
