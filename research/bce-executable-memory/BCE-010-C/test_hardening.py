"""BCE-010 author-run fixture tests. No production data. Windows path is tested
only when run on Windows. Inject actual process exit immediately after commit.
"""
import hashlib,json,os,sqlite3,subprocess,sys,tempfile,time,urllib.request,urllib.error
from pathlib import Path
from contextlib import closing
from collections import Counter
from gateway import exclusive,opened,operation,verified_file
from envelope import run
from runtime import Runtime
from core import digest,canon
S={'edge':['obj','obj'],'reach':['obj','obj']}
HERE=Path(__file__).resolve().parent

def child():
    path,mode=sys.argv[2:4]
    if mode=='writer':
        marker=Path(sys.argv[5]);deadline=time.monotonic()+10
        while not marker.exists():
            if time.monotonic()>deadline:sys.exit(90)
            time.sleep(.01)
        results=[operation(path,S,'fact',['edge',sys.argv[4],str(i)],timeout=10) for i in range(6)]
        print(json.dumps(results));return
    if mode=='hold':
        with exclusive(path):print('locked',flush=True);time.sleep(30)
    if mode=='precommit':
        with exclusive(path):
            c=sqlite3.connect(path);c.execute('BEGIN IMMEDIATE');c.execute('UPDATE cell SET active=0');os._exit(17)
    if mode in ('postcommit','postrevoke'):
        with opened(path,S) as e:
            # Core calls idx.change only after the transaction context committed.
            e.idx.change=lambda *a,**k:os._exit(23)
            if mode=='postcommit':e.fact('edge','crash','committed')
            else:e.revoke(sys.argv[4])
    sys.exit(91)

