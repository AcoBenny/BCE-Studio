"""BCE-008-B: single-writer relational reference core, stdlib; trusted DSL only."""
import json, sqlite3, re
from collections import Counter, defaultdict, deque
from pathlib import Path

from genesis import canonical as canon, digest, Hold, TYPES, validate_rule, validate_value, F
def var(x): return isinstance(x,str) and x.startswith('?')
def pred(a): return a[0][1:] if a[0].startswith('!') else a[0]
def opposite(p): return p[1:] if p.startswith('!') else '!'+p
def address(slot):
    n=slot-1
    if not 0<=n<16384: raise Hold('cell capacity')
    return (n>>8,)+tuple((n>>s)&3 for s in (6,4,2,0))

def quantity(t,x):
    if not isinstance(x,str) or len(x)>128 or not re.fullmatch(r'[+-]?[0-9]+(?:/[1-9][0-9]*)?',x):raise Hold('quantity format')
    v=validate_value(t,F(x))
    if str(v)!=x:raise Hold('quantity not canonical')
    return v

def tags(b):
    a=b['atom'] if b['kind']=='fact' else b['head']
    return {f"kind:{b['kind']}", 'out:'+a[0]}|({'value:'+str(v) for v in a[1:] if not var(v)})|({'in:'+x[0] for x in b.get('body',[])})

class Index:
    def __init__(self):
        self.cells={}; self.leaf={}; self.count=defaultdict(Counter); self.post=defaultdict(set); self.head=defaultdict(set)
    def change(self,c,add):
        rid,slot,b=c; path=address(slot); ts=tags(b); a=b['atom'] if b['kind']=='fact' else b['head']; sign=1 if add else -1
        if add: self.cells[rid]=c; self.leaf[path]=rid
        else: del self.cells[rid]; del self.leaf[path]
        for t in ts:
            if add:self.post[t].add(rid)
            else:self.post[t].remove(rid)
        if add:self.head[a[0]].add(rid)
        else:self.head[a[0]].remove(rid)
        for i in range(len(path)+1):
            p=path[:i]; cnt=self.count[p]
            for t in ts:
                cnt[t]+=sign
                if cnt[t]==0:del cnt[t]
            if not cnt:del self.count[p]
    def find(self,ts,route='tree',emit=lambda **x:None,tick=lambda:None):
        ts=set(ts); found=[]
        if route=='inverted':
            tick(); sets=sorted((self.post.get(t,set()) for t in ts),key=len)
            return sorted(set.intersection(*sets) if sets else self.cells)
        if route!='tree':raise Hold('search route')
        def visit(p):
            if p not in self.count:return
            tick(); ok=ts<=self.count[p].keys();emit(event='clue',path=p,passed=ok)
            if not ok:return
            if p in self.leaf:
                rid=self.leaf[p]
                if ts<=tags(self.cells[rid][2]):found.append(rid)
            else:
                for i in range(64 if not p else 4):visit(p+(i,))
        visit(());return sorted(found)

