"""G17: bounded, deterministic CPU envelope expression search; diagnostic only.

No model/host authority, plugin, generated code, or modification of original routes.
Full integer domain proof applies only to the six-scalar CPU-only projection.
"""
import argparse
from dataclasses import dataclass
import hashlib
import itertools
import json
from pathlib import Path
import random
import statistics
import sys
import time
import tracemalloc

import universal_placement as original

ROOT=Path(__file__).resolve().parents[3]
PINS={
    'docs/nexus-x10/genesis/universal_placement.py':'a2a40b082dd393654eeec03698131682b9f7d5ab352dbc304569f2493b48a9cd',
    'research/bce-executable-memory/BCE-RACA/cog004_resources.py':'882ef164fc920dfbca0d9a135af81a0f4b716aa6f124da0166f3316af5e22f68',
    'research/bce-executable-memory/BCE-RACA/cognitive_frames.py':'9fe7f8ce70637d7389ae64fe613c8e7d8096770a3bbbbabb4d051543d24ae2ef',
}
M=2**20;G=2**30;LIMIT=2**60
CUSHION=256*M;WORK=512*M;EXPAND=512*M;STORAGE=256*M+EXPAND
MAX_DEPTH=6;MAX_CANDIDATES=256;MAX_TRAIN=1024;MAX_HELD=4096
DOMAIN='G17_CPU_SIX_EXACT_INTS_0_TO_2POW60_POSITIVE_FILE_KV_TOTAL_RAM_LE_TOTAL_V1'
SOURCE='0a5040950f728c471f543ba334be6ee0831b0b43'
SCHEMA='BCE-GENESIS-G17-1'
NAMES=('minimum','preferred','trial','cap','storage','threshold')


def need(ok,reason):
    if not ok:raise ValueError(reason)


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def pins(root=ROOT):
    actual={}
    for name,want in PINS.items():
        path=root/name
        with path.open('rb') as f:actual[name]=hashlib.file_digest(f,'sha256').hexdigest()
        need(actual[name]==want,'HOLD_SOURCE_REVISION')
    need((original.MIB,original.GIB,original.CPU_WORKSPACE,original.STARTUP_CUSHION,original.RUNTIME_EXPANSION)==
         (M,G,WORK,CUSHION,EXPAND),'HOLD_SOURCE_CONSTANTS')
    return actual


def domain(values):
    need(type(values) is tuple and len(values)==6 and
         all(type(x) is int and 0<=x<=LIMIT for x in values),'HOLD_INTEGER_DOMAIN')
    f,k,total,ram,commit,disk=values
    need(f>0 and k>0 and total>0 and ram<=total,'HOLD_CPU_BUDGET_DOMAIN')
    return values


@dataclass(frozen=True)
class Case:
    values:tuple
    model:original.Model
    host:original.Host


def prepare(values):
    f,k,total,ram,commit,disk=domain(values)
    # Authored, immutable metadata only. No model file, actual host sample or capability.
    model=original.Model('a'*64,'b'*64,f,(),((256,k),),'Rapid')
    host=original.Host('c'*64,None,'d'*64,total,ram,commit,disk,1,1,'FIXTURE_ONLY','e'*64)
    need(model.valid() and host.valid(1,True),'HOLD_ORIGINAL_DOMAIN')
    return Case(values,model,host)


def guard(case):
    # No caller-supplied object is executed. Cases are private, frozen and exact.
    need(type(case) is Case and type(case.model) is original.Model and
         type(case.host) is original.Host,'HOLD_CASE_SHAPE')
    f,k,t,r,c,s=domain(case.values)
    m,h=case.model,case.host
    need(all(type(x) is int for x in (m.file_bytes,h.ram_total,h.ram,h.commit,h.storage,h.cores,h.sample_ns)) and
         type(m.kv) is tuple and len(m.kv)==1 and type(m.kv[0]) is tuple and len(m.kv[0])==2 and
         all(type(x) is int for x in m.kv[0]) and type(m.blocks) is tuple and not m.blocks and
         all(type(x) is str for x in (m.source_sha256,m.map_sha256,m.role,h.cpu_sha256,h.volume_sha256,h.work_volume_sha256,h.origin)) and
         h.hardware_sha256 is None,'HOLD_CASE_BINDING')
    need((m.file_bytes,m.kv,h.ram_total,h.ram,h.commit,h.storage)==(f,((256,k),),t,r,c,s) and
         (m.source_sha256,m.map_sha256,m.role,h.cpu_sha256,h.volume_sha256,h.work_volume_sha256,h.origin,h.cores,h.sample_ns)==
         ('a'*64,'b'*64,'Rapid','c'*64,'d'*64,'e'*64,'FIXTURE_ONLY',1,1),'HOLD_CASE_BINDING')


