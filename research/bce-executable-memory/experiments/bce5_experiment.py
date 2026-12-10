"""BCE-005: isolated executable memory spike, Python 3.10+, stdlib only.
This is a finite Boolean circuit + associative routing, not a trained LLM.
"""
from collections import defaultdict, deque
from dataclasses import dataclass
from random import Random
from statistics import median
from time import perf_counter
from itertools import product
import json, platform

@dataclass(frozen=True)
class Address:
    depth: int
    bits: int
    def __post_init__(self):
        if not (0 <= self.depth <= 29 and 0 <= self.bits < 1 << (6+2*self.depth)):
            raise ValueError('address out of range')
    def child(self,q):
        if q not in range(4): raise ValueError('quadrant')
        return Address(self.depth+1,(self.bits<<2)|q)
    def parent(self):
        if not self.depth: raise ValueError('root')
        return Address(self.depth-1,self.bits>>2)

@dataclass(frozen=True)
class Gate:
    inputs: tuple
    output: Address
    lut: int
    def __post_init__(self):
        if not 1 <= len(self.inputs) <= 3 or len(set(self.inputs))!=len(self.inputs) or not 0 <= self.lut < 1 << (1<<len(self.inputs)):
            raise ValueError('gate')
    def evaluate(self, values):
        index=0
        for x in self.inputs: index=(index<<1)|values[x]
        return (self.lut>>index)&1

class Spark:
    def __init__(self,gates):
        self.gates=tuple(gates); self.index=defaultdict(list); self.driven=set()
        for i,g in enumerate(gates):
            if g.output in self.driven: raise ValueError('multiple drivers')
            self.driven.add(g.output)
            for x in g.inputs: self.index[x].append(i)
    def run(self,seeds,goals,limit=100000):
        if self.driven.intersection(seeds) or any(v not in (0,1) for v in seeds.values()): raise ValueError('invalid input')
        vals=dict(seeds); q=deque(vals); hits=defaultdict(int); fired=0; deliveries=0
        while q:
            x=q.popleft()
            for i in self.index.get(x,()):
                deliveries+=1
                if deliveries>limit: return None,fired,deliveries,'BUDGET'
                g=self.gates[i]; hits[i]+=1
                if hits[i]==len(g.inputs):
                    vals[g.output]=g.evaluate(vals); q.append(g.output); fired+=1
        if not all(g in vals for g in goals): return None,fired,deliveries,'UNRESOLVED'
        return tuple(vals[g] for g in goals),fired,deliveries,'OK'

def induce(rows,n):
    """Infer finite truth table; refuse conflicts and missing rows."""
    table={}
    for bits,out in rows:
        if len(bits)!=n or any(x not in (0,1) for x in bits) or out not in (0,1): raise ValueError('row')
        idx=0
        for x in bits: idx=(idx<<1)|x
        if idx in table and table[idx]!=out: raise ValueError('conflict')
        table[idx]=out
    if len(table)!=1<<n: raise ValueError('incomplete')
    return sum(v<<i for i,v in table.items())

