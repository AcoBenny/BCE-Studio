"""BCE-008-A: bounded typed rule composition spike, Python stdlib only.
Single writer, one producer per quantity, exact rational arithmetic.
Not a trained AI; macro = reusable verified dependency plan, not an algebraic rewrite.
"""
import sqlite3, json, hashlib, random, tempfile, sys, re
from fractions import Fraction as F
from pathlib import Path
from collections import defaultdict

# Quantity identity is stronger than dimensional equivalence. SI units only.
# dimensions: V, A, m (a restricted basis sufficient for this fixture)
TYPES = {'U':(1,0,0),'R':(1,-1,0),'I':(0,1,0),'P':(1,1,0),
         'L':(0,0,1),'W':(0,0,1),'H':(0,0,1),'AREA':(0,0,2),'VOL':(0,0,3),
         'X':(0,0,1),'Y':(0,0,1),'Z':(0,0,1)}
UNITS = dict(zip(TYPES, ['V','ohm','A','W','m','m','m','m2','m3','m','m','m']))
POSITIVE = {'R','L','W','H'}
class Hold(Exception): pass

def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'))
def digest(x): return hashlib.sha256(canonical(x).encode()).hexdigest()
def validate_value(k,v):
    if k not in TYPES: raise Hold('unknown quantity')
    if k in POSITIVE and v <= 0: raise Hold('domain guard: '+k)
    if v.numerator.bit_length()>4096 or v.denominator.bit_length()>4096: raise Hold('numeric limit')
    return v

def validate_rule(out,ins,op):
    if out not in TYPES or len(ins)!=2 or any(k not in TYPES for k in ins): raise Hold('type')
    a,b=(TYPES[k] for k in ins)
    if op=='mul': d=tuple(x+y for x,y in zip(a,b))
    elif op=='div': d=tuple(x-y for x,y in zip(a,b))
    elif op=='add' and a==b: d=a
    else: raise Hold('opcode/type')
    if d!=TYPES[out]: raise Hold('dimension mismatch')