def main():
    checks=Counter();evidence={};check=lambda n,v:(checks.update([n]) if v else (_ for _ in ()).throw(AssertionError(n)))
    def proc(path,mode,*args,**kw):return subprocess.Popen([sys.executable,'-B',str(HERE/'test_hardening.py'),'child',str(path),mode,*map(str,args)],**kw)
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'fixture.db';e=Runtime(p,S);e.fact('edge','a','b');rid=e.fact('edge','b','c');e.rule(['reach','?a','?b'],[['edge','?a','?b']]);e.rule(['reach','?a','?c'],[['reach','?a','?b'],['edge','?b','?c']]);e.close()
        q=lambda a,b:operation(p,S,'query',[['reach',a,b]])
        check('baseline',q('a','c')['status']=='OK');marker=Path(tmp)/'go'
        children=[proc(p,'writer','w'+str(i),marker,stdout=subprocess.PIPE,text=True) for i in range(4)];marker.touch()
        try:
            for i,ch in enumerate(children):
                data,_=ch.communicate(timeout=25);check('concurrent_exit',ch.returncode==0)
                for r in json.loads(data):check('concurrent_ack',r['status']=='OK')
                for j in range(6):check('concurrent_persisted',q('w'+str(i),str(j))['status']=='OK')
        finally:
            for ch in children:
                if ch.poll() is None:ch.kill();ch.wait()
        # Lock contention must return HOLD, not start a parallel authoritative operation.
        ch=proc(p,'hold',stdout=subprocess.PIPE,text=True)
        try:
            check('lock_ready',ch.stdout.readline().strip()=='locked');check('lock_contention_hold',operation(p,S,'query',[['reach','a','c']],timeout=.05)['status']=='HOLD')
        finally:ch.kill();ch.wait();ch.stdout.close()
        check('lock_released_after_kill',q('a','c')['status']=='OK')
        for mode,code in [('precommit',17),('postcommit',23)]:
            ch=proc(p,mode);ch.wait(timeout=10);check(mode+'_exit',ch.returncode==code)
            check(mode+'_old_proof',q('a','c')['status']=='OK')
        check('committed_fact_recovers',q('crash','committed')['status']=='OK')
        committed=digest({'kind':'fact','atom':['edge','crash','committed']})
        c=operation(p,S,'inspect',[committed]);check('committed_address',c['status']=='OK')
        again=operation(p,S,'fact',['edge','crash','committed']);check('idempotent_add',again['value']==committed)
        check('address_stable',operation(p,S,'inspect',[committed])['value']['address']==c['value']['address'])
        ch=proc(p,'postrevoke',rid);ch.wait(timeout=10);check('postrevoke_exit',ch.returncode==23);check('revocation_recovers',q('a','c')['status']=='UNKNOWN');check('independent_survives',q('a','b')['status']=='OK')
        with closing(sqlite3.connect(p)) as c:check('db_quick_check',c.execute('PRAGMA quick_check').fetchall()==[('ok',)])
        before=hashlib.sha256(p.read_bytes()).hexdigest();check('external_digest_matches',verified_file(p,before))
        payload={'path':str(p),'schema':S,'goal':['reach','a','b']}
        good=run(payload);check('bounded_real_packet',good['status']=='OK' and good['packet']['run']['matches']==[['reach','a','b']]);check('bounded_actual_events',any(x['event']=='spark' for x in good['packet']['run']['events']));check('bounded_source_unchanged',verified_file(p,before));check('observed_limits',bool(good.get('limits')))
        for mode,kw in [('probe_output',{'output':1024}),('probe_wall',{'wall':.15}),('probe_memory',{}),('probe_cpu',{'cpu':1,'wall':15})]:
            v=run({'mode':mode},**kw);evidence[mode]=v;print(mode,json.dumps(v),file=sys.stderr,flush=True);check(mode,v['status']=='HOLD' and 'packet' not in v)
        check('cpu_exit_not_wall',evidence['probe_cpu']['reason'] in ('worker exit','cpu budget'))
        if sys.platform=='win32':check('cpu_job_accounting',0.9<=evidence['probe_cpu'].get('job_user_cpu_s',0)<=1.5 and evidence['probe_cpu'].get('job_active_processes')==0)
        check('memory_denial',evidence['probe_memory']['reason'] in ('MemoryError','worker exit'))
        if sys.platform=='linux':
            v=run({'mode':'probe_file'},file_limit=65536,output=4096);evidence['probe_file']=v;check('linux_file_limit',v['status']=='HOLD' and v['reason']=='EFBIG')
        limited=run({**payload,'budget':1});check('low_work_hold',limited['status']=='HOLD' and not limited.get('packet',{}).get('run',{}).get('matches'))
        capped=run(payload,output=1024);check('real_packet_output_hold',capped['status']=='HOLD' and 'packet' not in capped);check('cap_source_unchanged',verified_file(p,before))
        # Tamper fixture, not a real user database: valid JSON but stale content identity.
        with closing(sqlite3.connect(p)) as c:
            c.execute('UPDATE cell SET body=? WHERE id=?',(canon({'kind':'fact','atom':['edge','a','evil']}),committed));c.commit()
        check('tamper_external_digest',not verified_file(p,before));check('tamper_identity_hold',q('a','b')['status']=='HOLD');check('tamper_worker_hold',run(payload)['status']=='HOLD')
        # Explicit lifetime test: retain the constructor exception/traceback
        # while attempting a fresh rename/delete. Windows refuses open DBs.
        from gateway import SafeRuntime
        from core import Hold
        retained=None
        try:SafeRuntime(p,S)
        except Hold as exc:retained=exc
        check('constructor_failure_retained',retained is not None)
        if retained:
            frames=retained.__traceback__;failed=None
            while frames:
                obj=frames.tb_frame.f_locals.get('self')
                if isinstance(obj,SafeRuntime):failed=obj
                frames=frames.tb_next
            check('constructor_object_found',failed is not None)
            try:failed.db.execute('SELECT 1');closed=False
            except sqlite3.ProgrammingError:closed=True
            check('constructor_handle_closed',closed)
        renamed=p.with_suffix('.renamed');p.rename(renamed);renamed.unlink()
        check('tampered_db_rename_delete',not p.exists() and not renamed.exists())
        check('missing_db_hold',operation(Path(tmp)/'absent.db',S,'query',[['reach','a','b']])['status']=='HOLD')
        empty=Path(tmp)/'empty.db';empty.touch();check('empty_store_hold',operation(empty,S,'query',[['reach','a','b']])['status']=='HOLD' and empty.stat().st_size==0)
        evidence['observed_limits']=good['limits'];evidence['worker_elapsed_ms']=good['elapsed_ms']
    print(json.dumps({'platform':sys.platform,'python':sys.version.split()[0],'checks':dict(checks),'total':sum(checks.values()),'evidence':evidence},indent=2))
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='child':child()
    else:main()
