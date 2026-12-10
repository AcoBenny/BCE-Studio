"""RSM pilot: exact monotone Boolean rule propagation; not an AI model."""
from collections import defaultdict, deque
from statistics import median
from time import perf_counter
from random import Random
from dataclasses import dataclass

@dataclass(frozen=True)
class Address:
    depth: int
    bits: int
    def __post_init__(self):
        if not (0 <= self.depth <= 29 and 0 <= self.bits < 1 << (6+2*self.depth)):
            raise ValueError('invalid address')
    def child(self, quadrant):
        if not 0 <= quadrant < 4: raise ValueError('invalid quadrant')
        return Address(self.depth+1, (self.bits << 2) | quadrant)
    def parent(self):
        if not self.depth: raise ValueError('base cell')
        return Address(self.depth-1, self.bits >> 2)

def scan(rules, seeds):
    facts=set(seeds); checks=0
    while True:
        changed=False
        for inputs, output in rules:
            checks+=1
            if output not in facts and inputs <= facts:
                facts.add(output); changed=True
        if not changed: return facts, checks

class Spark:
    def __init__(self, rules):
        self.rules=tuple((frozenset(ins),out) for ins,out in rules)
        self.index=defaultdict(list)
        for i,(ins,out) in enumerate(self.rules):
            if not ins: raise ValueError('empty rule unsupported')
            for x in ins: self.index[x].append(i)
    def run(self,seeds):
        facts=set(seeds); q=deque(facts); hits={}; deliveries=0
        while q:
            x=q.popleft()
            for i in self.index.get(x,()):
                deliveries+=1
                hits[i]=hits.get(i,0)+1
                ins,out=self.rules[i]
                if hits[i]==len(ins) and out not in facts:
                    facts.add(out); q.append(out)
        return facts,deliveries

def main():
    rng=Random(42)
    for _ in range(1000):
        root=Address(0,rng.randrange(64)); a=root; path=[]
        for _ in range(rng.randrange(30)):
            q=rng.randrange(4); path.append(q); a=a.child(q)
        for q in reversed(path):
            assert a.bits & 3 == q; a=a.parent()
        assert a==root
    # 64 top-level regions, each with a 64-cell chain at depth 3.
    a=lambda m,n: Address(3,(m<<6)|n)
    rules=[(frozenset([a(m,n)]),a(m,n+1)) for m in range(64) for n in range(63)]
    rng.shuffle(rules)
    t=perf_counter(); engine=Spark(rules); init=(perf_counter()-t)*1000
    for label,seed in [('sparse',{a(0,0)}),('dense',{a(m,0) for m in range(64)})]:
        s,checks=scan(rules,seed); e,deliveries=engine.run(seed)
        assert s==e
        times=[[],[]]
        for _ in range(7):
            for j,fn in enumerate((lambda:scan(rules,seed),lambda:engine.run(seed))):
                t=perf_counter(); fn(); times[j].append((perf_counter()-t)*1000)
        print(label,'facts',len(s),'rules',len(rules),'scan_checks',checks,'event_deliveries',deliveries,'scan_ms',round(median(times[0]),3),'event_ms',round(median(times[1]),3))
    print('index_build_ms',round(init,3))
    for _ in range(500):
        nodes=[Address(2,i) for i in range(128)]
        rs=[(frozenset(rng.sample(nodes,rng.randint(1,3))),rng.choice(nodes)) for _ in range(250)]
        seeds=rng.sample(nodes,rng.randint(0,20))
        net=Spark(rs); assert net.run(seeds)[0]==scan(rs,seeds)[0]
    # AND, duplicate inputs, cycle, cross-region links, independent sessions.
    p,q,r,s=Address(0,0),Address(1,7),Address(3,4095),Address(0,63)
    net=Spark([({p,q},r),({r},s),({s},p)])
    assert net.run([p,p])[0]=={p}
    assert net.run([p,q,p])[0]=={p,q,r,s}
    assert net.run([q])[0]=={q}
    print('PASS 1000 address round trips; 500 random rule networks; 3 explicit cases')
if __name__=='__main__': main()