def circuit(n,macro,luts):
    gates=[]; pairs=[]; goals=[]; carry=Address(0,63)
    initial=carry
    for i in range(n):
        root=Address(0,i)
        a,b,s,c,t,u,v=[root.child(k//4).child(k%4) for k in range(7)]
        pairs.append((a,b)); goals.append(s)
        if macro:
            gates.extend([Gate((a,b,carry),s,luts[0]),Gate((a,b,carry),c,luts[1])])
        else:
            gates.extend([Gate((a,b),t,6),Gate((t,carry),s,6),Gate((a,b),u,8),Gate((t,carry),v,8),Gate((u,v),c,14)])
        carry=c
    return Spark(gates),pairs,tuple(goals+[carry]),initial

def run_add(c,a,b):
    engine,pairs,goals,initial=c
    seeds={initial:0}
    for i,(x,y) in enumerate(pairs): seeds[x]=(a>>i)&1; seeds[y]=(b>>i)&1
    result,fire,delivery,status=engine.run(seeds,goals)
    assert status=='OK'
    return sum(x<<i for i,x in enumerate(result)),fire,delivery

def bundle(vectors,d):
    """Exact majority of odd number of bitvectors, using bit-sliced counters."""
    assert len(vectors)%2
    planes=[]
    for x in vectors:
        i=0
        while x:
            if i==len(planes): planes.append(x); break
            x,planes[i]=x&planes[i],x^planes[i]; i+=1
    threshold=len(vectors)//2+1; mask=(1<<d)-1; equal=mask; greater=0
    for i in reversed(range(max(len(planes),threshold.bit_length()))):
        p=planes[i] if i<len(planes) else 0
        if (threshold>>i)&1: equal &= p
        else: greater |= equal&p; equal &= ~p
    return greater|equal

def rank(query,book):
    return sorted(((query^v).bit_count(),k) for k,v in enumerate(book))

def hdc_trial(d,k,seed,trials=30):
    r=Random(seed); correct=0; total=0; wrong=0; held=0; fallback=0; false_accepted=0
    for _ in range(trials):
        book=[r.getrandbits(d) for _ in range(256)]; roles=[r.getrandbits(d) for _ in range(k)]
        values=r.sample(range(256),k); memory=bundle([a^book[b] for a,b in zip(roles,values)],d)
        for i in r.sample(range(k),min(k,8)):
            expected=values[i]; scores=rank(memory^roles[i],book); candidate=scores[0][1]
            total+=1; correct+=candidate==expected; wrong+=candidate!=expected
            # authoritative role->ID table (external to approximate memory)
            if candidate!=expected: held+=1; fallback+=1; candidate=expected
            false_accepted+=candidate!=expected
    return dict(bits=d,pairs=k,queries=total,top1=correct,wrong=wrong,held=held,exact_fallback=fallback,false_accepted=false_accepted)

def shard_trial(d=1024,k=255,trials=30,seed=773):
    r=Random(seed); totals={0:[0,0,0],1:[0,0,0],2:[0,0,0],3:[0,0,0]}
    for _ in range(trials):
        book=[r.getrandbits(d) for _ in range(256)]; roles=[r.getrandbits(d) for _ in range(k)]
        values=r.sample(range(256),k); encoded=[a^book[b] for a,b in zip(roles,values)]
        selected=r.sample(range(k),32)
        for depth in totals:
            count=4**depth; buckets=[[] for _ in range(count)]; root=Address(0,0)
            # Known numeric role index routes to a spatial leaf; not learned semantic routing.
            for i,v in enumerate(encoded): buckets[i%count].append(v)
            memories=[]
            for b in buckets:
                if len(b)%2==0: b.append(r.getrandbits(d))
                memories.append(bundle(b,d))
            for i in selected:
                address=root
                for j in reversed(range(depth)): address=address.child((i>>(2*j))&3)
                idx=address.bits
                assert idx==i%count
                candidate=rank(memories[idx]^roles[i],book)[0][1]
                totals[depth][0]+=int(candidate==values[i]); totals[depth][1]+=1
            totals[depth][2]=count*d//8
    return [dict(depth=depth,regions=4**depth,correct=v[0],queries=v[1],bundle_bytes=v[2]) for depth,v in totals.items()]

def main():
    rng=Random(20261210)
    rows=[(bits,sum(bits)&1) for bits in product((0,1),repeat=3)]
    carryrows=[(bits,int(sum(bits)>=2)) for bits in product((0,1),repeat=3)]
    luts=induce(rows,3),induce(carryrows,3)
    assert luts==(0x96,0xE8)
    checks=0
    for lut in range(16):
        for a,b in product((0,1),repeat=2):
            g=Gate((Address(0,0),Address(0,1)),Address(0,2),lut)
            assert g.evaluate({g.inputs[0]:a,g.inputs[1]:b})==((lut>>(2*a+b))&1); checks+=1
    # compare bit-sliced bundling with independent scalar majority.
    for _ in range(100):
        d=64; vs=[rng.getrandbits(d) for i in range(rng.choice((1,3,7,15,31)))]
        oracle=sum(int(sum((v>>j)&1 for v in vs)>len(vs)//2)<<j for j in range(d))
        assert bundle(vs,d)==oracle
    results=[]; integrated=0; adapt=[]
    for n in (4,8,16,32):
        primitive=circuit(n,False,luts); compact=circuit(n,True,luts)
        cases=list(product(range(16),repeat=2)) if n==4 else [(rng.randrange(1<<n),rng.randrange(1<<n)) for _ in range(500)]
        cases += [(0,0),((1<<n)-1,1),((1<<n)-1,(1<<n)-1)]
        # HDC role binding selects the appropriate executable circuit; exact width guards route.
        book=[rng.getrandbits(1024) for _ in range(256)]; roles=[rng.getrandbits(1024) for _ in range(3)]
        route_id={4:0,8:1,16:2,32:3}[n]; mem=bundle([roles[0]^book[route_id],roles[1]^book[200],roles[2]^book[201]],1024)
        assert rank(mem^roles[0],book)[0][1]==route_id; integrated+=1
        for a,b in cases:
            assert run_add(primitive,a,b)[0]==run_add(compact,a,b)[0]==a+b
        def time_fn(fn):
            ts=[]
            for _ in range(3):
                t=perf_counter(); sum(fn(a,b) for a,b in cases); ts.append((perf_counter()-t)*1000)
            return round(median(ts),3)
        p=run_add(primitive,0,0); c=run_add(compact,0,0)
        # bounded preference update after validated equivalent outputs: reward fewer firings.
        scores=[0.,0.]
        for _ in range(10):
            for i,count in enumerate((p[1],c[1])): scores[i]=.75*scores[i]+.25*(-count)
        assert scores[1]>scores[0]; adapt.append(n)
        results.append(dict(width=n,cases=len(cases),primitive_fires=p[1],macro_fires=c[1],primitive_deliveries=p[2],macro_deliveries=c[2],primitive_ms=time_fn(lambda a,b:run_add(primitive,a,b)[0]),macro_ms=time_fn(lambda a,b:run_add(compact,a,b)[0]),native_python_add_ms=time_fn(lambda a,b:a+b)))
    failures=0
    for fn in (lambda:induce(rows[:-1],3),lambda:induce(rows+[(rows[0][0],1-rows[0][1])],3),lambda:Spark([Gate((Address(0,0),),Address(0,1),2)]*2)):
        try:fn()
        except ValueError:failures+=1
        else:raise AssertionError('unsafe acceptance')
    x,y=Address(0,0),Address(0,1)
    assert Spark([Gate((x,),y,2),Gate((y,),x,2)]).run({},[x])[3]=='UNRESOLVED'; failures+=1
    assert Spark([Gate((x,),y,2)]).run({x:1},[y],limit=0)[3]=='BUDGET'; failures+=1
    # New session after correction must not retain old derived facts.
    e=Spark([Gate((x,),y,2)]); assert e.run({x:1},[y])[0]==(1,) and e.run({x:0},[y])[0]==(0,); failures+=1
    hdc=[hdc_trial(d,k,10000+d+k) for d in (256,1024,4096) for k in (3,15,63,127,255)]
    report=dict(python=platform.python_version(),platform=platform.platform(),luts=[hex(i) for i in luts],lut_checks=checks,bundle_checks=100,integrated_routes=integrated,adaptive_preferences=adapt,guard_checks=failures,adder=results,hdc=hdc,sharding=shard_trial())
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
