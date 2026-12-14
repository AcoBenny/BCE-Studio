"""COG-005 offline product entry; native CPU, explicit existing local model only.
No solver, new memory store, downloads, compilation, retries or Stable writes.
"""
import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import socket
import struct
import tempfile
import time
from contextlib import ExitStack
from unittest.mock import patch

import cognitive_frames as F
import cog002_native_bridge as B
import cog003_converter as C
import cog003_pilot as P
import cog004_resources as R

HERE = Path(__file__).resolve().parent


def need(ok, msg):
    F.require(ok, msg)


def commit_free():
    # Real system commit headroom, not a process or GPU allocation measurement.
    class Info(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in (
            'total', 'limit', 'peak', 'physical', 'available', 'cache', 'kernel',
            'paged', 'nonpaged', 'page')] + [(n, wintypes.DWORD) for n in ('handles', 'processes', 'threads')]
    need(os.name == 'nt', 'Windows native required')
    p = Info(); p.cb = ctypes.sizeof(p)
    fn = ctypes.WinDLL('psapi', use_last_error=True).GetPerformanceInfo
    fn.argtypes = [ctypes.POINTER(Info), wintypes.DWORD]; fn.restype = wintypes.BOOL
    need(fn(ctypes.byref(p), p.cb) and p.limit >= p.total and p.page > 0, 'commit telemetry HOLD')
    return (p.limit - p.total) * p.page


def listener(port, pid):
    # Observe IPv4 loopback listener ownership; no scanning or network request.
    f = ctypes.WinDLL('iphlpapi', use_last_error=True).GetExtendedTcpTable
    f.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), wintypes.BOOL,
                  wintypes.ULONG, ctypes.c_int, wintypes.ULONG]
    f.restype = wintypes.DWORD
    size = wintypes.DWORD(0)
    need(f(None, ctypes.byref(size), False, 2, 3, 0) == 122 and 4 <= size.value <= 1048576,
         'TCP listener inventory unavailable')
    buf = ctypes.create_string_buffer(size.value)
    need(f(buf, ctypes.byref(size), False, 2, 3, 0) == 0, 'TCP listener inventory changed')
    raw = buf.raw; count = struct.unpack_from('<I', raw)[0]
    need(count <= (min(len(raw), size.value)-4)//24, 'TCP listener inventory size')
    return any(state == 2 and socket.inet_ntoa(struct.pack('<I', addr)) == '127.0.0.1'
               and socket.ntohs(local_port & 65535) == port and owner == pid
               for state, addr, local_port, _, _, owner in struct.iter_unpack('<6I', raw[4:4+24*count]))


def process_token(pid):
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.OpenProcess.restype = wintypes.HANDLE
    k.CloseHandle.argtypes = [wintypes.HANDLE]; k.CloseHandle.restype = wintypes.BOOL
    k.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)]*4
    k.GetProcessTimes.restype = wintypes.BOOL
    h = k.OpenProcess(0x1000, False, pid)
    need(bool(h), 'model process unavailable')
    try:
        fields = [wintypes.FILETIME() for _ in range(4)]
        need(k.GetProcessTimes(h, *(ctypes.byref(x) for x in fields)), 'model process identity unavailable')
        return [pid, fields[0].dwHighDateTime, fields[0].dwLowDateTime]
    finally:
        k.CloseHandle(h)


def observed(folder, scope, snapshots, extra=None):
    if extra is not None:
        extra()
    s = R.sample(folder)
    s['storage'] = min(s['storage'], R.sample(Path(tempfile.gettempdir()))['storage'])
    s['commit'] = commit_free(); s['scope'] = scope
    s['origin'] += '; GetPerformanceInfo system commit; min(work/temp free)'
    s['at'] = time.monotonic()
    snapshots.append(s)
    return s


def backend(name, op, identity, scope, invoke, sample, ram, commit, storage):
    # Planning allowances; existing native Job limit remains a separate enforcement boundary.
    return R.Backend(name, op, identity, scope, 'CPU',
                     {'ram':ram, 'commit':commit, 'vram':0, 'storage':storage},
                     {'RAM':0,'VRAM':0,'STORAGE':0}, None, None, (), True, invoke, sample)


def record_dispatch(router, op, ident, workload, receipts, args=()):
    result = router.dispatch(op, ident, workload, args)
    receipts.append({k:v for k,v in result.items() if k != 'result'})
    need(result['status'] == 'DISPATCHED', 'resource route HOLD: '+str(result.get('reason', result.get('rejected', {}))))
    return result['result']


