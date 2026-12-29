"""G14.1 isolated counter reconciliation; original cold gate and all other gates retained.
No product/optimizer integration, cache-on dispatch, or fake zero sample.
"""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import sys
import threading
import time
import atlas_real_probe as pre
import atlas_detached_launcher as launch
import atlas_job_membership as membership
from atlas_adapter import Atlas
from prefix_kv_probe import RequestWitness, project, P, CAP, need

NAMES=('llamacpp:prompt_tokens_total','llamacpp:tokens_predicted_total')
ALIASES=('llamacpp:prompt_tokens','llamacpp:tokens_predicted')
IDLE=('llamacpp:requests_processing','llamacpp:requests_deferred')
MAX_TURNS=3
LIMIT=1024


def integer_value(raw):
    need(len(raw)<=32 and re.fullmatch(r'[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,2})?',raw) is not None,'HOLD_COUNTER_NUMBER')
    value=Decimal(raw)
    need(0<=value<=LIMIT and value==value.to_integral_value(),'HOLD_COUNTER_INTEGER_OR_BOUND')
    return int(value)


def metric_lines(data):
    need(type(data) is bytes and 0<len(data)<=65536,'HOLD_COUNTER_REPLY_SIZE')
    lines=data.decode('utf-8',errors='strict').splitlines()
    need(len(lines)<=1024,'HOLD_COUNTER_LINES')
    return lines


def evidence(status,data):
    lines=metric_lines(data)
    relevant=[line for line in lines if any(name in line for name in NAMES+ALIASES+IDLE) or line.startswith('# TYPE ')]
    need(len(relevant)<=128 and all(len(line)<=512 for line in relevant),'HOLD_COUNTER_EVIDENCE_BOUND')
    return dict(http=status,sha256=hashlib.sha256(data).hexdigest(),native_lines=relevant)


def snapshot(status,data):
    need(status==200,'HOLD_COUNTER_HTTP')
    lines=metric_lines(data);values={};types={};idle={}
    for line in lines:
        m=re.fullmatch(r'# TYPE (\S+) (\S+)',line)
        if m and m[1] in NAMES+ALIASES+IDLE:
            need(m[1] not in types,'HOLD_DUPLICATE_COUNTER_TYPE');types[m[1]]=m[2]
        if line.startswith('#') or not line.strip():continue
        name=re.split(r'[\s{]',line,1)[0]
        if name in ALIASES:raise ValueError('HOLD_UNPROJECTED_LEGACY_COUNTER')
        if name not in NAMES+IDLE:continue
        m=re.fullmatch(r'(\S+)\s+(\S+)',line)
        need(m is not None and m[1]==name,'HOLD_COUNTER_LABEL_OR_SHAPE')
        target=values if name in NAMES else idle
        need(name not in target,'HOLD_DUPLICATE_COUNTER');target[name]=integer_value(m[2])
    need(set(values)==set(NAMES) and all(types.get(n)=='counter' for n in NAMES),'HOLD_EXACT_COUNTER_SCHEMA')
    need(all(v==0 and types.get(n)=='gauge' for n,v in idle.items()),'HOLD_BACKEND_NOT_IDLE')
    return tuple(values[n] for n in NAMES)


class Ledger:
    def __init__(self):
        self.total=(0,0);self.turn=0;self.state='READY';self.rows=[]
    def guard(self,observed):
        need(self.state=='READY' and self.turn<MAX_TURNS,'HOLD_REPLAY_OR_TURN_LIMIT')
        need(observed==self.total,'HOLD_UNACCOUNTED_COUNTER_DELTA')
        self.state='GUARDED'
    def before_post(self,observed):
        need(self.state=='GUARDED' and observed==self.total,'HOLD_UNACCOUNTED_PRE_DISPATCH')
        self.state='DISPATCHED'
    def accept(self,observed,row):
        need(self.state=='DISPATCHED','HOLD_UNAUTHORIZED_COMPLETION')
        p,d=row['prompt_n'],row['predicted_n']
        need(row['cache_prompt'] is False and row['cache_n']==0 and type(p) is int and 0<p<=236
             and type(d) is int and 0<d<=4 and len(row['prompt_tokens'])==p and len(row['generated_tokens'])==d,
             'HOLD_NONEXACT_COMPLETION_DELTA')
        expected=(self.total[0]+p,self.total[1]+d)
        need(observed==expected,'HOLD_POST_COUNTER_DELTA')
        self.rows.append(dict(turn=self.turn+1,before=list(self.total),delta=[p,d],after=list(observed)))
        self.total=observed;self.turn+=1;self.state='READY'


