"""G16.10R model-free measurement only. External diagnostic, never admission authority.

Each run is a fresh Windows process. In traced runs, wrappers call the original
functions exactly once, return the original result, and propagate exceptions.
Only the owned worker's Python entry point changes to collect a separate receipt;
the original worker main, witness, native calls, limits and exit handling remain.
"""
import argparse
from contextlib import ExitStack
from functools import wraps
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import time
from types import FunctionType, SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve()
SCHEMA = 'BCE-GENESIS-G16.10R-DIAGNOSTIC-1'
MAX_RECEIPT = 65536
RELEASE_SOURCE = '885f8aa3872c'  # full identity comes from the already pinned release ZIP
ROWS = ('installed-baseline', 'installed-traced', 'portable-baseline', 'portable-traced')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


class Ledger:
    def __init__(self, clock=time.perf_counter_ns):
        self.clock, self.stack, self.rows = clock, [], {}

    def call(self, name, fn, *args, **kwargs):
        frame = [self.clock(), 0]
        self.stack.append(frame)
        failed = False
        try:
            return fn(*args, **kwargs)
        except BaseException:
            failed = True
            raise
        finally:
            elapsed = self.clock() - frame[0]
            self.stack.pop()
            require(elapsed >= frame[1] >= 0, 'HOLD_PHASE_ACCOUNTING')
            row = self.rows.setdefault(name, dict(calls=0, inclusive_ns=0, exclusive_ns=0, errors=0))
            row['calls'] += 1
            row['inclusive_ns'] += elapsed
            row['exclusive_ns'] += elapsed - frame[1]
            row['errors'] += int(failed)
            if self.stack:
                self.stack[-1][1] += elapsed

    def wrap(self, name, fn):
        @wraps(fn)
        def timed(*args, **kwargs):
            return self.call(name, fn, *args, **kwargs)
        return timed


def install(stack, ledger, module, names):
    for attr, phase in names.items():
        stack.enter_context(patch.object(module, attr, ledger.wrap(phase, getattr(module, attr))))


def read_receipt(path):
    with path.open('rb') as f:
        raw = f.read(MAX_RECEIPT + 1)
    require(0 < len(raw) <= MAX_RECEIPT, 'HOLD_PHASE_RECEIPT_BOUND')
    return json.loads(raw)


