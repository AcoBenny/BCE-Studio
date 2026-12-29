"""G14.2: bounded isolated native Prefix/KV witness, no production changes.
Keep G14.1 exact owner/endpoint/transport gates and the original cold-zero gate.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import time
import atlas_real_probe as pre
import atlas_detached_launcher as launch
from atlas_adapter import Atlas
import prefix_kv_probe as prefix
import warm_counter_probe as warm

# One unscored cold baseline, then the original eight-turn plan entirely warm.
PLAN=(("P",prefix.P,False),)+prefix.PLAN
MAX_TURNS=len(PLAN)
CACHED='llamacpp:prompt_tokens_cached_total'
NAMES=(warm.NAMES[0],CACHED,warm.NAMES[1])
HELP={NAMES[0]:'Number of prompt tokens processed, excluding cached tokens',
      CACHED:'Number of prompt tokens reused from the cache',
      NAMES[2]:'Number of generation tokens processed'}
need=prefix.need


def snapshot3(status,data):
    p,d=warm.snapshot(status,data)
    lines=warm.metric_lines(data);cached=[];idle={}
    for name in NAMES:
        need(lines.count('# HELP '+name+' '+HELP[name])==1,'HOLD_COUNTER_SEMANTICS')
    need(lines.count('# TYPE '+CACHED+' counter')==1 and sum(line.startswith('# TYPE '+CACHED+' ') for line in lines)==1,'HOLD_CACHE_COUNTER_TYPE')
    for line in lines:
        if line.startswith('#') or not line.strip():continue
        name=re.split(r'[\s{]',line,1)[0]
        if name not in (CACHED,)+warm.IDLE:continue
        m=re.fullmatch(r'(\S+)\s+(\S+)',line)
        need(m is not None and m[1]==name,'HOLD_CACHE_OR_IDLE_COUNTER_SHAPE')
        value=warm.integer_value(m[2])
        if name==CACHED:cached.append(value)
        else:
            need(name not in idle,'HOLD_DUPLICATE_IDLE');idle[name]=value
    need(len(cached)==1,'HOLD_CACHE_COUNTER_MISSING_OR_DUPLICATE')
    need(set(idle)==set(warm.IDLE) and all(v==0 for v in idle.values()),'HOLD_EXACT_IDLE_GAUGES')
    return (p,cached[0],d)


class Ledger3(warm.Ledger):
    def __init__(self):
        super().__init__();self.total=(0,0,0);self.prior=None
    def guard(self,observed):
        need(self.state=='READY' and self.turn<MAX_TURNS,'HOLD_REPLAY_OR_TURN_LIMIT')
        need(observed==self.total,'HOLD_UNACCOUNTED_COUNTER_DELTA')
        self.state='GUARDED'
    def accept(self,observed,row):
        need(self.state=='DISPATCHED' and self.turn<MAX_TURNS,'HOLD_UNAUTHORIZED_COMPLETION')
        p,c,d=(row[k] for k in ('prompt_n','cache_n','predicted_n'))
        prompt,generated=row['prompt_tokens'],row['generated_tokens']
        bound=prefix.lcp(self.prior,prompt) if self.prior is not None else 0
        label,_,cache=PLAN[self.turn]
        need(row['turn']==self.turn+1 and row['label']==label and row['cache_prompt'] is cache
             and type(row['slot']) is int and row['slot']==0 and row['common_prefix_bound']==bound
             and all(type(v) is int and v>=0 for v in (p,c,d)) and 0<p+c<=236 and 0<d<=4
             and prefix.token_ids(prompt) and prefix.token_ids(generated)
             and len(prompt)==p+c and len(generated)==d and c<=bound and (cache or c==0),
             'HOLD_NONEXACT_THREE_AXIS_DELTA')
        expected=tuple(v+n for v,n in zip(self.total,(p,c,d)))
        need(all(v<=warm.LIMIT for v in expected) and observed==expected,'HOLD_POST_COUNTER_DELTA')
        self.rows.append(dict(turn=self.turn+1,before=list(self.total),delta=[p,c,d],after=list(observed)))
        self.total=observed;self.turn+=1;self.prior=prompt+generated;self.state='READY'


class NativeWitness(warm.SessionWitness):
    def __init__(self,pilot):
        super().__init__(pilot);self.ledger=Ledger3()
    def record(self,label,status,data):
        need(len(self.samples)<3*MAX_TURNS,'HOLD_METRICS_SAMPLE_LIMIT')
        item=warm.evidence(status,data);item['stage']=label;self.samples.append(item)
        value=snapshot3(status,data)
        schema=tuple(sorted(line for line in item['native_lines'] if line.startswith('# TYPE ') and any(n in line.split() for n in NAMES+warm.ALIASES+warm.IDLE)))
        if self.metric_schema is None:self.metric_schema=schema
        need(schema==self.metric_schema,'HOLD_COUNTER_SCHEMA_CHANGED')
        return value
    def counters(self,status,data):
        need(self.pending is not None and self.pending==(status,data),'HOLD_METRICS_NOT_NATIVE')
        self.pending=None;self.guard_calls+=1
        original_error=None
        # Original cold validator sees exact original bytes; never inject zeros.
        try:original=self.original_counters(status,data)
        except ValueError as exc:
            original_error=str(exc)
            if self.ledger.turn==0 or original_error!='HOLD_NONZERO_TOKEN_COUNTER':raise
        observed=self.record('ORIGINAL_GATE_'+str(self.ledger.turn+1),status,data)
        if self.ledger.turn==0:
            need(original.get('status')=='OBSERVED_ZERO' and observed==(0,0,0),'HOLD_COLD_ZERO')
        else:
            need(original_error=='HOLD_NONZERO_TOKEN_COUNTER','HOLD_ORIGINAL_WARM_PREDICATE_CHANGED')
            self.original_warm.append(dict(turn=self.ledger.turn+1,reason=original_error,observed=list(observed)))
        self.ledger.guard(observed)
        return original if self.ledger.turn==0 else dict(status='EXACT_WARM_RECONCILED',counters=dict(zip(NAMES,observed)))
    def prepare(self):
        need(self.ledger.state=='READY' and self.pending is None and self.ledger.turn<MAX_TURNS,'HOLD_UNSETTLED_TURN')
        _,prompt,cache=PLAN[self.ledger.turn];self.request.prepare(prompt,cache)


def parity(a,b):
    return all(a[k]==b[k] for k in ('prompt_tokens','generated_tokens','output_sha256','finish_reason'))


def evaluate(rows):
    need(len(rows)==MAX_TURNS and parity(rows[0],rows[1]) and rows[0]['cache_n']==0,'HOLD_COLD_WARM_PARITY')
    # Existing frozen G14 comparison gates, but its entire measured plan is warm.
    comparison=prefix.evaluate(rows[1:]);pairs=comparison['pairs']
    for pair in pairs:
        pair['baseline']+=1;pair['hit']+=1
    # Private commit sampled at each verified completion, not allocator or per-arm peak.
    # Require no more than 5% additional private bytes in any paired cache-on sample.
    comparison['private_memory_gate']=all(100*b<=105*a for a,b in (pair['private_bytes'] for pair in pairs))
    comparison['benefit_demonstrated']=all(comparison[k] for k in ('ttft_gate','e2e_gate','private_memory_gate'))
    comparison['economics_decision']='SCOPED_WIN' if comparison['benefit_demonstrated'] else 'NO_CHANGE'
    comparison['cold_warm_cache_off_parity']=True
    comparison['paired_turns_are_warm']=True
    return comparison


def trace_terminal(tap):
    if tap is None:return None
    terminal=next((x for _,x in reversed(tap.events) if type(x) is dict and x.get('stop') is True),None)
    if terminal is None:return None
    return {k:terminal.get(k) for k in ('id_slot','truncated','tokens_evaluated','tokens_predicted','timings','stop_type')}


def run(stage):
    pre.verify_source()
    import alpha_pilot as pilot
    need(Path(pilot.__file__).resolve()==pre.ANN/'alpha_pilot.py','HOLD_SOURCE_PATH')
    info=json.loads((stage/'preflight.json').read_text(encoding='utf-8'))
    need(info.get('status')=='RUNTIME_HOST_PREFLIGHT_PASS','HOLD_PREFLIGHT')
    model=stage/pre.MODEL;archive=stage/pre.ARCHIVE
    need(model.stat().st_size==pre.MODEL_BYTES and pre.sha(model)==pre.MODEL_SHA and pre.sha(archive)==pre.D.ARCHIVE,'HOLD_INPUT_CUSTODY')
    base=pilot.SuspendedProcess;corrected=launch.detached_class(base);w=NativeWitness(pilot)
    engine=None;resident=False;release=None;reason=None;rows=[];receipts=[];unknown=False;comparison=None;prior=None
    pilot.SuspendedProcess=corrected;pilot.real.get=w.get;pilot.real.counters=w.counters
    pilot.cancellable_post=w.post;pilot.chat.stream_completion=w.request.stream
    try:
        with Atlas(model,pre.MODEL_SHA,pre.MAP_SHA,project_declared_model=True) as atlas:
            for i,(label,prompt,cache) in enumerate(PLAN):
                started=time.perf_counter_ns();w.prepare();atlas.verify_current();resident=False
                req=pilot.CompletionRequest(prompt,role='Rapid',output_tokens=4,stream=True,context_tokens=256,threads=2,gpu=False)
                try:
                    if engine is None:
                        engine=pilot._engine(archive,model,stage,persistent=True,authorize=True,cap_mib=prefix.CAP,expected_model=pre.MODEL_SHA,request=req,emit=lambda _:None)
                        r=next(engine)
                    else:r=engine.send((req,None,lambda _:None,None,None))
                    resident=True
                except StopIteration as exc:
                    r=exc.value or {};release=r.get('release');unknown=r.get('real_dispatches') is None
                    raise ValueError(r.get('reason') or 'HOLD_ENGINE_EXIT')
                need(r.get('status')=='SESSION_COMPLETION_RESIDENT' and r.get('real_dispatches')==1 and r.get('turn')==i+1
                     and r.get('model_sha256')==pre.MODEL_SHA and r.get('map_sha256')==pre.MAP_SHA and r.get('runtime_sha256')==pre.D.SERVER
                     and r.get('hardware_sha256')==info['binding']['hardware_sha256'] and r.get('volume_sha256')==info['binding']['volume_sha256']
                     and r.get('role')=='Rapid' and r.get('process_witness')=='PROCESS_IMAGE_FILE_MATCH'
                     and r.get('load_kind')==('COLD' if i==0 else 'WARM'),'HOLD_RECEIPT_IDENTITY')
                t=w.request.tap
                receipts.append(dict(turn=i+1,label=label,cache_prompt=cache,real_dispatches=1,load_kind=r.get('load_kind'),memory=r.get('memory'),
                    wall_us=r.get('wall_us'),tokens_evaluated=r['completion'].get('tokens_evaluated'),tokens_predicted=r['completion'].get('tokens_predicted'),terminal=trace_terminal(t)))
                atlas.verify_current();observed=w.read('POST_COMPLETION_'+str(i+1))
                row=prefix.project(t.events if t else [],w.request.started,w.request.tokens,cache,prior,r,
                                   invalid=t is None or t.invalid or t.pending is not None)
                row.update(label=label,turn=i+1,turn_end_to_end_ns=time.perf_counter_ns()-started)
                w.ledger.accept(observed,row);rows.append(row);prior=row['prompt_tokens']+row['generated_tokens']
    except Exception as exc:
        reason=str(exc) if str(exc).startswith('HOLD_') else type(exc).__name__
    finally:
        try:
            if resident and engine is not None:
                try:engine.send(None)
                except StopIteration as exc:release=(exc.value or {}).get('release')
            if engine is not None:engine.close()
        finally:
            pilot.SuspendedProcess=base;pilot.real.get=w.original_get;pilot.real.counters=w.original_counters
            pilot.cancellable_post=w.request.original_post;pilot.chat.stream_completion=w.request.original_stream
    complete=reason is None and release=='OWNED_JOB_EXIT' and len(rows)==MAX_TURNS and w.attempted_posts==MAX_TURNS and w.guard_calls==MAX_TURNS
    if complete:
        try:comparison=evaluate(rows)
        except ValueError as exc:reason=str(exc)
    status='PASS_SCOPED' if complete and comparison is not None and comparison['benefit_demonstrated'] else 'HOLD' if not complete or comparison is None else 'NO_CHANGE'
    return dict(schema='BCE-GENESIS-G14.2-1',status=status,reason=reason if reason else None if complete else 'HOLD_INCOMPLETE_OR_RELEASE',
                scope='ISOLATED_NATIVE_SINGLE_SLOT_PREFIX_PROBE',samples=w.samples,ledger=w.ledger.rows,original_warm=w.original_warm,
                original_guard_calls=w.guard_calls,observed_native_receipts=receipts,verified_turns=len(rows),rows=rows,attempted_posts=w.attempted_posts,
                unknown_dispatch_effect=unknown or w.attempted_posts>len(receipts),release=release,comparison=comparison,
                product_decision='NO_CHANGE',actual_kv_bytes='OPAQUE',full_logits='UNSUPPORTED',physical_qualification='NOT_RUN')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--stage',type=Path,required=True);args=parser.parse_args()
    sys.path.insert(0,str(pre.ANN))
    try:result=run(args.stage)
    except Exception as exc:result=dict(status='HOLD',reason=str(exc) if str(exc).startswith('HOLD_') else type(exc).__name__,product_decision='NO_CHANGE')
    print('G142_RESULT '+json.dumps(result,sort_keys=True),flush=True)
    raise SystemExit(0 if result['status'] in ('PASS_SCOPED','NO_CHANGE') else 2)