class SessionWitness:
    """One exclusive diagnostic thread; exact actual response only, no synthetic metrics."""
    def __init__(self,pilot):
        self.pilot=pilot;self.original_get=pilot.real.get;self.original_counters=pilot.real.counters
        self.request=RequestWitness(pilot);self.ledger=Ledger();self.samples=[];self.endpoint=None
        self.pending=None;self.job=None;self.pid=None;self.identity=None;self.metric_schema=None;self.thread=threading.get_ident();self.original_warm=[]
        self.reader=membership.MemberReader(pilot.real)
        self.attempted_posts=0;self.guard_calls=0
    def owner(self):
        need(threading.get_ident()==self.thread,'HOLD_PROBE_THREAD')
        if self.job is not None:
            row=self.reader.snapshot(self.job)
            need(launch.single_live_row(row) and row['owned_pid']==self.pid and self.pilot.listener_is_owned(self.endpoint[0],self.pid),'HOLD_PROBE_OWNER')
            member=row['members'][0]
            need((member['creation_filetime'],member['image_path_sha256'])==self.identity,'HOLD_PROBE_PROCESS_IDENTITY')
    def record(self,label,status,data):
        need(len(self.samples)<18,'HOLD_METRICS_SAMPLE_LIMIT')
        item=evidence(status,data);item['stage']=label;self.samples.append(item)
        value=snapshot(status,data)
        schema=tuple(sorted(line for line in item['native_lines'] if line.startswith('# TYPE ') and any(n in line.split() for n in NAMES+ALIASES+IDLE)))
        if self.metric_schema is None:self.metric_schema=schema
        need(schema==self.metric_schema,'HOLD_COUNTER_SCHEMA_CHANGED')
        return value
    def get(self,port,key,path):
        if path!='/metrics':return self.original_get(port,key,path)
        self.owner();need(self.pending is None and self.ledger.state=='READY','HOLD_METRICS_REPLAY')
        endpoint=(port,key)
        if self.endpoint is None:self.endpoint=endpoint
        need(self.endpoint==endpoint,'HOLD_SESSION_ENDPOINT')
        pair=self.original_get(port,key,path);self.owner();self.pending=pair
        return pair
    def counters(self,status,data):
        need(self.pending is not None and self.pending==(status,data),'HOLD_METRICS_NOT_NATIVE')
        self.pending=None;self.guard_calls+=1
        # Observe original cold and warm outcomes on unmodified response. No bypass for a failed cold gate.
        original_error=None
        try:original=self.original_counters(status,data)
        except ValueError as exc:
            original_error=str(exc)
            if self.ledger.turn==0 or original_error!='HOLD_NONZERO_TOKEN_COUNTER':raise
        observed=self.record('ORIGINAL_GATE_'+str(self.ledger.turn+1),status,data)
        if self.ledger.turn==0:
            need(original.get('status')=='OBSERVED_ZERO' and observed==(0,0),'HOLD_COLD_ZERO')
        else:
            need(original_error=='HOLD_NONZERO_TOKEN_COUNTER','HOLD_ORIGINAL_WARM_PREDICATE_CHANGED')
            self.original_warm.append(dict(turn=self.ledger.turn+1,reason=original_error,observed=list(observed)))
        self.ledger.guard(observed)
        # Only the experimental, explicitly reconciled warm admission uses this status.
        return original if self.ledger.turn==0 else dict(status='EXACT_WARM_RECONCILED',counters=dict(zip(NAMES,observed)))
    def read(self,label):
        self.owner();need(self.endpoint is not None and self.job is not None,'HOLD_NO_OWNED_ENDPOINT')
        pair=self.original_get(*self.endpoint,'/metrics');self.owner()
        return self.record(label,*pair)
    def post(self,port,key,path,body,cancel,job,**kw):
        need((port,key)==self.endpoint and self.ledger.state=='GUARDED','HOLD_UNAUTHORIZED_POST')
        if self.job is None:
            need(path=='/tokenize','HOLD_MISSING_TOKENIZE')
            self.job=job;row=self.reader.snapshot(job);self.pid=row.get('owned_pid')
            need(launch.single_live_row(row),'HOLD_FIRST_JOB_OWNER')
            member=row['members'][0];self.identity=(member['creation_filetime'],member['image_path_sha256'])
        need(job is self.job,'HOLD_JOB_CHANGED');self.owner()
        if path=='/tokenize':need(self.request.tokens is None,'HOLD_TOKENIZE_REPLAY')
        if path=='/completion':
            need(self.request.tokens is not None and self.request.started is None,'HOLD_COMPLETION_REPLAY')
            self.ledger.before_post(self.read('PRE_POST_'+str(self.ledger.turn+1)))
            self.attempted_posts+=1
        return self.request.post(port,key,path,body,cancel,job,**kw)
    def prepare(self):
        need(self.ledger.state=='READY' and self.pending is None,'HOLD_UNSETTLED_TURN')
        self.request.prepare(P,False)