class Tree:
    """Four-way sparse address tree; exact OR signatures are derived, not authority."""
    def __init__(self,rules):
        tags=sorted({t for r in rules for t in self.tags(r)})
        self.bits={t:1<<i for i,t in enumerate(tags)}; self.root={}; self.rules=rules
        # 64 root slots, then 2-bit quadrants; deterministic for the snapshot only.
        for i,r in enumerate(rules):
            path=(i%64,)+tuple((i//64 >> s)&3 for s in range(0,2*max(1,((i//64).bit_length()+1)//2),2))
            m=sum(self.bits[t] for t in self.tags(r)); node=self.root
            for slot in path:
                node['mask']=node.get('mask',0)|m
                node=node.setdefault('children',{}).setdefault(slot,{})
            node['mask']=node.get('mask',0)|m; node.setdefault('items',[]).append((m,r))
    @staticmethod
    def tags(r): return {'out:'+r['out'],'op:'+r['op']}|{'in:'+x for x in r['ins']}
    def find(self,tags,trace,tick=lambda:None):
        if any(t not in self.bits for t in tags): return []
        mask=sum(self.bits[t] for t in set(tags)); found=[]
        def visit(n,p):
            tick();passed=(n.get('mask',0)&mask)==mask
            trace.append({'event':'clue','path':list(p),'pass':passed})
            if not passed:return
            for m,r in n.get('items',[]):
                tick()
                if (m&mask)==mask:found.append(r)
            for k,c in sorted(n.get('children',{}).items()):visit(c,p+(k,))
        visit(self.root,());return found

class Engine:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.executescript('''CREATE TABLE IF NOT EXISTS rules(id TEXT PRIMARY KEY, body TEXT NOT NULL, active INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS macros(key TEXT PRIMARY KEY, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS metadata(k TEXT PRIMARY KEY,v TEXT NOT NULL);
        INSERT OR IGNORE INTO metadata VALUES('schema','1');''')
        if self.db.execute("SELECT v FROM metadata WHERE k='schema'").fetchone()[0]!='1':raise Hold('schema')
    def close(self):self.db.close()
    def active(self):
        rs=[]
        for rid,body in self.db.execute('SELECT id,body FROM rules WHERE active=1 ORDER BY id'):
            r=json.loads(body)
            if digest(r)!=rid:raise Hold('rule digest mismatch')
            validate_rule(r['out'],r['ins'],r['op']);rs.append(dict(r,id=rid))
        if len({r['out'] for r in rs})!=len(rs):raise Hold('ambiguous producers')
        return rs
    def register(self,out,ins,op):
        validate_rule(out,ins,op)
        r={'out':out,'ins':list(ins),'op':op};rid=digest(r)
        with self.db:
            if any(x['out']==out and x['id']!=rid for x in self.active()):raise Hold('ambiguous producers')
            # Revoked identity cannot silently be restored; owner must migrate in later design.
            prev=self.db.execute('SELECT active FROM rules WHERE id=?',(rid,)).fetchone()
            if prev and not prev[0]:raise Hold('revoked rule')
            self.db.execute('INSERT OR IGNORE INTO rules VALUES(?,?,1)',(rid,canonical(r)))
        return rid
    def revoke(self,rid):
        with self.db:
            self.db.execute('UPDATE rules SET active=0 WHERE id=?',(rid,))
            for k,body in self.db.execute('SELECT key,body FROM macros').fetchall():
                if rid in json.loads(body)['plan']:self.db.execute('DELETE FROM macros WHERE key=?',(k,))
    def query(self,goal,inputs,budget=128,learn=True):
        trace=[]; work=0
        def tick():
            nonlocal work
            work+=1
            if work>budget:raise Hold('budget')
        try:
            if type(budget) is not int or not 1<=budget<=100000:raise Hold('invalid budget')
            if goal not in TYPES:raise Hold('unknown goal')
            if len(inputs)>len(TYPES):raise Hold('inputs')
            env={}
            for k,(v,u) in inputs.items():
                if UNITS.get(k)!=u or type(v) not in (int,str):raise Hold('unit/value')
                if len(str(v))>128 or not re.fullmatch(r'[+-]?[0-9]+(?:/[1-9][0-9]*)?',str(v)):raise Hold('numeric input format/limit')
                env[k]=validate_value(k,F(v))
            # A supplied derived quantity is not allowed to bypass an active producer.
            rs=self.active();byid={r['id']:r for r in rs}
            if set(env)&{r['out'] for r in rs}:raise Hold('derived input conflict')
            tree=Tree(rs); key=digest([goal,sorted(env)]); plan=[]; seen=set(env); visiting=set()
            def derive(k):
                if k in seen:return
                if k in visiting:raise Hold('cycle')
                tick();visiting.add(k); matches=tree.find(['out:'+k],trace,tick)
                if len(matches)!=1:raise Hold('missing or ambiguous: '+k)
                r=matches[0]
                for x in r['ins']:derive(x)
                plan.append(r['id']);seen.add(k);visiting.remove(k)
            cached=self.db.execute('SELECT body FROM macros WHERE key=?',(key,)).fetchone()
            # Cache only validated plan for this exact input signature and rule snapshot.
            snapshot=digest(sorted(byid)); hit=False
            if cached:
                m=json.loads(cached[0]);hit=m.get('snapshot')==snapshot
                if hit:
                    if digest(m['plan'])!=m.get('plan_digest'):raise Hold('macro digest mismatch')
                    plan=m['plan'];trace.append({'event':'macro_hit','key':key})
            if not hit:derive(goal)
            # Verify structural plan against current rules, then execute guarded ops.
            # Guard checks are repeated for every new input; sample agreement is not a proof.
            used=set(env)
            for rid in plan:
                tick();r=byid.get(rid)
                if not r or r['out'] in used or not set(r['ins'])<=used:raise Hold('invalid plan')
                a,b=(env[k] for k in r['ins'])
                if r['op']=='div':
                    if not b:raise Hold('division by zero')
                    v=a/b
                elif r['op']=='mul':v=a*b
                elif r['op']=='add':v=a+b
                else:raise Hold('opcode')
                env[r['out']]=validate_value(r['out'],v);used.add(r['out'])
                trace.append({'event':'spark','rule':rid,'inputs':r['ins'],'out':r['out'],'value':str(v)})
            if goal not in env:raise Hold('incomplete')
            if learn and not hit and len(plan)>1:
                m={'plan':plan,'snapshot':snapshot,'plan_digest':digest(plan)}
                with self.db:self.db.execute('INSERT OR REPLACE INTO macros VALUES(?,?)',(key,canonical(m)))
                trace.append({'event':'consolidated','key':key,'rules':len(plan)})
            return {'status':'OK','value':str(env[goal]),'unit':UNITS[goal],'work':work,'trace':trace,'cache_hit':hit}
        except (Hold,ValueError,TypeError,ZeroDivisionError,KeyError) as e:
            return {'status':'HOLD','reason':str(e),'work':work,'trace':trace}


def selftest():
    rng=random.Random(8008);report={};checks=defaultdict(int)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'genesis.sqlite';e=Engine(p)
        ohm=e.register('I',['U','R'],'div');e.register('P',['U','I'],'mul')
        e.register('AREA',['L','W'],'mul');e.register('VOL',['AREA','H'],'mul')
        q=lambda u,r:{'U':(u,'V'),'R':(r,'ohm')}
        first=e.query('P',q(24,6));assert first['value']=='96' and not first['cache_hit'];checks['first_derivation']+=1
        report['first_trace']=first;e.close();e=Engine(p)
        second=e.query('P',q(30,5));assert second['value']=='180' and second['cache_hit'];checks['restart']+=1
        report['restart_trace']=second
        cases=[(rng.randrange(-1000,1001),rng.randrange(1,101)) for _ in range(500)]
        for u,r in cases:
            a=e.query('P',q(u,r));assert a['status']=='OK' and F(a['value'])==F(u*u,r);checks['heldout_electrical']+=1
        for _ in range(200):
            l,w,h=[rng.randrange(1,101) for _ in range(3)];a=e.query('VOL',{'L':(l,'m'),'W':(w,'m'),'H':(h,'m')});assert a['status']=='OK' and F(a['value'])==l*w*h;checks['heldout_geometry']+=1
        for inp,goal,limit in [(q(2,0),'P',128),(q(2,-1),'P',128),({'U':(24,'A'),'R':(6,'ohm')},'P',128),({'U':(24,'V')},'P',128),(q(2,1),'P',1),({'I':(2,'A'),**q(24,6)},'P',128),(q(2,1),'unknown',128),(q('1e1000000000',1),'P',128),(q(2,1),'P',-1)]:
            assert e.query(goal,inp,limit)['status']=='HOLD';checks['guards']+=1
        for args in [('P',['L','W'],'mul'),('I',['U','R'],'eval'),('I',['I','I'],'add')]:
            try:e.register(*args)
            except Hold:checks['registration_reject']+=1
            else:raise AssertionError('bad rule admitted')
        # Corrupt cache is rejected instead of trusted. Restore exact bytes for other checks.
        key=digest(['P',['R','U']]);body=e.db.execute('SELECT body FROM macros WHERE key=?',(key,)).fetchone()[0]
        bad=json.loads(body);bad['plan'].reverse()
        with e.db:e.db.execute('UPDATE macros SET body=? WHERE key=?',(canonical(bad),key))
        assert e.query('P',q(2,1))['status']=='HOLD';checks['corrupt_cache']+=1
        with e.db:e.db.execute('UPDATE macros SET body=? WHERE key=?',(body,key))
        e.register('X',['Y','Z'],'add');e.register('Y',['X','Z'],'add')
        assert e.query('X',{'Z':(1,'m')})['status']=='HOLD';checks['cycle']+=1
        e.query('P',q(2,1));assert e.query('P',q(2,1))['cache_hit'];e.revoke(ohm)
        assert e.query('P',q(24,6))['status']=='HOLD';checks['revocation']+=1
        e.close();e=Engine(p);assert e.query('P',q(24,6))['status']=='HOLD';checks['revocation_after_restart']+=1
        assert e.query('VOL',{'L':(2,'m'),'W':(3,'m'),'H':(4,'m')})['value']=='24';checks['unrelated_survives']+=1
        e.close()
    # Synthetic clue search: compare complete result sets with flat filtering.
    rs=[{'id':str(i),'out':f'v{i%31}','ins':[f'i{i%17}',f'j{i%9}'],'op':['add','mul','div'][i%3]} for i in range(4096)]
    tree=Tree(rs)
    for _ in range(300):
        tags={f'out:v{rng.randrange(35)}',f'in:i{rng.randrange(20)}'}
        found={x['id'] for x in tree.find(tags,[])};expected={x['id'] for x in rs if tags<=Tree.tags(x)}
        assert found==expected;checks['exact_clue']+=1
    report['checks']=dict(checks);report['total']=sum(checks.values());report['python']=sys.version.split()[0];report['sqlite']=sqlite3.sqlite_version
    return report

if __name__=='__main__':print(json.dumps(selftest(),indent=2))
