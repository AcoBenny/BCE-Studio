"""BCE-008-C, conservative demand slicing and bounded query-result cache.
Derived caches only, SQLite remains sole authority; trusted single writer.
HDC never supplies truth or changes which exact candidates are examined.
"""
from collections import defaultdict, OrderedDict, deque
from copy import deepcopy
from functools import lru_cache
from hashlib import shake_256
from core import Core, Hold, var, opposite, pred, TYPES, tags, canon, address

BITS=1024
MASK=(1<<BITS)-1
@lru_cache(maxsize=4096)
def hv(feature):
    return int.from_bytes(shake_256(('BCE-C-v1:'+feature).encode()).digest(BITS//8),'little')

def bundle(features):
    # Bit-sliced exact majority; deterministic pseudorandom tie breaks.
    fs=sorted(set(features)); n=len(fs)
    if not n:return 0
    planes=[]
    for f in fs:
        carry=hv(f); i=0
        while carry:
            if i==len(planes):planes.append(carry);break
            carry,planes[i]=planes[i]&carry,planes[i]^carry;i+=1
    threshold=n//2+1; equal=MASK; above=0
    for i in reversed(range(max(len(planes),threshold.bit_length()))):
        x=planes[i] if i<len(planes) else 0
        if (threshold>>i)&1:equal &= x
        else:above |= equal & x;equal &= MASK^x
    majority=above|equal
    if n%2==0:
        eq=MASK
        for i in range(max(len(planes),(n//2).bit_length())):
            x=planes[i] if i<len(planes) else 0
            eq &= x if ((n//2)>>i)&1 else MASK^x
        majority |= eq & hv('tie')
    return majority

def atom_features(a,role='out'):
    return {role+':'+a[0]}|{f'{role}:{a[0]}:{i}:{x}' for i,x in enumerate(a[1:],1) if not var(x)}

def features(b):
    a=b['atom'] if b['kind']=='fact' else b['head']
    fs=tags(b)|atom_features(a)
    for body in b.get('body',[]):fs|=atom_features(body,'in')
    for g in b.get('guards',[]):fs.add('guard:'+g[0]+(':'+g[1] if g[0]=='calc' else ''))
    return frozenset(fs)

class AdaptiveCore(Core):
    def __init__(self,path,schema,cache_entries=128,cache_bytes=2_000_000):
        if type(cache_entries)!=int or not 0<=cache_entries<=1024 or type(cache_bytes)!=int or not 0<=cache_bytes<=16_000_000:raise Hold('cache capacity')
        super().__init__(path,schema)
        self.cache=OrderedDict();self.cache_bytes=0;self.entry_limit=cache_entries;self.byte_limit=cache_bytes
        self.watch=defaultdict(set);self.producers=defaultdict(dict);self.first=defaultdict(set);self.vectors={};self.descriptors={}
        self.metrics=defaultdict(int)
        for rid,_,b in self.idx.cells.values():self._index(rid,b)
    def _index(self,rid,b):
        a=b['atom'] if b['kind']=='fact' else b['head']
        if b['kind']!='fact':self.producers[a[0]][rid]=b
        else:self.first[(a[0],a[1])].add(rid)
        f=features(b);self.descriptors[rid]=f;self.vectors[rid]=bundle(f)
    def _drop(self,key):
        r,ps,size=self.cache.pop(key);self.cache_bytes-=size
        for p in ps:
            self.watch[p].discard(key)
            if not self.watch[p]:del self.watch[p]
    def _invalidate(self,ps):
        keys=set().union(*(self.watch.get(p,set()) for p in ps)) if ps else set()
        for k in keys:self._drop(k)
        self.metrics['invalidated']+=len(keys)
    def add(self,b,internal=False):
        rid=super().add(b,internal)
        if rid not in self.vectors:
            self._index(rid,self.idx.cells[rid][2]);a=b['atom'] if b['kind']=='fact' else b['head'];self._invalidate({a[0]})
        return rid
    def revoke(self,rid):
        self.fresh();old={};pending=deque([rid])
        while pending:
            r=pending.popleft()
            if r in old or r not in self.idx.cells:continue
            old[r]=self.idx.cells[r][2];pending.extend(x[0] for x in self.db.execute('SELECT child FROM dep WHERE parent=?',(r,)))
        removed=super().revoke(rid);ps=set()
        for r in removed:
            self.descriptors.pop(r);self.vectors.pop(r)
            # Read the predicate from the authoritative body, not approximate feature strings.
            p=(old[r]['atom'] if old[r]['kind']=='fact' else old[r]['head'])[0]
            ps.add(p);self.producers[p].pop(r,None)
            if old[r]['kind']=='fact':
                a=old[r]['atom'];k=(a[0],a[1]);self.first[k].discard(r)
                if not self.first[k]:del self.first[k]
        self._invalidate(ps);return removed
    def dependencies(self,p,tick=lambda:None):
        seen=set();q=deque([p])
        while q:
            p=q.popleft()
            if p in seen:continue
            tick();seen.add(p);q.append(opposite(p))
            for b in self.producers.get(p,{}).values():
                tick();q.extend(a[0] for a in b['body'])
        return seen
    def demand_plan(self,goal,tick):
        if var(goal[1]) or goal[0].startswith('!'):return {}
        ps=self.dependencies(goal[0],tick)
        # Preserve BCE-B's deliberately broad conflict semantics; no slicing if conflicts possible.
        if any((p.startswith('!') and self.idx.head.get(p)) or any(t in TYPES for t in self.schema[pred([p])]) for p in ps):return {}
        # Monotonic demand propagation: None means unbound; widening dominates any constant.
        values={goal[0]:goal[1]};q=deque([goal[0]])
        while q:
            p=q.popleft();tick();v=values[p]
            for b in self.producers.get(p,{}).values():
                tick();h=b['head'][1]
                if v is not None and not var(h) and h!=v:continue
                for a in b['body']:
                    tick();w=v if v is not None and var(h) and a[1]==h else None
                    if a[0] not in values:values[a[0]]=w;q.append(a[0])
                    elif values[a[0]] is not None and values[a[0]]!=w:values[a[0]]=None;q.append(a[0])
        return {p:v for p,v in values.items() if v is not None}
    def head_candidates(self,p,demand,route,emit,tick):
        if route=='tree':return super().head_candidates(p,demand,route,emit,tick)
        tick()
        if p in demand:
            ids=set(self.producers.get(p,{}))|self.first.get((p,demand[p]),set())
        else:ids=self.idx.head.get(p,set())
        emit(event='indexed_candidates',predicate=p,count=len(ids),binding=demand.get(p))
        return sorted(ids)
    def query(self,goal,budget=100000,learn=False,route='auto',trace=True):
        # Cache entries are completed observations of this exact goal, not newly inferred facts.
        # No cache for learning, explicit tree traversal or trace-heavy closure replay.
        if route=='auto':route='inverted'
        self.metrics['queries']+=1
        try:
            self.fresh()
            if type(budget)!=int or not 1<=budget<=1000000:raise Hold('budget')
            self.atom(goal,{})
            if route not in ('inverted','tree'):raise Hold('search route')
        except Hold as exc:return {'status':'HOLD','reason':str(exc),'goal':goal,'work':0,'events':[],'proof':[],'matches':[],'learned':None,'cache_hit':False}
        key=canon(goal);eligible=not learn and route=='inverted' and self.entry_limit>0 and self.byte_limit>0
        if eligible and key in self.cache:
            r,ps,size=self.cache[key]
            work=1+len(r['proof'])+len(r['matches'])
            if work<=budget:
                try:self.fresh()
                except Hold as exc:return {'status':'HOLD','reason':str(exc),'goal':goal,'work':0,'events':[],'proof':[],'matches':[],'learned':None,'cache_hit':False}
                self.cache.move_to_end(key);self.metrics['hits']+=1
                out=deepcopy(r);out.update(work=work,events=[{'event':'proof_cache_hit','source_work':r['work'],'dependencies':sorted(ps),'proof_cells':[p['cell'] for p in r['proof']]}] if trace else [],cache_hit=True,route='cache')
                return out
        self.metrics['misses']+=1
        r=self.evaluate(goal,budget,learn,route,trace);r['cache_hit']=False;r['route']=route
        if eligible and r['status']!='HOLD':
            self.store_result(key,r,self.dependencies(goal[0]))
        return r
    def store_result(self,key,r,ps):
        if self.entry_limit<=0 or self.byte_limit<=0 or r['status']=='HOLD':return
        entry=deepcopy(r);entry['events']=[];ps=set(ps);size=len(canon(entry).encode())+len(canon(sorted(ps)).encode())
        if size<=self.byte_limit:
            if key in self.cache:self._drop(key)
            while self.cache and (len(self.cache)>=self.entry_limit or self.cache_bytes+size>self.byte_limit):self._drop(next(iter(self.cache)));self.metrics['evicted']+=1
            self.cache[key]=(entry,ps,size);self.cache_bytes+=size
            for p in ps:self.watch[p].add(key)
    def evaluate(self,goal,budget,learn,route,trace):
        return super().query(goal,budget,learn,route,trace)
    def inspect(self,rid):
        r=super().inspect(rid);r['semantic_clues']=sorted(self.descriptors[rid]);r['hdc_hex']=f'{self.vectors[rid]:0{BITS//4}x}';r['hdc_bits']=BITS;r['clue_kind']='derived structural features; not semantic truth';return r
    def suggest(self,goal,k=5,method='hdc',budget=16384):
        self.fresh();self.atom(goal,{})
        if type(k)!=int or not 1<=k<=32 or type(budget)!=int or not 1<=budget<=16384 or method not in ('hdc','jaccard'):raise Hold('suggest bounds')
        fs=atom_features(goal);q=bundle(fs);candidates=[];ids=sorted(self.idx.cells)
        if len(ids)>budget:return {'status':'HOLD','reason':'candidate budget','candidates':[],'examined':0,'authoritative':False}
        for rid in ids:
            other=self.descriptors[rid]
            score=1-(q^self.vectors[rid]).bit_count()/BITS if method=='hdc' else len(fs&other)/len(fs|other)
            candidates.append((score,rid))
        self.fresh()
        return {'status':'CANDIDATES','method':method,'examined':len(ids),'authoritative':False,'candidates':[{'id':rid,'similarity':score,'address':list(address(self.idx.cells[rid][1]))} for score,rid in sorted(candidates,key=lambda x:(-x[0],x[1]))[:k]]}

    def context_suggest(self,entity,k=5,method='hdc',budget=16384):
        """Derived role/neighbourhood signatures; no new facts, no ontology inference.
        Full active-fact pass, no persistent secondary graph. Same candidate scope for both methods.
        """
        import re
        self.fresh()
        if not isinstance(entity,str) or not re.fullmatch(r'[A-Za-z0-9_:.\-]{1,96}',entity) or type(k)!=int or not 1<=k<=32 or type(budget)!=int or not 1<=budget<=16384 or method not in ('hdc','jaccard'):raise Hold('context bounds')
        if len(self.idx.cells)>budget:return {'status':'HOLD','reason':'cell budget','candidates':[],'examined':0,'authoritative':False}
        local=defaultdict(set);refs=defaultdict(set);links=defaultdict(list)
        for rid,slot,b in self.idx.cells.values():
            if b['kind']!='fact':continue
            a=b['atom'];ts=self.schema[pred(a)]
            positions=[i for i,t in enumerate(ts,1) if t=='obj']
            for i in positions:
                x=a[i];local[x].add(f'role:{a[0]}:{i}');refs[x].add(rid)
                for j in positions:
                    if j!=i:links[x].append((f'edge:{a[0]}:{i}>{j}',a[j]))
        if entity not in local:return {'status':'UNKNOWN','candidates':[],'examined':len(self.idx.cells),'authoritative':False}
        if len(local)>budget:return {'status':'HOLD','reason':'entity budget','candidates':[],'examined':len(self.idx.cells),'authoritative':False}
        def signature(x):
            f=set(local[x])
            for edge,y in links[x]:
                f.add(edge)
                for role in local[y]:f.add(edge+'|'+role)
            return f
        q=signature(entity);v=bundle(q) if method=='hdc' else 0;rows=[]
        for x in sorted(local):
            if x==entity:continue
            f=signature(x);score=1-(v^bundle(f)).bit_count()/BITS if method=='hdc' else len(q&f)/len(q|f)
            rid=min(refs[x]);rows.append({'entity':x,'id':rid,'similarity':score,'address':list(address(self.idx.cells[rid][1])),'shared_clues':sorted(q&f)})
        self.fresh();rows.sort(key=lambda r:(-r['similarity'],r['entity']))
        return {'status':'CANDIDATES','method':method,'examined':len(self.idx.cells),'entities':len(local)-1,'query_clues':sorted(q),'candidates':rows[:k],'authoritative':False}