def run(stage):
    pre.verify_source()
    import alpha_pilot as pilot
    need(Path(pilot.__file__).resolve()==pre.ANN/'alpha_pilot.py','HOLD_SOURCE_PATH')
    info=json.loads((stage/'preflight.json').read_text(encoding='utf-8'))
    need(info.get('status')=='RUNTIME_HOST_PREFLIGHT_PASS','HOLD_PREFLIGHT')
    model=stage/pre.MODEL;archive=stage/pre.ARCHIVE
    need(model.stat().st_size==pre.MODEL_BYTES and pre.sha(model)==pre.MODEL_SHA and pre.sha(archive)==pre.D.ARCHIVE,'HOLD_INPUT_CUSTODY')
    base=pilot.SuspendedProcess;corrected=launch.detached_class(base);w=SessionWitness(pilot)
    engine=None;resident=False;release=None;reason=None;rows=[];receipts=[];unknown=False
    pilot.SuspendedProcess=corrected;pilot.real.get=w.get;pilot.real.counters=w.counters
    pilot.cancellable_post=w.post;pilot.chat.stream_completion=w.request.stream
    try:
        with Atlas(model,pre.MODEL_SHA,pre.MAP_SHA,project_declared_model=True) as atlas:
            for i in range(MAX_TURNS):
                w.prepare();atlas.verify_current();resident=False
                req=pilot.CompletionRequest(P,role='Rapid',output_tokens=4,stream=True,context_tokens=256,threads=2,gpu=False)
                try:
                    if engine is None:
                        engine=pilot._engine(archive,model,stage,persistent=True,authorize=True,cap_mib=CAP,expected_model=pre.MODEL_SHA,request=req,emit=lambda _:None)
                        r=next(engine)
                    else:r=engine.send((req,None,lambda _:None,None,None))
                    resident=True
                except StopIteration as exc:
                    r=exc.value or {};release=r.get('release');unknown=r.get('real_dispatches') is None
                    raise ValueError(r.get('reason') or 'HOLD_ENGINE_EXIT')
                need(r.get('status')=='SESSION_COMPLETION_RESIDENT' and r.get('real_dispatches')==1 and r.get('turn')==i+1
                     and r.get('model_sha256')==pre.MODEL_SHA and r.get('map_sha256')==pre.MAP_SHA and r.get('runtime_sha256')==pre.D.SERVER
                     and r.get('hardware_sha256')==info['binding']['hardware_sha256'] and r.get('volume_sha256')==info['binding']['volume_sha256']
                     and r.get('role')=='Rapid' and r.get('process_witness')=='PROCESS_IMAGE_FILE_MATCH','HOLD_RECEIPT_IDENTITY')
                receipts.append(dict(turn=i+1,real_dispatches=1,load_kind=r.get('load_kind'),memory=r.get('memory'),wall_us=r.get('wall_us')))
                atlas.verify_current();t=w.request.tap
                row=project(t.events if t else [],w.request.started,w.request.tokens,False,None,r,invalid=t is None or t.invalid or t.pending is not None)
                if rows:
                    need(all(row[k]==rows[0][k] for k in ('prompt_tokens','generated_tokens','output_sha256','finish_reason')),'HOLD_CACHE_OFF_PARITY')
                w.ledger.accept(w.read('POST_COMPLETION_'+str(i+1)),row);rows.append(row)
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
    passed=reason is None and release=='OWNED_JOB_EXIT' and len(rows)==MAX_TURNS and w.attempted_posts==MAX_TURNS and w.guard_calls==MAX_TURNS
    return dict(schema='BCE-GENESIS-G14.1-1',status='PASS_SCOPED' if passed else 'HOLD',reason=reason if reason else None if passed else 'HOLD_INCOMPLETE_OR_RELEASE',
                scope='ISOLATED_CACHE_OFF_CUMULATIVE_COUNTERS_ONLY',samples=w.samples,ledger=w.ledger.rows,original_warm=w.original_warm,
                original_guard_calls=w.guard_calls,observed_native_receipts=receipts,verified_turns=len(rows),rows=rows,attempted_posts=w.attempted_posts,
                unknown_dispatch_effect=unknown or w.attempted_posts>len(receipts),release=release,cache_on_dispatches=0,product_decision='NO_CHANGE',physical_qualification='NOT_RUN')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--stage',type=Path,required=True);args=parser.parse_args()
    sys.path.insert(0,str(pre.ANN))
    try:result=run(args.stage)
    except Exception as exc:result=dict(status='HOLD',reason=str(exc) if str(exc).startswith('HOLD_') else type(exc).__name__,product_decision='NO_CHANGE')
    print('G141_RESULT '+json.dumps(result,sort_keys=True),flush=True)
    raise SystemExit(0 if result['status']=='PASS_SCOPED' else 2)