class Core:
    def __init__(self,path,schema):
        if not isinstance(schema,dict) or not schema or len(schema)>256 or any(not isinstance(p,str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,47}',p) or not isinstance(t,list) or not 1<=len(t)<=4 or any(k not in ('obj','int') and k not in TYPES for k in t) for p,t in schema.items()):raise Hold('schema')
        self.schema=json.loads(canon(schema));self.db=sqlite3.connect(path);self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS cell(slot INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT UNIQUE NOT NULL,body TEXT NOT NULL,active INTEGER NOT NULL CHECK(active IN(0,1)));
        CREATE TABLE IF NOT EXISTS dep(child TEXT REFERENCES cell(id),parent TEXT REFERENCES cell(id),PRIMARY KEY(child,parent));
        CREATE INDEX IF NOT EXISTS dep_parent ON dep(parent);''')
        with self.db:self.db.execute('INSERT OR IGNORE INTO meta VALUES(?,?)',('schema',canon(self.schema)))
        if self.db.execute("SELECT v FROM meta WHERE k='schema'").fetchone()[0]!=canon(self.schema):raise Hold('schema mismatch')
        self.idx=Index(); self.reload();self.version=self.db.execute('PRAGMA data_version').fetchone()[0]
    def close(self):self.db.close()
    def fresh(self):
        if self.db.execute('PRAGMA data_version').fetchone()[0]!=self.version:raise Hold('external update: reopen')
    def reload(self):
        ix=Index(); allcells={}; active=set()
        for slot,rid,raw,on in self.db.execute('SELECT slot,id,body,active FROM cell ORDER BY slot'):
            b=json.loads(raw);address(slot)
            if digest(b)!=rid:raise Hold('cell digest')
            self.validate(b);allcells[rid]=b
            if on:active.add(rid);ix.change((rid,slot,b),True)
        edges=defaultdict(set)
        for child,parent in self.db.execute('SELECT child,parent FROM dep'):edges[child].add(parent)
        for rid,b in allcells.items():
            ds=b.get('deps',[])
            if edges[rid]!=set(ds) or any(x not in allcells for x in ds) or (rid in active and not set(ds)<=active):raise Hold('dependency integrity')
            if b['kind']=='macro' and b!=unfold(ds[0],allcells[ds[0]],ds[1],allcells[ds[1]],b['at']):raise Hold('macro integrity')
        if set(edges)-set(allcells):raise Hold('orphan dependency')
        self.idx=ix
    def atom(self,a,types,ground=False):
        if not isinstance(a,list) or not a or not isinstance(a[0],str) or pred(a) not in self.schema or len(a)!=len(self.schema[pred(a)])+1:raise Hold('atom')
        for x,t in zip(a[1:],self.schema[pred(a)]):
            if var(x) and not ground:
                if not re.fullmatch(r'\?[a-zA-Z0-9_]{1,63}',x) or types.setdefault(x,t)!=t:raise Hold('variable type')
            elif t=='obj' and (not isinstance(x,str) or not re.fullmatch(r'[A-Za-z0-9_:.\-]{1,96}',x)):raise Hold('object')
            elif t=='int' and (type(x)!=int or abs(x)>10**12):raise Hold('integer')
            elif t in TYPES:quantity(t,x)
        return a
    def validate(self,b):
        if not isinstance(b,dict):raise Hold('cell shape')
        k=b.get('kind'); ty={}
        if k=='fact':
            if set(b)!={'kind','atom'}:raise Hold('fact fields')
            self.atom(b['atom'],ty,True);return
        fields={'kind','head','body','guards'}|({'deps','at'} if k=='macro' else set())
        if k not in ('rule','macro') or set(b)!=fields or not isinstance(b['body'],list) or not 1<=len(b['body'])<=8 or not isinstance(b['guards'],list) or len(b['guards'])>8:raise Hold('rule shape')
        if k=='macro' and (not isinstance(b['deps'],list) or len(b['deps'])!=2 or any(not isinstance(x,str) or not re.fullmatch(r'[0-9a-f]{64}',x) for x in b['deps']) or len(set(b['deps']))!=2 or type(b['at'])!=int):raise Hold('macro deps')
        for a in b['body']:self.atom(a,ty)
        for g in b['guards']:
            if isinstance(g,list) and len(g)==6 and g[0]=='calc':
                _,op,out,x,y,z=g
                if not all(map(var,(x,y,z))) or ty.get(x) not in TYPES or ty.get(y) not in TYPES or out not in TYPES or (z in ty and ty[z]!=out):raise Hold('calc types')
                validate_rule(out,[ty[x],ty[y]],op);ty[z]=out;continue
            if not isinstance(g,list) or len(g)!=3 or g[0] not in ('eq','neq','gt','ge'):raise Hold('guard')
            def typeof(v):
                if var(v):return ty.get(v)
                if type(v)==int and abs(v)<=10**12:return 'int'
                if isinstance(v,str) and re.fullmatch(r'[A-Za-z0-9_:.\-]{1,96}',v):return 'obj'
            t=typeof(g[1]);u=typeof(g[2])
            if t is None or t!=u or (g[0] in ('gt','ge') and t!='int'):raise Hold('guard types')
        before=set(ty);self.atom(b['head'],ty)
        if set(ty)!=before:raise Hold('unbound head')
    def add(self,b,internal=False):
        self.fresh();self.validate(b)
        if b['kind']=='macro':
            if not internal or not all(x in self.idx.cells for x in b['deps']):raise Hold('macro authority')
            a,c=b['deps']
            if b!=unfold(a,self.idx.cells[a][2],c,self.idx.cells[c][2],b['at']):raise Hold('macro proof')
        rid=digest(b);old=self.db.execute('SELECT active FROM cell WHERE id=?',(rid,)).fetchone()
        if old:
            if not old[0]:raise Hold('revoked identity')
            return rid
        with self.db:
            cur=self.db.execute('INSERT INTO cell(id,body,active) VALUES(?,?,1)',(rid,canon(b)));slot=cur.lastrowid;address(slot)
            for p in b.get('deps',[]):self.db.execute('INSERT INTO dep VALUES(?,?)',(rid,p))
        self.idx.change((rid,slot,json.loads(canon(b))),True);return rid
    def fact(self,*a):return self.add({'kind':'fact','atom':list(a)})
    def rule(self,head,body,guards=()):return self.add({'kind':'rule','head':head,'body':body,'guards':list(guards)})
    def revoke(self,rid):
        self.fresh()
        if rid not in self.idx.cells:raise Hold('inactive cell')
        seen=set();q=deque([rid])
        with self.db:
            while q:
                r=q.popleft()
                if r in seen or r not in self.idx.cells:continue
                seen.add(r);q.extend(x[0] for x in self.db.execute('SELECT child FROM dep WHERE parent=? ORDER BY child',(r,)))
                self.db.execute('UPDATE cell SET active=0 WHERE id=?',(r,))
        for r in sorted(seen):self.idx.change(self.idx.cells[r],False)
        return sorted(seen)
    def inspect(self,rid):
        self.fresh();rid,slot,b=self.idx.cells[rid];p=address(slot);a=b['atom'] if b['kind']=='fact' else b['head']
        return {'id':rid,'address':list(p),'hex':hex(slot-1),'clues':sorted(tags(b)),'body':json.loads(canon(b)),'links':sorted(b.get('deps',[])),'consumers':sorted(self.idx.post.get('in:'+a[0],set())),'producers':sorted({x for atom in b.get('body',[]) for x in self.idx.head.get(atom[0],set())})}
    def demand_plan(self,goal,tick):
        return {}
    def head_candidates(self,p,demand,route,emit,tick):
        return self.idx.find({'out:'+p},route,emit,tick)
    def query(self,goal,budget=100000,learn=False,route='inverted',trace=True):
        events=[];work=0; proof={};used=[];matches=[]
        def emit(**e):
            if trace:events.append(e)
        def tick():
            nonlocal work
            if work>=budget:raise Hold('budget exhausted')
            work+=1
        def result(status,reason='',new=None):
            if status!='HOLD':self.fresh()
            return {'status':status,'reason':reason,'goal':goal,'work':work,'events':events,'proof':used if status=='OK' else [],'matches':matches if status=='OK' else [],'learned':new if status=='OK' else None}
        try:
            self.fresh()
            if type(budget)!=int or not 1<=budget<=1000000:raise Hold('budget')
            self.atom(goal,{});demand=self.demand_plan(goal,tick)
            if demand:emit(event='demand_plan',bindings=demand)
            target=None if any(map(var,goal[1:])) else tuple(goal);needed=set();q=deque([goal[0]])
            rules={};facts=defaultdict(set);columns=defaultdict(set);agenda=deque();cons=defaultdict(list)
            def put(a,rid,parents):
                if a[0] in demand and a[1]!=demand[a[0]]:return
                if a in proof:return
                proof[a]=(rid,parents);facts[a[0]].add(a)
                for i,x in enumerate(a[1:],1):columns[(a[0],i,x)].add(a)
                agenda.append(a);emit(event='spark',cell=rid,atom=a,parents=parents)
            while q:
                p=q.popleft()
                if p in needed:continue
                tick();needed.add(p);q.append(opposite(p))
                for rid in self.head_candidates(p,demand,route,emit,tick):
                    tick();b=self.idx.cells[rid][2]
                    if b['kind']=='fact':put(tuple(b['atom']),rid,[])
                    else:
                        if p in demand and not var(b['head'][1]) and b['head'][1]!=demand[p]:continue
                        rules[rid]=b
                        for a in b['body']:q.append(a[0])
            for rid,b in sorted(rules.items()):
                for i,a in enumerate(b['body']):cons[a[0]].append((rid,i))
            def bind(p,a,env):
                if p[0]!=a[0]:return None
                e=env.copy()
                for x,y in zip(p[1:],a[1:]):
                    if var(x):
                        if x in e and e[x]!=y:return None
                        e[x]=y
                    elif x!=y:return None
                return e
            def val(x,e):return e[x] if var(x) else x
            def join(rid,b,order,i,e,parents):
                h=b['head']; bound=demand.get(h[0]); first=h[1]
                if h[0] in demand and ((var(first) and first in e and e[first]!=bound) or (not var(first) and first!=bound)):return
                if i==len(order):
                    e=e.copy()
                    for g in b['guards']:
                        tick()
                        if g[0]=='calc':
                            _,op,t,x,y,z=g;a,c=F(val(x,e)),F(val(y,e))
                            try:
                                v=str(validate_value(t,{'mul':lambda:a*c,'div':lambda:a/c,'add':lambda:a+c}[op]()));quantity(t,v)
                            except (Hold,ZeroDivisionError):emit(event='guard_reject',cell=rid);return
                            if z in e and e[z]!=v:emit(event='guard_reject',cell=rid);return
                            e[z]=v;continue
                        op,a,c=g;x,y=val(a,e),val(c,e)
                        if not {'eq':lambda:x==y,'neq':lambda:x!=y,'gt':lambda:x>y,'ge':lambda:x>=y}[op]():emit(event='guard_reject',cell=rid);return
                    put(tuple(val(x,e) for x in b['head']),rid,parents);return
                p=b['body'][order[i]]
                candidates=[columns.get((p[0],j,val(x,e)),set()) for j,x in enumerate(p[1:],1) if not var(x) or x in e]
                for a in sorted(min(candidates,key=len) if candidates else facts[p[0]]):
                    tick();n=bind(p,a,e)
                    if n is not None:join(rid,b,order,i+1,n,parents+[a])
            while agenda:
                a=agenda.popleft();tick()
                for rid,i in cons[a[0]]:
                    tick();b=rules[rid];e=bind(b['body'][i],a,{})
                    if e is not None:join(rid,b,[j for j in range(len(b['body'])) if j!=i],0,e,[a])
            # Conservative conflict policy: any explicit contradiction in relevant closure blocks.
            functional={}
            for a in proof:
                tick()
                if (opposite(a[0]),)+a[1:] in proof:return result('CONFLICT','opposed facts in relevant closure')
                ts=self.schema[pred(a)]
                if not a[0].startswith('!') and ts[-1] in TYPES and all(t=='obj' for t in ts[:-1]):
                    if functional.setdefault(a[:-1],a[-1])!=a[-1]:return result('CONFLICT','inconsistent quantity for one object')
            if target is None:
                for a in sorted(facts[goal[0]]):
                    tick()
                    if bind(goal,a,{}) is not None:matches.append(a)
            elif target in proof:matches.append(target)
            if not matches:return result('REFUTED' if target is not None and (opposite(target[0]),)+target[1:] in proof else 'UNKNOWN')
            stack=list(reversed(matches));seen=set()
            while stack:
                a=stack.pop()
                if a in seen:continue
                tick();seen.add(a);rid,ps=proof[a];used.append({'atom':a,'cell':rid,'parents':ps});stack.extend(reversed(ps))
            new=None
            if learn:
                for row in used:
                    outer=row['cell'];b=rules.get(outer)
                    if not b:continue
                    for a in row['parents']:
                        inner=proof[a][0]
                        if inner==outer or inner not in rules:continue
                        for i,p in enumerate(b['body']):
                            if p[0]!=a[0]:continue
                            tick()
                            try:macro=unfold(outer,b,inner,rules[inner],i);new=self.add(macro,True)
                            except Hold:continue
                            emit(event='consolidated',cell=new,dependencies=macro['deps']);return result('OK',new=new)
            return result('OK')
        except Hold as ex:return result('HOLD',str(ex))

def unfold(outer,b,inner,c,i):
    """Sound one-step Horn unfolding for distinct variable-only producer head."""
    if b['kind']=='fact' or c['kind']=='fact' or not 0<=i<len(b['body']):raise Hold('unfold shape')
    p=b['body'][i];h=c['head'];vs=h[1:]
    if p[0]!=h[0] or len(p)!=len(h) or not all(map(var,vs)) or len(set(vs))!=len(vs):raise Hold('unfold pattern')
    used={x for a in [b['head'],*b['body'],*b['guards']] for x in a if var(x)};mapping=dict(zip(vs,p[1:]));n=0
    for a in [*c['body'],*c['guards']]:
        for x in a:
            if var(x) and x not in mapping:
                while '?fresh'+str(n) in used:n+=1
                mapping[x]='?fresh'+str(n);used.add(mapping[x]);n+=1
    sub=lambda a:[mapping.get(x,x) for x in a]
    return {'kind':'macro','head':b['head'],'body':b['body'][:i]+[sub(a) for a in c['body']]+b['body'][i+1:],'guards':[sub(g) for g in c['guards']]+b['guards'],'deps':[outer,inner],'at':i}