def write_receipt(path, value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    require(len(raw) <= MAX_RECEIPT, 'HOLD_PHASE_RECEIPT_BOUND')
    with path.open('xb') as f:
        f.write(raw)


def verify_ledger(rows, root):
    require(type(rows) is dict and root in rows, 'HOLD_PHASE_ROOT')
    require(all(type(r) is dict and set(r) == {'calls','inclusive_ns','exclusive_ns','errors'}
                and all(type(v) is int and v >= 0 for v in r.values())
                and r['calls'] >= r['errors'] and r['inclusive_ns'] >= r['exclusive_ns']
                for r in rows.values()), 'HOLD_PHASE_SCHEMA')
    require(rows[root]['calls'] == 1 and
            sum(r['exclusive_ns'] for r in rows.values()) == rows[root]['inclusive_ns'],
            'HOLD_PHASE_ACCOUNTING')
    return rows[root]['inclusive_ns']


def load(root):
    root = root.resolve(strict=True)
    sys.path.insert(0, str(root/'docs/nexus-x10/genesis'))
    import backend_capability as backend
    require(Path(backend.__file__).resolve().is_relative_to(root), 'HOLD_PROBE_SOURCE')
    backend._imports()
    import real_model_probe as real
    import ggml_native_probe as native
    import hardware_discovery as hd
    import cog004_resources as resources
    from backend_bridge import HeldFile
    return backend, real, native, hd, resources, HeldFile


def identity_hooks(stack, ledger, held):
    install(stack, ledger, held, {'__enter__':'held_open','_hash':'digest_sha256','close':'held_close'})
    check = held.check
    def traced(self, *, full=False):
        return ledger.call('held_full_check' if full else 'held_metadata_check', check, self, full=full)
    stack.enter_context(patch.object(held, 'check', traced))


def command_phase(name, args):
    if name == 'powershell.exe':
        script = args[-1]
        if 'Get-CimInstance Win32_Processor' in script:
            return 'powershell_cpu_gpu_identity'
        if 'Get-Volume -FilePath' in script:
            return 'powershell_storage_inventory'
    if name == 'nvidia-smi':
        return 'nvidia_metadata_command'
    return 'other_metadata_command'


def parent_hooks(stack, ledger, mods):
    backend, real, native, hd, resources, held = mods
    identity_hooks(stack, ledger, held)
    install(stack, ledger, backend, {'_paths':'path_validation','_guard_budget':'budget_guard',
        '_check_witness':'witness_validation','_same_host':'host_identity_comparison','_make_cpu':'capability_binding'})
    install(stack, ledger, backend.u, {'capture_host':'host_capture'})
    install(stack, ledger, hd, {'windows_volume':'volume_native_identity','windows_cpu_fallback':'registry_cpu_identity'})
    install(stack, ledger, resources, {'sample':'budget_fresh_os_sample'})
    install(stack, ledger, real, {'host_memory':'budget_native_memory'})
    discover, command, os_resources = hd.discover, hd.command, hd.os_resources
    def run(name, args):
        return ledger.call(command_phase(name, args), command, name, args)
    def discover_traced(folder):
        # Original defaults, with only observation of the exact callback results.
        return ledger.call('hardware_discover', discover, folder, run=run,
                           resources=ledger.wrap('budget_inventory_sample', os_resources))
    stack.enter_context(patch.object(hd, 'discover', discover_traced))


def worker_hooks(stack, ledger, mods, observations):
    backend, real, native, hd, resources, held = mods
    identity_hooks(stack, ledger, held)
    install(stack, ledger, real, {'runtime_preflight':'runtime_preflight','check_options':'original_options',
        'host_guard_preflight':'job_guard','require_host_reserve':'job_budget_guard','host_memory':'budget_native_memory'})
    install(stack, ledger, native, {'extract_verified':'archive_verified_extraction','native_probe':'native_abi_allocator',
                                    'file_sha':'native_file_sha256'})
    install(stack, ledger, real.WinJob, {'__init__':'job_create','assign':'job_assign','limits':'job_limits',
                                       'active':'job_active','close':'job_close'})
    sample = real.WinJob.sample
    def sample_traced(self):
        value = ledger.call('job_sample', sample, self)
        observations.append({k:value[k] for k in ('active_processes','job_limit_bytes',
            'peak_job_commit_bytes','peak_process_commit_bytes','private_bytes','working_set_bytes')})
        return value
    stack.enter_context(patch.object(real.WinJob, 'sample', sample_traced))
    run = subprocess.run
    def run_traced(args, *a, **kw):
        if isinstance(args, (tuple,list)) and Path(args[0]).name.lower() == 'llama-server.exe':
            return ledger.call('parser_help' if args[-1] == '--help' else 'parser_version', run, args, *a, **kw)
        return run(args, *a, **kw)
    stack.enter_context(patch.object(subprocess, 'run', run_traced))


def worker(root, archive, stage, threads):
    mods = load(root)
    backend = mods[0]
    ledger, observations = Ledger(), []
    # Invoke original main unchanged, including its fail-closed witness and exit code.
    sys.argv = [str(Path(backend.__file__).resolve()), '--worker', str(archive), str(stage), str(threads)]
    with ExitStack() as stack:
        worker_hooks(stack, ledger, mods, observations)
        code = ledger.call('worker_root', backend.main)
    verify_ledger(ledger.rows, 'worker_root')
    write_receipt(stage/'g1610-phases.json', dict(schema=SCHEMA, phases=ledger.rows,
        job_samples=observations, exit_code=code, authority=False))
    return code


def traced_argv(args, backend_file, root):
    require(type(args) is list and len(args) == 8 and
            args[:5] == [sys.executable,'-I','-B',str(backend_file),'--worker'],
            'HOLD_PROBE_TRANSPORT')
    return [*args[:3],str(HERE),'--worker',str(root),*args[5:]]


def trace_transport(stack, ledger, backend, root, children):
    original = backend._probe_cpu
    def transport_run(args, **kw):
        stage = Path(args[6])
        require(kw['cwd'] == stage and kw['timeout'] == backend.MAX_PROBE_SECONDS and
                kw['check'] is False and all(kw[k] == subprocess.DEVNULL for k in ('stdin','stdout','stderr')),
                'HOLD_PROBE_TRANSPORT')
        command = traced_argv(args, Path(backend.__file__).resolve(), root)
        start = time.perf_counter_ns()
        try:
            proc = subprocess.run(command, **kw)
        finally:
            wait = time.perf_counter_ns() - start
        path = stage/'g1610-phases.json'
        child = read_receipt(path) if path.is_file() else None
        if child is not None:
            require(child['schema'] == SCHEMA and child['authority'] is False and
                    child['exit_code'] == proc.returncode, 'HOLD_CHILD_PHASE_RECEIPT')
            require(verify_ledger(child['phases'],'worker_root') <= wait,'HOLD_WORKER_BOUNDARY')
        children.append(dict(process_wait_ns=wait, exit_code=proc.returncode, worker=child))
        return proc
    # Clone only the worker transport globals in this isolated diagnostic process.
    # The original code object, directory lifecycle, witness parsing and exceptions stay unchanged.
    cloned = FunctionType(original.__code__,dict(original.__globals__,
                          subprocess=SimpleNamespace(run=transport_run,DEVNULL=subprocess.DEVNULL)), original.__name__)
    stack.enter_context(patch.object(backend,'_probe_cpu',ledger.wrap('owned_worker_transport',cloned)))


def scope(result):
    fields = ('status','registered_capabilities','authority','model_downloads','model_loads','real_dispatches',
              'physical_qualification','product_decision','worker_released','elapsed_ns')
    r = {k:result[k] for k in fields if k in result}
    require(all(r[k] == 0 and type(r[k]) is int for k in ('model_downloads','model_loads','real_dispatches'))
            and r['authority'] is False and r['physical_qualification'] == 'NOT_RUN','HOLD_DIAGNOSTIC_SCOPE')
    if r['registered_capabilities'] == 1:
        w, h = result['native_witness'], result['host']
        n, g = w['native'], w['guard']
        require(r['worker_released'] is True and g['active_processes_after'] == 0,'HOLD_DIAGNOSTIC_RELEASE')
        r['exact_scope'] = dict(archive_sha256=w['archive_sha256'],runtime_sha256=w['runtime_sha256'],
            options=w['options'],profiles=w['profiles'],dll_sha256=n['dll_sha256'],requested_bytes=n['requested_bytes'],
            allocated_bytes=n['allocated_bytes'],release=[n[k] for k in ('buffer_clear','buffer_free','backend_free','llama_backend_free')],
            guard_status=g['status'],job_limit_bytes=g['job_limit_bytes'],active_processes_after=g['active_processes_after'],
            cpu_sha256=h['cpu_sha256'],volume_sha256=h['volume_sha256'],work_volume_sha256=h['work_volume_sha256'],
            cores=h['cores'],ram_total=h['ram_total'],cpu_index=[d['index'] for d in n['devices'] if d['kind']=='CPU'])
    return r


def measure(root, runtime, work, mode, output):
    require(platform.system() == 'Windows' and mode in ROWS,'HOLD_WINDOWS_DIAGNOSTIC')
    root, runtime, work = (p.resolve(strict=True) for p in (root,runtime,work))
    mods = load(root)
    backend = mods[0]
    from resource_harness_endpoint import verify_sources
    from portable_acl import WindowsACL
    # Source provenance validation is deliberately outside timed bridge.
    start = time.perf_counter_ns()
    if mode.startswith('portable-'):
        from portable_manifest import verify
        m = verify(root)
        require(m['source'].startswith(RELEASE_SOURCE) and m['engine_archive_sha256']==backend.ARCHIVE,
                'HOLD_PORTABLE_REVISION')
    verify_sources()
    source_verify_ns = time.perf_counter_ns() - start
    ledger, children = Ledger(), []
    session = WindowsACL().new_root(work)
    try:
        if mode.endswith('-traced'):
            with ExitStack() as stack:
                parent_hooks(stack, ledger, mods)
                trace_transport(stack, ledger, backend, root, children)
                result = ledger.call('bridge_root',backend.bridge,runtime,session,session,device='CPU')
            verify_ledger(ledger.rows,'bridge_root')
        else:
            result = backend.bridge(runtime,session,session,device='CPU')
    finally:
        session.rmdir()  # only this exact empty owner-created directory
    row = dict(schema=SCHEMA,mode=mode,python=platform.python_version(),result=scope(result),
               source_verify_ns=source_verify_ns,phases=ledger.rows,children=children,
               owned_session_removed=True,authority=False)
    write_receipt(output,row)
    print('G1610_ROW '+json.dumps(row,sort_keys=True,separators=(',',':')),flush=True)


def summarize(rows):
    require([r['mode'] for r in rows] == list(ROWS) and all(r['schema']==SCHEMA and
            r['authority'] is False and r['owned_session_removed'] is True for r in rows),'HOLD_PHASE_MATRIX')
    good = [r for r in rows if r['result']['registered_capabilities']==1]
    exact = len(good)==len(rows) and all(r['result']['exact_scope']==good[0]['result']['exact_scope'] for r in good)
    complete = True
    for r in rows:
        if not r['mode'].endswith('-traced'):
            require(not r['phases'] and not r['children'],'HOLD_BASELINE_TRACE')
            continue
        verify_ledger(r['phases'],'bridge_root')
        if len(r['children']) != 1 or r['children'][0]['worker'] is None:
            complete = False
    return dict(schema=SCHEMA,scoped_passes=len(good),trials=len(rows),exact_scope_parity=exact,
                instrumentation_complete=complete,prior_refusal_cause='UNKNOWN_NOT_RECORDED',
                product_decision='NO_CHANGE',optimization='PARK_NO_REMOVABLE_CHECK_DEMONSTRATED',
                trained_inference='NOT_RUN',authority=False)


def main():
    if len(sys.argv)==6 and sys.argv[1]=='--worker':
        return worker(*(Path(x) for x in sys.argv[2:5]),int(sys.argv[5]))
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path);p.add_argument('--runtime',type=Path)
    p.add_argument('--work',type=Path);p.add_argument('--mode',choices=ROWS)
    p.add_argument('--output',type=Path);p.add_argument('--summarize',type=Path,nargs=4)
    a=p.parse_args()
    if a.summarize:
        print('G1610_SUMMARY '+json.dumps(summarize([read_receipt(x) for x in a.summarize]),sort_keys=True),flush=True)
    else:
        measure(a.root,a.runtime,a.work,a.mode,a.output)
    return 0


if __name__=='__main__':
    sys.exit(main())