def memory(work, report):
    evidence = HERE/'evidence'/'COG002-portable-result.json'
    need(B.sha(evidence) == B.EVIDENCE, 'frozen learning receipt changed')
    original = json.loads(evidence.read_bytes()); binding = original['record']['binding']
    cache = R.DerivedMemory(evidence.parent)
    ident = F.identity(['COG005','metadata',binding]); scope = 'derived-metadata'
    sample = lambda: R.sample(work)
    b = backend('metadata-cpu','metadata',ident,scope,
                lambda:cache.read(B.SYMBOL,binding,sample()),sample,4*R.MAX_RECORD,0,0)
    m = record_dispatch(R.Router([b]),'metadata',ident,F.identity([B.SYMBOL]),report['dispatch'])
    need(m.pop('record') == original['record'], 'derived record differs')
    report['memory'] = m  # cache metadata is never native or canonical authority
    return cache  # retain cache for this session; native recall independently verifies its source


def native_router(lab, folder, report, invoke):
    import qualify_native as Q
    snap, db, _, _ = Q.binding(lab)
    ident = F.identity(['COG005','native',B.ENGINE]); scope = F.identity([ident,snap,str(lab.path)])
    sample = lambda: observed(folder,scope,report['samples'])
    b = backend('native-cpu','native',ident,scope,invoke,sample,512*R.MIB,512*R.MIB,db.stat().st_size+16*R.MIB)
    return R.Router([b]), ident, snap['revision']


def native_fixture(engine, work, report):
    def routed(lab, proposal, root, roles, entities, folder):
        invoke = lambda: B.route(lab,proposal,root,roles,entities,folder)
        router, ident, rev = native_router(lab,folder,report,invoke)
        result = record_dispatch(router,'native',ident,F.identity([rev,root,roles,entities]),report['dispatch'])
        need(result['status']=='PASS_NATIVE_LINK' and result['binding']['revision']==rev, 'native link HOLD')
        return result
    # Fixture setup stays in the existing isolated lab; only the grouped route uses the router.
    return B.demo(engine,work,route_fn=routed)


def direct_fixture(engine, work, report):
    questions = ['What is current2 of bus_a?',P.QUESTIONS[1],'What is current2 of bus_a?']
    parse = lambda q,l: P.ALLOWED[0] if q == questions[0] and l=='EN' else P.parse(q,l)
    req = F.request(questions,'EN'); valid = lambda g:g in P.ALLOWED
    prepared = R.prepare(req,parse,valid,P.ALLOWED)
    approved = C.approve(req,parse,valid,P.ALLOWED,prepared)
    need(approved['status']=='READY' and approved['goals']==P.EXPECTED_GOALS,'deterministic fixture mapping')
    native = native_fixture(engine,work/'native',report)
    answers = C.render(native,approved['goals'])
    need([r['status'] for r in answers]==['OK','UNKNOWN','OK'] and
         [r['values'][0] if r['status']=='OK' else None for r in answers]==P.EXPECTED,'fixture answers')
    report.update(native=native['status'],answers=answers,native_cost=native['cost'],model_calls=0,
                  status='PASS_DETERMINISTIC_FIXTURE')


def direct_lab(engine, labpath, work, report):
    import qualify_native as Q
    import coordinator, mb6_native
    from adapters import translate
    from coordinator import valid_goal
    installed=(Path.home()/'AppData/Local/BCEStudio').resolve()
    labpath=labpath.resolve()
    need(not any(labpath.is_relative_to(p) or p.is_relative_to(labpath) for p in (installed,HERE.parent,work)), 'isolated lab required')
    need((labpath/'CURRENT').is_file() and not (labpath/'CURRENT').is_symlink() and (labpath/'BCL-LAB').is_file(), 'existing initialized BCL lab required')
    req=F.request([input('Question: ').strip()],input('Language (RO/EN): ').strip().upper())
    def parse(q,l):
        result=translate({'language':l,'question':q,'facts':[]})
        return result[0] if result is not None else None
    goals=[parse(q,req['language']) for q in req['questions']]
    need(all(g is not None and valid_goal(g) for g in goals),'unsupported deterministic question; no automatic LLM')
    with ExitStack() as stack:
        for mod in (Q,coordinator,mb6_native): stack.enter_context(patch.object(mod,'ENGINE_SHA256',B.ENGINE))
        with Q.Lab(labpath,engine) as lab:
            prepared=R.prepare(req,parse,valid_goal,goals)
            router,ident,rev=native_router(lab,work,report,R.direct_adapter(lab,B.ENGINE))
            routed=R.execute_approved(req,parse,valid_goal,goals,prepared,None,router,ident,rev)
            report['dispatch'].append({k:v for k,v in routed.items() if k not in ('result','answers')})
            need(routed['status']=='DISPATCHED','native route HOLD')
            P.write(work/'native-result.json',routed['result'])
            report.update(status='DIRECT_RESULT',native=routed['result']['status'],answers=routed['answers'],model_calls=0)


