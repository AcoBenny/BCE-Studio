"""BCE-009: conservative dispatch + finer fact invalidation on the existing store.
Only trusted, single-writer rules. No inference from associative similarity.
"""
from collections import deque
import json
from copy import deepcopy
from adaptive import AdaptiveCore
from core import Hold, var, opposite, canon

class Runtime(AdaptiveCore):
    def __init__(self,*args,specialize=True,granular=True,materialize_subsumed=False,**kw):
        self.specialize=specialize;self.granular=granular;self.materialize_subsumed=materialize_subsumed;self._fact_change=None
        super().__init__(*args,**kw)
    def add(self,b,internal=False):
        previous=self._fact_change
        self._fact_change=b.get('atom') if isinstance(b,dict) and b.get('kind')=='fact' else None
        try:return super().add(b,internal)
        finally:self._fact_change=previous
    def revoke(self,rid):
        previous=self._fact_change;cell=self.idx.cells.get(rid)
        self._fact_change=cell[2]['atom'] if cell and cell[2]['kind']=='fact' else None
        try:return super().revoke(rid)
        finally:self._fact_change=previous
    def _invalidate(self,ps):
        a=self._fact_change
        # New or removed negative producers can change the broad-conflict policy.
        # Rules, multiple predicate changes and unsliced goals keep the old behavior.
        if not self.granular or not a or a[0].startswith('!') or ps!={a[0]}:
            return super()._invalidate(ps)
        p=a[0];keys=list(self.watch.get(p,()))
        for k in keys:
            # Positive fact changes cannot alter the rule demand graph or activate negative fallback.
            demand=self.demand_plan(json.loads(k),lambda:None)
            if p in demand and a[1]!=demand[p]:
                self.metrics['granular_retained']+=1
            else:
                self._drop(k);self.metrics['invalidated']+=1
    def query(self,goal,budget=100000,learn=False,route='auto',trace=True):
        # A completed bound-source wildcard table can answer a narrower ground query.
        # Explicit opposition cannot be inferred from absence in a positive wildcard table.
        if self.specialize and not learn and route in ('auto','inverted') and type(budget)==int and 1<=budget<=1000000 and isinstance(goal,list) and len(goal)==3 and all(isinstance(x,str) for x in goal) and self.schema.get(goal[0])==['obj','obj'] and not any(map(var,goal[1:])) and canon(goal) not in self.cache:
            try:
                self.fresh();self.atom(goal,{})
                if len(goal)==3 and self.schema.get(goal[0])==['obj','obj'] and not any(map(var,goal[1:])) and canon(goal) not in self.cache:
                    for key,(entry,ps,size) in reversed(self.cache.items()):
                        g=entry['goal']
                        if len(g)!=3 or g[:2]!=goal[:2] or not var(g[2]) or entry['status'] not in ('OK','UNKNOWN'):continue
                        work=1+len(self.cache)+len(ps)+len(entry['matches'])+2*len(entry['proof'])
                        if work>budget:break
                        if any(p.startswith('!') and self.idx.head.get(p) for p in ps):continue
                        goal_tuple=tuple(goal);present=any(tuple(a)==goal_tuple for a in entry['matches']);used=[]
                        if present:
                            rows={tuple(x['atom']):x for x in entry['proof']};todo=[goal_tuple];seen=set()
                            while todo:
                                a=todo.pop()
                                if a in seen:continue
                                seen.add(a);row=rows[a];used.append(row);todo.extend(reversed([tuple(x) for x in row['parents']]))
                        self.fresh();self.cache.move_to_end(key);self.metrics['queries']+=1;self.metrics['hits']+=1;self.metrics['subsumed_hits']+=1
                        result={'status':'OK' if present else 'UNKNOWN','reason':'','goal':deepcopy(goal),'work':work,'events':[{'event':'subsumed_proof_hit','source_goal':deepcopy(g),'proof_cells':[p['cell'] for p in used]}] if trace else [],'proof':deepcopy(used),'matches':[goal_tuple] if present else [],'learned':None,'cache_hit':True,'route':'cache','solver':'table_subsumption'}
                        if self.materialize_subsumed:self.store_result(canon(goal),result,ps)
                        return result
            except Hold:pass # The inherited path returns HOLD with the original validation.
        return super().query(goal,budget,learn,route,trace)
    def _graph_contract(self,goal):
        """Recognize exactly R(x,y):-E(x,y); R(x,z):-R(x,y),E(y,z).
        No other relevant producer, signed fact, guard, macro, or quantity semantics.
        Strict alpha-equivalence; no pattern matching on natural-language labels.
        """
        p=goal[0]
        if p.startswith('!') or self.schema.get(p)!=['obj','obj'] or var(goal[1]):return None
        rs=self.producers.get(p,{})
        if len(rs)!=2 or len(self.idx.head.get(p,()))!=2 or self.idx.head.get(opposite(p)):return None
        simple=next(((r,b) for r,b in rs.items() if b['kind']=='rule' and not b['guards'] and len(b['body'])==1),None)
        rec=next(((r,b) for r,b in rs.items() if b['kind']=='rule' and not b['guards'] and len(b['body'])==2),None)
        if not simple or not rec:return None
        d,b=simple;rr,c=rec;x,y=b['head'][1:];e=b['body'][0][0]
        if not var(x) or not var(y) or x==y or b['body']!=[[e,x,y]]:return None
        if e==p or e.startswith('!') or self.schema.get(e)!=['obj','obj'] or self.producers.get(e) or self.idx.head.get(opposite(e)):return None
        u,z=c['head'][1:];first,second=c['body']
        if first[0]!=p or len(first)!=3:return None
        v=first[2]
        if not all(map(var,(u,v,z))) or len({u,v,z})!=3 or first!=[p,u,v] or second!=[e,v,z]:return None
        return e,d,rr
    def evaluate(self,goal,budget,learn,route,trace):
        contract=self._graph_contract(goal) if self.specialize and not learn and route=='inverted' else None
        if contract is None:
            r=super().evaluate(goal,budget,learn,route,trace);r['solver']='horn';return r
        return self._reach(goal,contract,budget,trace)
    def _reach(self,goal,contract,budget,trace):
        p,source,target=goal;e,base,rec=contract;work=0;events=[];proof={};matches=[];used=[]
        def tick():
            nonlocal work
            if work>=budget:raise Hold('budget exhausted')
            work+=1
        def emit(**kw):
            if trace:events.append(kw)
        def put(a,rid,parents):
            if a not in proof:proof[a]=(rid,parents);emit(event='spark',cell=rid,atom=a,parents=parents)
        def result(status,reason=''):
            if status!='HOLD':self.fresh()
            return {'status':status,'reason':reason,'goal':goal,'work':work,'events':events,'proof':used if status=='OK' else [],'matches':matches if status=='OK' else [],'learned':None,'solver':'indexed_bfs'}
        try:
            self.fresh();tick();emit(event='solver_dispatch',solver='indexed_bfs',predicate=p,edge=e,rule_cells=[base,rec]);emit(event='demand_plan',bindings={p:source})
            pending=deque([source]);expanded=set();found=set();wild=var(target)
            while pending:
                tick();x=pending.popleft()
                if x in expanded:continue
                expanded.add(x)
                for rid in sorted(self.first.get((e,x),())):
                    tick();a=tuple(self.idx.cells[rid][2]['atom']);y=a[2]
                    if y in found:continue
                    found.add(y);put(a,rid,[]);r=(p,source,y)
                    if x==source:put(r,base,[a])
                    else:put(r,rec,[(p,source,x),a])
                    if y not in expanded:pending.append(y)
                if not wild and target in found:break
            matches.extend((p,source,y) for y in sorted(found) if wild or y==target)
            if not matches:return result('UNKNOWN')
            stack=list(reversed(matches));seen=set()
            while stack:
                a=stack.pop()
                if a in seen:continue
                tick();seen.add(a);rid,ps=proof[a];used.append({'atom':a,'cell':rid,'parents':ps});stack.extend(reversed(ps))
            return result('OK')
        except Hold as ex:return result('HOLD',str(ex))
