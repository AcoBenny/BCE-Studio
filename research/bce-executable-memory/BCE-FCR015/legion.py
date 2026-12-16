"""Portable offline BCE FCR015 qualification. Uses isolated, disposable pilot data."""
import ctypes as C, hashlib, json, os, platform, shutil, sqlite3, sys, tempfile, time, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent if ROOT.name=='BCE-FCR015' else ROOT
FILES=["BCE-FCR003/compiler.py","BCE-FCR003/wir.py","BCE-FCR004/lift.py","BCE-FCR004/codec.py","BCE-FCR005/common.py","BCE-FCR006/env6.py","BCE-FCR006/grammar.py","BCE-FCR006/learn6.py","BCE-FCR006/lift6.py","BCE-FCR008/experiment.py","BCE-FCR012/prototype.py","BCE-FCR013/product.py","BCE-FCR014/pilot.py","BCE-FCR014/import_corpus.py","BCE-FCR014/corpus.py","BCE-FCR014/corpus.jsonl"]
def require(test,msg):
    if not test: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def build():
    data={n:(BASE/n).read_bytes() for n in FILES}
    data['legion.py']=Path(__file__).read_bytes()
    data['START.cmd']=('\r\n'.join(['@echo off','setlocal','cd /d "%~dp0" || exit /b 1',
        'py -3 -I -B -c "import sys,sqlite3;sys.exit(sys.version_info < (3,10))" >nul 2>&1',
        'if errorlevel 1 goto fallback','py -3 -I -B legion.py','goto done',':fallback',
        'python -I -B legion.py',':done','set "RC=%errorlevel%"','if not "%RC%"=="0" echo Test failed. Check Python 3.10+ and the error above.','pause','exit /b %RC%',''])).encode()
    data['manifest.json']=json.dumps({n:sha(b) for n,b in data.items()},sort_keys=True).encode()
    with zipfile.ZipFile('BCE-FCR015-Legion.zip','x') as z:
        for n,b in sorted(data.items()):z.writestr(zipfile.ZipInfo(n),b,compress_type=zipfile.ZIP_DEFLATED)
def verify():
    hashes=json.loads((ROOT/'manifest.json').read_text())
    require(set(hashes)==set(FILES+['legion.py','START.cmd']),'manifest inventory')
    for n,h in hashes.items():require(sha((ROOT/n).read_bytes())==h,'checksum '+n)

def metrics():
    if os.name!='nt':
        import resource
        r=resource.getrusage(resource.RUSAGE_SELF)
        m={'maxrss_raw':r.ru_maxrss,'minor_faults':r.ru_minflt,'major_faults':r.ru_majflt}
        if sys.platform.startswith('linux'):
            m.update({k:int(v) for k,v in (x.split(':') for x in Path('/proc/self/io').read_text().splitlines())})
            m.update({k:int(v.split()[0])*1024 for k,v in (x.split(':',1) for x in Path('/proc/self/status').read_text().splitlines()) if k in ('VmRSS','VmHWM','VmPeak','RssAnon','RssFile','VmSwap')})
        return m
    D,S,Q=C.c_uint32,C.c_size_t,C.c_uint64
    class Memory(C.Structure):
        _fields_=[('cb',D),('faults',D)]+[(k,S) for k in 'peakWorkingSet workingSet peakPagedPool pagedPool peakNonpagedPool nonpagedPool pagefile peakPagefile privateBytes'.split()]
    class IO(C.Structure):
        _fields_=[(k,Q) for k in 'readOps writeOps otherOps readTransfer writeTransfer otherTransfer'.split()]
    class System(C.Structure):
        _fields_=[('length',D),('loadPercent',D)]+[(k,Q) for k in 'totalPhys availPhys totalPageFile availPageFile totalVirtual availVirtual extended'.split()]
    kernel=C.WinDLL('kernel32',use_last_error=True)
    kernel.GetCurrentProcess.restype=C.c_void_p
    handle=C.c_void_p(kernel.GetCurrentProcess())
    mem=Memory();mem.cb=C.sizeof(mem)
    io=IO();host=System();host.length=C.sizeof(host)
    for api,args in [(kernel.K32GetProcessMemoryInfo,(handle,C.byref(mem),mem.cb)),
                     (kernel.GetProcessIoCounters,(handle,C.byref(io))),
                     (kernel.GlobalMemoryStatusEx,(C.byref(host),))]:
        if not api(*args):raise C.WinError(C.get_last_error())
    return {k:getattr(obj,k) for obj in (mem,io,host) for k,_ in obj._fields_}
def write(path,data):
    temp=path.with_suffix('.tmp')
    with temp.open('wb') as f:
        f.write(json.dumps(data,indent=2).encode());f.flush();os.fsync(f.fileno())
    os.replace(temp,path)