def model_factory(args, report):
    need(input('Existing CPU-only loopback llama-server, profile admitted by owner? Type CPU: ').strip()=='CPU', 'model not admitted')
    pid=int(input('Listener PID: ')); ram=int(input('Incremental RAM planning allowance MiB: ')); commit=int(input('Incremental commit planning allowance MiB: '))
    need(0<pid<2**32 and 0<ram<=32768 and 0<commit<=32768,'model planning profile')
    token=process_token(pid)
    def check():
        need(process_token(pid)==token and listener(args.port,pid),'exact loopback process unavailable')
    check(); raw=C.LocalModel(args.port,args.model,args.timeout)
    ident=F.identity([args.model_sha256,args.quantization,args.server_version,args.context,args.model])
    scope=F.identity([ident,token,args.port,'owner-declared-CPU-only'])
    sample=lambda:observed(args.work.parent,scope,report['samples'],check)
    b=backend('local-model-cpu','model',ident,scope,raw.complete,sample,ram*R.MIB,commit*R.MIB,16*R.MIB)
    scheduled=R.ScheduledModel(R.Router([b]),ident)
    report['model_profile']={'origin':'explicit owner CPU declaration; listener PID/time observed; weights/backend not attested',
                             'pid':pid,'ram_planning_bytes':ram*R.MIB,'commit_planning_bytes':commit*R.MIB}
    class Model:
        @property
        def attempts(self): return raw.attempts
        def complete(self,instruction,data,schema):
            try:
                result=scheduled.complete(instruction,data,schema); check(); return result
            finally: report['model_dispatch']=list(scheduled.receipts); report['model_calls']=raw.attempts
    return Model()


def combined(engine, work, report):
    args=argparse.Namespace(engine=engine,work=work/'paired',port=int(input('Existing loopback port: ')),
        model=input('Exact server model alias: ').strip(),model_sha256=input('Existing GGUF SHA256: ').strip(),
        quantization=input('Quantization: ').strip(),server_version=input('Server version: ').strip(),
        context=int(input('Context size: ')),timeout=60)
    code=P.pilot(args,make_model=lambda a:model_factory(a,report),
                 native_runner=lambda e,w:native_fixture(e,w,report))
    paired=json.loads((args.work/'result.json').read_bytes())
    report.update(status='PAIRED_OBSERVATION_COMPLETE' if code==0 else 'HOLD',native=paired['native'],
                  paired_report='paired/result.json',model_calls=paired['model_attempts'])


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--engine',type=Path,required=True); ap.add_argument('--work',type=Path,required=True)
    a=ap.parse_args(); engine=a.engine.resolve(); work=a.work.resolve()
    need(os.name=='nt' and struct.calcsize('P')==8 and B.sha(engine)==B.ENGINE,'exact Windows x64 engine required')
    need(work.is_dir() and not (work/'product-result.json').exists(),'fresh report root')
    report={'status':'HOLD','engine_sha256':B.ENGINE,'native':'NOT_RUN','model_calls':0,'dispatch':[],
            'samples':[],'gpu_vram':'NOT_RUN','physical_ssd':'NOT_RUN','independent':'HOLD','retry':False,
            'scope':'system samples and planning allowances; not process peaks, GPU placement or performance qualification'}
    try:
        choice=input('BCE: 1 deterministic fixture | 2 combined local model pilot | 3 existing isolated lab query: ').strip()
        need(choice in ('1','2','3'),'no operation selected')
        initial=observed(work,'preflight',report['samples']); margin,_=R.margins(initial,engine=True)
        need(all(margin[k] is not None and margin[k]>=n for k,n in [('ram',512*R.MIB),('commit',512*R.MIB),('storage',16*R.MIB)]),'native planning reserve HOLD')
        cache=memory(work,report)
        if choice=='1': direct_fixture(engine,work,report)
        elif choice=='2': combined(engine,work,report)
        else: direct_lab(engine,Path(input('Existing isolated BCL lab folder: ').strip().strip('"')),work,report)
        need(B.sha(engine)==B.ENGINE,'engine changed during operation')
        observed(work,'postflight',report['samples'])
    except (ValueError,OSError,KeyError,TypeError,EOFError,RuntimeError) as exc:
        report.update(status='HOLD',reason=str(exc)[:400])
    finally:
        P.write(work/'product-result.json',report)
    print(json.dumps(report,indent=2,allow_nan=False))
    return 0 if report['status'] in ('PASS_DETERMINISTIC_FIXTURE','DIRECT_RESULT','PAIRED_OBSERVATION_COMPLETE') else 2


if __name__=='__main__': raise SystemExit(main())
