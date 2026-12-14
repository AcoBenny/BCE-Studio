"""Typed goal-directed DAG generation. Exact distinct-node cost and lossless
on-demand observational partitions. No root omission except observed mismatch."""
from collections import defaultdict,Counter
import dag_worker as W

class Goal:
    def __init__(self,types,charge,add_terms,val):
        self.types=tuple(types);self.charge=charge;self.add_terms=add_terms;self.val=val
        self.memo={};self.partitions={};self.events=[];self.skipped_products=0
        self.reachable=[set(types)]
        self.by_dim=defaultdict(list)
        for t,dim in sorted(W.DIM.items()):self.by_dim[dim].append(t)
    def reach(self,n):
        # Conservative reachability for at most n distinct operations. A child
        # can cost <= n-1 even if the two child DAGs share nodes. Never exclude
        # a reachable type based on summed tree cost.
        while len(self.reachable)<=n:
            old=self.reachable[-1];new=set(old)
            for a in sorted(old):
                for b in sorted(old):
                    for op in W.OPS:
                        self.charge('grammar');new.update(W.legal_outputs(a,b,op))
            self.reachable.append(new)
        return self.reachable[n]
    def productions(self,t,n):
        target=W.DIM[t]
        for i in range(n):
            for j in range(n):
                if i+j<n-1:continue # union cannot exceed sum
                left=self.reach(i);right=self.reach(j)
                for a in sorted(left):
                    ad=W.DIM[a]
                    for op in W.OPS:
                        self.charge('production_probe')
                        if op=='add':
                            if ad!=target:continue
                            bd=target
                        elif op=='mul':bd=tuple(x-y for x,y in zip(target,ad))
                        else:bd=tuple(x-y for x,y in zip(ad,target))
                        for b in self.by_dim.get(bd,()):
                            self.charge('production_type')
                            if b in right:yield i,j,a,b,op
    def terms(self,t,n):
        key=(t,n)
        if key in self.memo:self.charge('memo_hit');return self.memo[key]
        if n==0:out=tuple((x,'input',i) for i,x in enumerate(self.types) if x==t)
        else:
            out=self.join(t,n,None,False)
        self.memo[key]=out
        return out
    def partition(self,key,terms,obs):
        # Buckets are immutable; label additions refine only demanded buckets.
        epoch=W.digest(obs);previous=self.partitions.get(key)
        if previous is not None and previous[0]==epoch:
            self.charge('index_hit');return previous[1]
        groups=defaultdict(list)
        for e in terms:
            self.charge('index_member')
            v=tuple(self.val(e,r['x']) for r in obs);groups[v].append(e)
        if sum(map(len,groups.values()))!=len(terms):raise ValueError('lost index member')
        if previous is not None:
            old={e:v for v,es in previous[1].items() for e in es}
            if set(old)!=set(terms):raise ValueError('changed bucket')
            for v,es in groups.items():
                if any(old[e]!=v[:len(old[e])] for e in es):raise ValueError('not refinement')
        self.partitions[key]=(epoch,dict(groups))
        self.events.append({'type':key[0],'cost':key[1],'labels':len(obs),'members':len(terms),'classes':len(groups),'refined':previous is not None})
        return groups
    def join(self,t,n,obs,lazy):
        found=set()
        for i,j,ta,tb,op in self.productions(t,n):
            left=self.terms(ta,i);right=self.terms(tb,j)
            if not left or not right:continue
            if lazy:
                lg=self.partition((ta,i),left,obs);rg=self.partition((tb,j),right,obs)
                pairs=[]
                for va,aa in lg.items():
                    for vb,bb in rg.items():
                        self.charge('index_join')
                        match=True
                        for a,b,r in zip(va,vb,obs):
                            self.charge('index_operation')
                            if W.rendered(W.operate(t,op,a,b))!=r['y']:match=False;break
                        if match:
                            if len(pairs)>=W.CAPS['candidates']:raise OverflowError('compatible index pair cap')
                            pairs.append((aa,bb))
                        else:self.skipped_products+=len(aa)*len(bb)
            else:pairs=[(left,right)]
            for aa,bb in pairs:
                for a in aa:
                    for b in bb:
                        self.charge('pair')
                        if op in ('add','mul') and a>b and ta==tb and i==j:continue
                        if 1+len(W.nodes(a)|W.nodes(b))!=n or 1+W.unfolded(a)+W.unfolded(b)>8:continue
                        self.charge('generation')
                        e=W.node(t,op,a,b)
                        if e in found:continue
                        if len(found)>=W.CAPS['candidates']:raise OverflowError('candidate bucket cap')
                        found.add(e)
        out=tuple(sorted(found));self.add_terms(out);return out
    def root(self,t,n,obs,lazy):
        if not lazy or n==0:return self.terms(t,n)
        # Root-only filtering. Memoized child buckets remain complete, and no
        # observational representative replaces a distinct subexpression.
        return self.join(t,n,obs,True)
    def receipt(self,obs):
        epoch=W.digest(obs);active=[(k,g) for k,(v,g) in self.partitions.items() if v==epoch]
        return {'policy':'lossless-demand-buckets','buckets':len(self.partitions),'current_buckets':len(active),
                'memberships':sum(sum(map(len,g.values())) for k,g in active),
                'classes':sum(len(g) for k,g in active),'events':self.events,
                'skipped_root_products':self.skipped_products,'memo_buckets':len(self.memo),
                'current_partition_sha256':W.digest(sorted((k,sorted(sorted(es) for es in g.values())) for k,g in active)),
                'global_index_complete':False}