def reference(case):
    return original.envelope(case.model,case.values[1],case.host)


def margins_and_units(values):
    f,k,total,ram,commit,disk=values
    rf=max(3*G,(total+4)//5)
    floors={'ram':rf,'commit':2*G,'vram':G,'storage':256*M}
    margins={'ram':max(0,ram-rf),'commit':max(0,commit-2*G),'vram':0,'storage':max(0,disk-256*M)}
    allowance=WORK+k
    lo=(f+allowance+M-1)//M
    hi=(2*f+allowance+M-1)//M
    trial=max(0,min(margins['ram'],margins['commit'])-CUSHION)//M
    return floors,margins,lo,hi,trial


def assemble(values,floors,margins,lo,hi,cap,fit):
    f,k,_,_,_,_=values
    return dict(fit=fit,minimum_bytes=lo*M,preferred_bytes=hi*M,cap_bytes=cap*M,vr_need=0,
                cpu_weight_bytes=f,gpu_weight_bytes=0,kv_cpu_bytes=k,kv_gpu_bytes=0,
                floors=floors,available_after_floors=margins,startup_cushion_bytes=CUSHION,
                runtime_expansion_bytes=EXPAND)


def direct(case):
    values=case.values
    floors,margins,lo,hi,trial=margins_and_units(values)
    return assemble(values,floors,margins,lo,hi,min(hi,trial),lo<=trial and values[5]>=STORAGE)


def v(name):return ('v',name)


def const(value):return ('i',value)


def compile_expr(expr,result_type):
    """Finite typed AST -> bounded immutable postfix. No dynamic evaluation."""
    program=[]
    def visit(node,depth):
        need(type(node) is tuple and bool(node) and type(node[0]) is str and depth<=MAX_DEPTH,'HOLD_DSL_SHAPE_DEPTH')
        op=node[0]
        if op=='v':
            need(len(node)==2 and type(node[1]) is str and node[1] in NAMES,'HOLD_DSL_VARIABLE')
            program.append(('v',NAMES.index(node[1])));return 'int'
        if op=='i':
            need(len(node)==2 and type(node[1]) is int and node[1] in (0,1),'HOLD_DSL_CONSTANT')
            program.append(node);return 'int'
        if op=='b':
            need(len(node)==2 and type(node[1]) is bool,'HOLD_DSL_CONSTANT')
            program.append(node);return 'bool'
        need(op in ('min','max','add','sub','le','lt','ge','gt','and') and len(node)==3,'HOLD_DSL_OPERATOR')
        a,b=visit(node[1],depth+1),visit(node[2],depth+1)
        need(a==b==('bool' if op=='and' else 'int'),'HOLD_DSL_TYPE')
        program.append((op,))
        return 'int' if op in ('min','max','add','sub') else 'bool'
    kind=visit(expr,1)
    need(kind==result_type and len(program)<=2**MAX_DEPTH-1,'HOLD_DSL_RESULT')
    return tuple(program)


def interpret(program,values):
    stack=[]
    for ins in program:
        op=ins[0]
        if op=='v':stack.append(values[ins[1]]);continue
        if op in ('i','b'):stack.append(ins[1]);continue
        y=stack.pop();x=stack.pop()
        if op=='min':z=min(x,y)
        elif op=='max':z=max(x,y)
        elif op=='add':z=x+y
        elif op=='sub':z=x-y
        elif op=='le':z=x<=y
        elif op=='lt':z=x<y
        elif op=='ge':z=x>=y
        elif op=='gt':z=x>y
        elif op=='and':z=x and y
        else:raise ValueError('HOLD_DSL_OPERATOR')
        need(type(z) is bool or (type(z) is int and -4*LIMIT<=z<=4*LIMIT),'HOLD_DSL_RANGE')
        stack.append(z)
    need(len(stack)==1,'HOLD_DSL_STACK')
    return stack[0]


CAP=('min',v('preferred'),v('trial'))
RAM_CAP=('le',v('minimum'),v('cap'))
RAM_TRIAL=('le',v('minimum'),v('trial'))
DISK=('ge',v('storage'),v('threshold'))


@dataclass(frozen=True)
class Candidate:
    genes:tuple
    cap_program:tuple
    fit_program:tuple
    candidate_sha256:str


def make_candidate(genes):
    need(type(genes) is tuple and len(genes)==3,'HOLD_GENE_SHAPE')
    c,r,s=genes
    cp=compile_expr(c,'int');fp=compile_expr(('and',r,s),'bool')
    return Candidate(genes,cp,fp,digest({'schema':SCHEMA,'domain':DOMAIN,'genes':genes}))


def certify(candidate):
    """Proof gate, not induction over examples. Only two recognized normal forms.

    For valid f,k,total,ram,commit,disk, COG004 margins equal the explicit
    integer clamp (vram=0). Set U=MIB, A=resident+WORK+kv, B=A+resident.
    L=ceil(A/U), P=ceil(B/U), T=floor(max(0,min(mram,mcommit)-CUSHION)/U).
    Since f>0, L<=P. Original preferred=P*U; floor(min(P*U,trial_bytes)/U)
    = min(P,T). Thus cap <= trial_bytes always and L<=cap_units iff L<=T
    (or iff L<=cap_units directly). Storage is a known bounded integer;
    original m.storage is non-None and its exact reserve is disk>=STORAGE.
    All other dictionary fields are constructed exactly as original.
    """
    need(type(candidate) is Candidate,'HOLD_CANDIDATE_TYPE')
    c,r,s=candidate.genes
    if c!=CAP or r not in (RAM_CAP,RAM_TRIAL) or s!=DISK:return False
    return candidate==make_candidate(candidate.genes)


def candidate_project(case,candidate):
    values=case.values
    floors,margins,lo,hi,trial=margins_and_units(values)
    env=(lo,hi,trial,0,values[5],STORAGE)
    cap=interpret(candidate.cap_program,env)
    fit=interpret(candidate.fit_program,(lo,hi,trial,cap,values[5],STORAGE))
    return assemble(values,floors,margins,lo,hi,cap,fit)


def genes():
    # Deterministic bounded genetic mutations/crossover of three typed loci.
    cap=(CAP,('min',v('minimum'),v('trial')),('max',v('preferred'),v('trial')),v('trial'),
         ('min',v('preferred'),('sub',v('trial'),const(1))))
    ram=(RAM_TRIAL,RAM_CAP,('lt',v('minimum'),v('trial')),('le',v('preferred'),v('trial')),
         ('le',v('minimum'),('sub',v('trial'),const(1))))
    disk=(DISK,('gt',v('storage'),v('threshold')),
          ('ge',v('storage'),('sub',v('threshold'),const(1))),('b',True))
    return tuple(itertools.product(cap,ram,disk))


def case_at(f,k,trial,disk,limiter,total=32*G):
    rf=max(3*G,(total+4)//5)
    other=trial+2*G
    r=rf+CUSHION+(trial if limiter=='ram' else other)
    c=2*G+CUSHION+(trial if limiter=='commit' else other)
    return (f,k,total,min(r,total),c,disk)


def training_values():
    result=[]
    for f,k in ((1,1),(M-1,M),(M,M+1),(M+1,1),(G,64*M),(4*G,256*M)):
        lo=(f+WORK+k+M-1)//M*M
        hi=(2*f+WORK+k+M-1)//M*M
        for trial,disk,limiter in itertools.product((0,lo-1,lo,hi-1,hi,hi+M),
                                                   (STORAGE-1,STORAGE,STORAGE+1),('ram','commit')):
            result.append(case_at(f,k,trial,disk,limiter))
    result=tuple(dict.fromkeys(result));need(len(result)<=MAX_TRAIN,'HOLD_TRAIN_BOUND')
    return result


def held_values(train):
    # Distinct structural strata, exact bytes around MiB/floor/cap boundaries,
    # RAM/commit-limited, disk threshold, very low memory and high valid range.
    result=[]
    sizes=(3*M-1,3*M,3*M+1,127*M-1,127*M,127*M+1,2*G-1,2*G,2*G+1)
    for f,k in itertools.product(sizes,(17,7*M+1,128*M-1)):
        lo=(f+WORK+k+M-1)//M*M;hi=(2*f+WORK+k+M-1)//M*M
        for trial,disk,limiter in itertools.product((lo-1,lo,lo+1,hi-1,hi,hi+1),
                                                   (STORAGE-1,STORAGE,STORAGE+1),('ram','commit')):
            result.append(case_at(f,k,trial,disk,limiter))
    for f,k,t in itertools.product((1,M,LIMIT-1,LIMIT),(1,M,LIMIT),(1,3*G-1,3*G,3*G+1,LIMIT)):
        for r,c,s in ((0,0,0),(t,2*G-1,STORAGE),(t,LIMIT,LIMIT)):
            result.append((f,k,t,r,c,s))
    rng=random.Random(170017)
    for _ in range(512):
        t=rng.randint(1,LIMIT)
        result.append((rng.randint(1,LIMIT),rng.randint(1,LIMIT),t,rng.randint(0,t),
                       rng.randint(0,LIMIT),rng.randint(0,LIMIT)))
    known=set(train)
    result=tuple(x for x in dict.fromkeys(result) if x not in known)
    need(0<len(result)<=MAX_HELD and not known.intersection(result),'HOLD_HELD_BOUND')
    return result


def search(cases,expected):
    variants=genes();need(len(variants)<=MAX_CANDIDATES and len(set(variants))==len(variants),'HOLD_CANDIDATE_BOUND')
    survivors=[];rejected=[];checks=0
    for g in variants:
        c=make_candidate(g)
        for case,want in zip(cases,expected,strict=True):
            checks+=1
            observed=candidate_project(case,c)
            if observed!=want:
                differing={k:{'expected':want[k],'observed':observed[k]} for k in want if observed[k]!=want[k]}
                rejected.append({'candidate_sha256':c.candidate_sha256,'counterexample':case.values,
                                 'reason':'EXACT_DICTIONARY_MISMATCH','differing':differing})
                break
        else:
            survivors.append(c)
    certified=[c for c in survivors if certify(c)]
    need(bool(certified),'HOLD_NO_PROVED_CANDIDATE')
    # No timings used for search. Deterministic selection by instruction count,
    # then prefer algebraically eliminated cap dependency, then content digest.
    chosen=min(certified,key=lambda c:(len(c.cap_program)+len(c.fit_program),
                                        c.genes[1]!=RAM_TRIAL,c.candidate_sha256))
    return chosen,dict(candidates=len(variants),training_checks=checks,discarded=len(rejected),
                       sampled_survivors=len(survivors),certified=len(certified),
                       unproved_survivors=len(survivors)-len(certified),counterexamples=rejected)


def plan_receipt(candidate,source,pin_map):
    need(type(source) is str and len(source)==40 and all(c in '0123456789abcdef' for c in source),'HOLD_REVISION')
    need(certify(candidate) and pin_map==PINS,'HOLD_CANDIDATE_PROOF')
    body=dict(schema=SCHEMA,domain=DOMAIN,source=source,protected_anchor=SOURCE,pins=pin_map,
              candidate_sha256=candidate.candidate_sha256,genes=candidate.genes,authority=False,
              implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    return dict(body,receipt_sha256=digest(body))


def validate_receipt(receipt,candidate,source,pin_map):
    need(type(receipt) is dict and receipt==plan_receipt(candidate,source,pin_map),'HOLD_CANDIDATE_REVISION')
    return True


def rollback():
    # Never installed or promoted; rollback is refusal of the experimental recipe.
    return {'status':'ORIGINAL_UNCHANGED','candidate_admitted':False,'authority':False}


def compare(cases,candidate):
    expected=[reference(x) for x in cases]
    fit_count=sum(int(x['fit']) for x in expected)
    for case,want in zip(cases,expected,strict=True):
        guard(case)
        need(direct(case)==want and candidate_project(case,candidate)==want,'HOLD_EXACT_PARITY')
    return dict(cases=len(cases),fit=fit_count,not_fit=len(cases)-fit_count,full_dictionary_parity=True)


def windows_resources():
    import ctypes as C
    from ctypes import wintypes as W
    class Mem(C.Structure):
        _fields_=[('cb',W.DWORD),('page_faults',W.DWORD)]+[(k,C.c_size_t) for k in
            ('peak_working_set','working_set','quota_peak_paged','quota_paged','quota_peak_nonpaged','quota_nonpaged',
             'pagefile','peak_pagefile','private')]
    class IO(C.Structure):
        _fields_=[(k,C.c_ulonglong) for k in ('read_ops','write_ops','other_ops','read_bytes','write_bytes','other_bytes')]
    kernel=C.WinDLL('kernel32',use_last_error=True);psapi=C.WinDLL('psapi',use_last_error=True)
    get=kernel.GetCurrentProcess;get.argtypes=[];get.restype=W.HANDLE;h=get()
    mem=Mem();mem.cb=C.sizeof(mem);io=IO()
    q=psapi.GetProcessMemoryInfo;q.argtypes=[W.HANDLE,C.POINTER(Mem),W.DWORD];q.restype=W.BOOL
    i=kernel.GetProcessIoCounters;i.argtypes=[W.HANDLE,C.POINTER(IO)];i.restype=W.BOOL
    need(q(h,C.byref(mem),mem.cb) and i(h,C.byref(io)),'HOLD_WINDOWS_RESOURCE_COUNTERS')
    return dict(working_set=mem.working_set,private=mem.private,peak_working_set_process=mem.peak_working_set,
                **{k:getattr(io,k) for k,_ in IO._fields_})


def time_batch(fn,cases,repetitions,guarded):
    a=windows_resources();start=time.perf_counter_ns();checksum=0
    for _ in range(repetitions):
        for case in cases:
            if guarded:guard(case)
            r=fn(case);checksum+=r['cap_bytes']+int(r['fit'])
    elapsed=time.perf_counter_ns()-start;b=windows_resources()
    return dict(ns=elapsed,calls=len(cases)*repetitions,checksum=checksum,
                private_before=a['private'],private_after=b['private'],working_set_before=a['working_set'],
                working_set_after=b['working_set'],peak_working_set_process=b['peak_working_set_process'],
                io_delta={k:b[k]-a[k] for k in ('read_ops','write_ops','other_ops','read_bytes','write_bytes','other_bytes')})


def benchmark(cases,candidate):
    routes={'original':reference,'direct':direct,'interpreter':lambda case:candidate_project(case,candidate)}
    matrix=[]
    # Shared fixtures already prepared; common validation measured on every
    # guarded call. Matched AB/BA repeated batches, no discarded samples.
    for guarded in (False,True):
        for baseline in ('original','direct'):
            for idx in range(6):
                order=(baseline,'interpreter') if idx%2==0 else ('interpreter',baseline)
                rows={name:time_batch(routes[name],cases,4,guarded) for name in order}
                need(rows[baseline]['checksum']==rows['interpreter']['checksum'],'HOLD_BENCHMARK_PARITY')
                matrix.append(dict(guarded=guarded,baseline=baseline,iteration=idx,order=order,rows=rows))
    heap={}
    # Separate tracer to avoid changing latency measurements.
    for name,fn in routes.items():
        tracemalloc.start()
        try:
            for case in cases:
                guard(case);fn(case)
            current,peak=tracemalloc.get_traced_memory()
            heap[name]=dict(current_bytes=current,peak_bytes=peak)
        finally:tracemalloc.stop()
    return matrix,heap


def economics(matrix,setup_ns):
    result={}
    for guarded in (False,True):
        for base in ('original','direct'):
            pairs=[r for r in matrix if r['guarded']==guarded and r['baseline']==base]
            a=[r['rows'][base]['ns']/r['rows'][base]['calls'] for r in pairs]
            b=[r['rows']['interpreter']['ns']/r['rows']['interpreter']['calls'] for r in pairs]
            delta=[x-y for x,y in zip(a,b,strict=True)]
            # Conservative amortization only if every observed paired difference positive.
            raw_deltas=[r['rows'][base]['ns']-r['rows']['interpreter']['ns'] for r in pairs]
            calls=pairs[0]['rows'][base]['calls']
            need(all(r['rows'][base]['calls']==r['rows']['interpreter']['calls']==calls for r in pairs),'HOLD_BENCHMARK_CALLS')
            min_delta=min(raw_deltas)
            break_even=(setup_ns*calls)//min_delta+1 if min_delta>0 else None
            result[('guarded' if guarded else 'raw')+'_'+base]=dict(original_median_ns=statistics.median(a),
                interpreter_median_ns=statistics.median(b),paired_saving_ns=delta,
                all_pairs_positive=min_delta>0,break_even_calls=break_even,observed_calls=calls*len(pairs))
    return result


def run(source):
    phases={}
    def timed(name,fn,*args):
        t=time.perf_counter_ns();r=fn(*args);phases[name]=time.perf_counter_ns()-t;return r
    setup_before=windows_resources()
    pin_map=timed('source_verification',pins)
    train=timed('training_construction',lambda:tuple(prepare(x) for x in training_values()))
    expectations=timed('training_original_reference',lambda:tuple(reference(x) for x in train))
    candidate,search_row=timed('bounded_search_and_proof',search,train,expectations)
    # Measure reproducible identical choice without a second economics/search pass:
    # certifier and deterministic fixed order; separate tests rerun on small fixture.
    receipt=timed('candidate_receipt',plan_receipt,candidate,source,pin_map)
    timed('revision_validation',validate_receipt,receipt,candidate,source,pin_map)
    held=timed('heldout_construction',lambda:tuple(prepare(x) for x in held_values(tuple(c.values for c in train))))
    train_result=timed('training_full_parity',compare,train,candidate)
    held_result=timed('heldout_full_parity',compare,held,candidate)
    # Fixed disjoint, structural held-out sample for benchmarks; all held-out cases
    # above checked exactly, no benchmark selection by measured outcome.
    bench=held[::max(1,len(held)//384)][:384]
    setup_ns=sum(phases.values())
    setup_after=windows_resources()
    matrix,heap=benchmark(bench,candidate)
    # Strict gate: all guarded AND raw matched pairs vs both baselines positive,
    # and break-even within actual measured interpreter calls (not extrapolated).
    actual_calls=sum(r['rows']['interpreter']['calls'] for r in matrix)
    cleanup_before=windows_resources()
    start=time.perf_counter_ns();released=rollback();del train,held,bench,expectations,candidate
    phases['cleanup']=time.perf_counter_ns()-start
    cleanup_after=windows_resources()
    # Include observed cleanup cost in final gate and break-even.
    setup_ns+=phases['cleanup'];econ=economics(matrix,setup_ns)
    eligible=all(r['all_pairs_positive'] and r['break_even_calls']<=r['observed_calls'] for r in econ.values())
    return dict(schema=SCHEMA,source=source,authority=False,scope='AUTHORED_EXACT_CPU_INTEGER_PROJECTION_ONLY',
         receipt=receipt,search=search_row,training=train_result,heldout=held_result,phases_ns=phases,
         setup_and_cleanup_ns=setup_ns,setup_resources={'before':setup_before,'after':setup_after},
         cleanup_resources={'before':cleanup_before,'after':cleanup_after},
         benchmarks=matrix,python_heap=heap,economics=econ,actual_interpreter_calls=actual_calls,
         economic_decision='SCOPED_CANDIDATE_REVIEW_ONLY' if eligible else 'NO_CHANGE',
         product_decision='NO_CHANGE',rollback=released,model_loads=0,real_dispatches=0,
         physical_qualification='NOT_RUN',actual_named_harness='NOT_RUN')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    need(sys.platform=='win32','HOLD_WINDOWS_ACTIONS_ONLY')
    report=run(a.source);raw=json.dumps(report,sort_keys=True,separators=(',',':'),allow_nan=False)
    with a.output.open('x',encoding='utf-8') as f:f.write(raw+'\n')
    # Split long evidence into bounded individual log records for independent readback.
    for key,value in report.items():
        if key=='search':
            print('G17_EVIDENCE '+json.dumps({'search':{k:v for k,v in value.items() if k!='counterexamples'}},sort_keys=True,separators=(',',':')),flush=True)
            for row in value['counterexamples']:print('G17_COUNTEREXAMPLE '+json.dumps(row,sort_keys=True,separators=(',',':')),flush=True)
        elif key=='benchmarks':
            for row in value:print('G17_BENCH '+json.dumps(row,sort_keys=True,separators=(',',':')),flush=True)
        else:print('G17_EVIDENCE '+json.dumps({key:value},sort_keys=True,separators=(',',':')),flush=True)
    return 0


if __name__=='__main__':sys.exit(main())
