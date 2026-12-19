"""H4 internal operation counters. No performance qualification or auto policy.

Nested phases are exclusive (a child is subtracted from its parent). Whole
process CPU time is not isolated from concurrent work. No prompt, path, key,
output, physical I/O or unsupported memory measurement is recorded here.
"""
import contextlib, contextvars, functools, time
_ACTIVE=contextvars.ContextVar('bce_h4_cost',default=None)

PHASES=('registry_open','registry_transaction','registry_selection','registry_index','journal_append','journal_commit',
        'brain_integrity','brain_preflight','neural_text','finite_program','finite_oracle')

class Ledger:
    def __init__(self,policy,kind,boundary):
        self.policy=policy;self.kind=kind;self.boundary=boundary
        self.start=time.perf_counter_ns();self.cpu=time.process_time_ns()
        self.times={k:0 for k in PHASES};self.stack=[]
        self.counts=dict(registry_opens=0,selection_checks=0,index_lookups=0,index_row_hits=0,index_row_misses=0,exact_misses=0,neural_calls_avoided=0,journal_append_attempts=0,
                         journal_committed_events=0,neural_text_calls=0,
                         finite_program_calls=0,finite_oracle_calls=0)
    @contextlib.contextmanager
    def phase(self,name):
        frame=[time.perf_counter_ns(),0];self.stack.append(frame)
        try:yield
        finally:
            elapsed=time.perf_counter_ns()-frame[0];self.stack.pop()
            self.times[name]+=max(0,elapsed-frame[1])
            if self.stack:self.stack[-1][1]+=elapsed
    def finish(self,result=None):
        total=time.perf_counter_ns()-self.start
        hit=int(isinstance(result,dict) and result.get('route')=='EXACT_NEURAL_REUSE' and self.counts['neural_text_calls']==0)
        self.counts['neural_calls_avoided']*=hit
        return dict(cost_scope='INTERNAL_EXPLORATORY_NOT_23A',route_policy=self.policy,
                    workload_kind=self.kind,cost_boundary=self.boundary,cache_state='UNKNOWN',total_ns=total,process_cpu_ns=time.process_time_ns()-self.cpu,
                    unclassified_ns=max(0,total-sum(self.times.values())),
                    **{k+'_ns':v for k,v in self.times.items()},**self.counts,
                    exact_hits=hit)

def count(name,n=1):
    ledger=_ACTIVE.get()
    if ledger is not None:ledger.counts[name]+=n

@contextlib.contextmanager
def phase(name):
    ledger=_ACTIVE.get()
    if ledger is None:yield
    else:
        with ledger.phase(name):yield

def timed(name,counter=None):
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(*a,**kw):
            if counter:count(counter)
            with phase(name):return fn(*a,**kw)
        return wrapper
    return decorate

def operation(policy,kind,*,boundary='REGISTRY_CALL_ONLY',receipt_update=None):
    """Reuse the service ledger in nested registry calls; no global history."""
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(*a,**kw):
            if _ACTIVE.get() is not None:return fn(*a,**kw)
            ledger=Ledger(policy(*a,**kw) if callable(policy) else policy,kind(*a,**kw) if callable(kind) else kind,boundary)
            token=_ACTIVE.set(ledger)
            try:
                result=fn(*a,**kw)
                values=ledger.finish(result)
                if receipt_update:receipt_update(hybrid_cost=values)
                return dict(result,hybrid_cost=values)
            except Exception:
                if receipt_update:receipt_update(hybrid_cost=ledger.finish())
                raise
            finally:_ACTIVE.reset(token)
        return wrapper
    return decorate