def run():
    require(sys.version_info>=(3,10),'Python 3.10+ required')
    verify()
    for key in ('FCR012_DIR','FCR008_DIR','FCR_DEPS'):os.environ.pop(key,None)
    sys.path.insert(0,str(BASE/'BCE-FCR014'))
    import pilot,corpus,import_corpus
    p=pilot.p
    # Windows flushing needs a writable handle on staged private files.
    if os.name=='nt':
        def flush(path):
            with open(path,'r+b') as f:os.fsync(f.fileno())
        p.fsync=flush
    p.identity=pilot.recover_identity
    home=Path(os.environ.get('LOCALAPPDATA') or Path.home())/'BCE-FCR015'
    home.mkdir(parents=True,exist_ok=True)
    report=home/'REPORT_SHARE.json'
    print('Report:',report,flush=True)
    with p.lock(home/'pilot'):
        out=dict(system=platform.system(),release=platform.release(),arch=platform.machine(),
                 python=platform.python_version(),sqlite=sqlite3.sqlite_version,cpu_threads=os.cpu_count(),
                 manifest=sha((ROOT/'manifest.json').read_bytes()),status='RUNNING',phases=[])
        write(report,out)
        def phase(name,fn):
            out['current']=name;write(report,out)
            pre=metrics();t=time.perf_counter_ns();cpu=time.process_time_ns()
            value=fn()
            elapsed=time.perf_counter_ns()-t;used=time.process_time_ns()-cpu
            out['phases'].append(dict(name=name,wall_ns=elapsed,cpu_ns=used,before=pre,after=metrics(),
                free_disk=shutil.disk_usage(home).free,files={x.name:x.stat().st_size for x in home.iterdir() if x.is_file() and x.name.startswith(('memory.db','backup.zip'))}))
            print('OK',name,flush=True)
            return value
        try:
            path=home/'memory.db';archive=home/'backup.zip'
            rows=phase('load',lambda:corpus.read(BASE/'BCE-FCR014/corpus.jsonl')[1])
            names=[r['module'] for r in rows]
            def inspect(dbpath):
                require(pilot.recover_identity(dbpath,True)=='unified','mode')
                db=pilot.open_existing(dbpath,'unified',8192)
                try:
                    inv=db.inventory()
                    require(inv['graph_nodes']==317 and inv['graph_edges']==1395 and inv['fact_history_rows']==1887,'inventory')
                    ans=p.explain(db,['asyncio'],'import:collections')
                    witness=next(e for e in ans['evidence'] if e['node']=='asyncio.base_events')
                    require(ans['status']=='supported' and len(ans['evidence'])==32 and witness['path']==['asyncio','asyncio.base_events'],'witness')
                    require(p.explain(db,['asyncio'],'import:__absent__')['status']=='unknown','unknown')
                    out['evidence']=witness
                finally:db.close()
            def restore():
                target=home/'candidate.db'
                if target.exists():os.replace(target,home/('unused-'+str(time.time_ns())+'.db'))
                p.restore_snapshot(target,archive);inspect(target)
                if any(Path(str(path)+s).exists() for s in ('','-journal','-wal','-shm')):
                    old=home/('quarantine-'+str(time.time_ns()));old.mkdir()
                    for suffix in ('-journal','-wal','-shm',''):
                        x=Path(str(path)+suffix)
                        if x.exists():os.replace(x,old/x.name)
                os.replace(target,path)
            if path.exists():
                try:phase('reopen',lambda:inspect(path))
                except (ValueError,sqlite3.DatabaseError,StopIteration,KeyError) as err:
                    if isinstance(err,sqlite3.OperationalError):raise
                    if not archive.exists():raise
                    phase('recover',restore)
            elif archive.exists():phase('recover',restore)
            else:
                def ingest(part,first):
                    packet=import_corpus.packet(part,names,first)
                    return pilot.atomic_mutation(fresh,'unified',8192,packet=packet)
                with tempfile.TemporaryDirectory(dir=home) as tmp:
                    fresh=Path(tmp)/'memory.db'
                    phase('create',lambda:ingest(rows[:200],True))
                    out['learn_metrics']=phase('learn',lambda:ingest(rows[200:],False))['metrics']
                    inspect(fresh)
                    os.replace(fresh,path)
            phase('prove',lambda:inspect(path))
            if not archive.exists():
                with tempfile.TemporaryDirectory(dir=home) as tmp:
                    freshzip=Path(tmp)/'backup.zip'
                    phase('backup',lambda:p.export_snapshot(path,freshzip))
                    os.replace(freshzip,archive)
            with tempfile.TemporaryDirectory(dir=home) as tmp:
                target=Path(tmp)/'test.db'
                phase('restore-test',lambda:p.restore_snapshot(target,archive))
                phase('verify-restored',lambda:inspect(target))
                require(p.hashfile(path)==p.hashfile(target),'backup divergence')
            out.update(status='PASS',database_sha256=p.hashfile(path))
        except Exception as e:
            out.update(status='FAIL',error=type(e).__name__, recovery_required=True)
            print('FAIL - pilot data retained; inspect REPORT_SHARE.json before recovery.',file=sys.stderr,flush=True)
            return 1
        finally:write(report,out)
        print('PASS - offline pilot')
        return 0
if __name__=='__main__':
    if sys.argv[1:]==['--build']:build()
    else:sys.exit(run())
