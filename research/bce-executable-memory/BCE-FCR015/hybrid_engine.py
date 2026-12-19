"""C19 experimental hybrid: typed finite capabilities and exact neural observations.
No semantic truth admission. SQLite is local trusted storage, not a signed authority.
"""
import contextlib, hashlib, json, os, sqlite3, sys, platform, secrets, tempfile, stat
from pathlib import Path
import progressive_compiler as pc
import brain_container as bc
import adaptive_decoder as ad
import registry_validation as rv
import hybrid_cost as hc

FINITE_SOURCE=rv.FINITE_SOURCE
FINITE_PROGRAM=rv.FINITE_PROGRAM
FINITE_EVIDENCE=rv.FINITE_EVIDENCE
MAX_PAYLOAD=65536
def require(ok,msg):
    if not ok:raise ValueError(msg)
def raw(obj):
    b=pc.canonical(obj);require(len(b)<=MAX_PAYLOAD,'registry payload bound');return b
def sha(b):return hashlib.sha256(b).hexdigest()
def decode(b,h):
    require(type(b) is bytes and len(b)<=MAX_PAYLOAD and sha(b)==h,'registry evidence checksum')
    o=json.loads(b);require(raw(o)==b,'registry canonical encoding');return o
def runtime():
    # Bind observations to code and numerical environment; frozen delivery requires new qualification.
    import numpy as np
    require(not getattr(sys,'frozen',False),'C19 frozen runtime not qualified')
    names=('hybrid_engine.py','registry_validation.py','hybrid_cost.py','model_inventory.py','model_plan.py','conversion_contracts.py','resource_plan.py','studio_product.py','progressive_compiler.py','adaptive_decoder.py','neural_generation.py','llama_decoder.py','brain_container.py','brain_session.py','gguf_inspector.py','nli_operator.py')
    blas_config=sha(raw(np.show_config(mode='dicts')))
    return sha(raw([sys.version,np.__version__,blas_config,'CPU_GREEDY_LOWEST_ID_TIE',sys.platform,platform.machine(),platform.node(),platform.processor(),[os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NPY_DISABLE_CPU_FEATURES','OPENBLAS_CORETYPE','OMP_DYNAMIC','MKL_DYNAMIC')],*[sha((Path(__file__).parent/n).read_bytes()) for n in names]]))
def outcome(route,**kw):return dict(route=route,truth=None,**kw)
def observation(result):
    return rv.observation(result) if type(result) is dict else None

def regular(path):
    info=path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and not getattr(info,'st_file_attributes',0)&0x400,'registry file identity')

def instance(path):
    # Local per-install identity deliberately excluded from backup. Even a
    # same-host restore is fresh, never eligible for old exact reuse.
    path=Path(str(path)+'.identity')
    if not os.path.lexists(path):
        fd,tmp=tempfile.mkstemp(prefix='.c19-identity-',dir=path.parent)
        try:
            with os.fdopen(fd,'wb') as f:
                f.write(secrets.token_hex(32).encode());bc.sync(f)
            try:os.link(tmp,path)
            except FileExistsError:pass
        finally:os.unlink(tmp)
        bc.sync_dir(path.parent)
    regular(path)
    with bc.opened(path) as f:
        token=f.read(65)
    require(len(token)==64 and rv.is_sha(token.decode('ascii')),'registry instance identity')
    return token.decode('ascii')

@hc.timed('brain_integrity')
def verify_brain(path,expected,session=None):
    if session is not None:session.verify(path,expected,session.scope)
    else:
        with bc.BrainReader(path,expected):pass
def direct_text(path,expected,prompt,limit,budget,*,cancel=None,on_token=None,admission=None,session=None):
    result=ad.generate(path,expected,prompt,limit,budget=budget,cancel=cancel,on_token=on_token,admission=admission,session=session)
    fields=('status','scope','strategy','prompt_ids','selected_ids','generated_ids','text','stop_reason','context_length','kv_positions')
    return {k:result[k] for k in fields+tuple(k for k in ('unemitted_byte_count','terminal_selection_count') if k in result)}
class Registry:
    @hc.timed('registry_open','registry_opens')
    def __init__(self,path):
        path=Path(path)
        # Reject linked files and unexpected sidecars at both entry points.
        for candidate in (path,Path(str(path)+'-journal'),Path(str(path)+'-wal'),Path(str(path)+'-shm')):
            if os.path.lexists(candidate):regular(candidate)
        existing=os.path.lexists(path)
        if existing:require(path.stat().st_size<=rv.MAX_BYTES,'registry byte cap')
        code=runtime()
        self.db=sqlite3.connect(path.resolve().as_uri()+'?mode='+('rw' if existing else 'rwc'),uri=True,timeout=2,isolation_level=None)
        self.db.row_factory=sqlite3.Row
        try:
            self.db.execute('PRAGMA trusted_schema=OFF')
            if not existing:
                self.db.executescript("""
                CREATE TABLE IF NOT EXISTS c19_version(id INTEGER PRIMARY KEY,kind TEXT NOT NULL,source TEXT NOT NULL,stamp TEXT NOT NULL,program BLOB,program_sha TEXT,valid INTEGER NOT NULL, UNIQUE(kind,source,stamp));
                CREATE TABLE IF NOT EXISTS c19_head(kind TEXT PRIMARY KEY,revision INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS c19_entry(rev INTEGER NOT NULL,key TEXT NOT NULL,input BLOB NOT NULL,body BLOB NOT NULL,sha TEXT NOT NULL,count INTEGER NOT NULL,state TEXT NOT NULL,conflict BLOB,conflict_sha TEXT,PRIMARY KEY(rev,key));
                CREATE TABLE IF NOT EXISTS c19_event(id INTEGER PRIMARY KEY,revision INTEGER NOT NULL,action TEXT NOT NULL,key TEXT);
                """)
            # If no identity exists, validate before creating any sidecar.
            if existing and not os.path.lexists(Path(str(path)+'.identity')):
                with self.tx():rv.validate(self.db)
            self.stamp=sha(raw([code,str(path.resolve()),instance(path)]))
            with self.tx():rv.validate(self.db,self.stamp)
            self.db.execute('PRAGMA journal_mode=DELETE');self.db.execute('PRAGMA synchronous=FULL')
            self.db.execute('PRAGMA cache_size=-64');self.db.execute('PRAGMA mmap_size=0')
            self.page_size=self.db.execute('PRAGMA page_size').fetchone()[0]
            self.page_cap=min(2048,rv.MAX_BYTES//self.page_size)
            require(self.db.execute('PRAGMA max_page_count='+str(self.page_cap)).fetchone()[0]==self.page_cap,'registry page budget')
        except BaseException:self.db.close();raise
    def __enter__(self):return self
    def __exit__(self,*args):self.db.close()
    @contextlib.contextmanager
    def tx(self):
        with hc.phase('registry_transaction'):
            self.db.execute('BEGIN IMMEDIATE')
            self._event_writes=0
            try:
                yield
                if self._event_writes:
                    with hc.phase('journal_commit'):self.db.execute('COMMIT')
                else:self.db.execute('COMMIT')
                hc.count('journal_committed_events',self._event_writes)
            except BaseException:
                if self.db.in_transaction:self.db.execute('ROLLBACK')
                raise
            finally:self._event_writes=0
    def normal_capacity(self):
        # Reserve one event for each possible live revision, plus ample
        # SQLite pages for bounded invalidation metadata and journal work.
        require(self.db.execute('select count(*) from c19_event').fetchone()[0]<rv.MAX_EVENTS-rv.MAX_VERSIONS,'registry recovery event reserve')
        used=self.db.execute('pragma page_count').fetchone()[0]-self.db.execute('pragma freelist_count').fetchone()[0]
        require((self.page_cap-used)*self.page_size>=512*1024,'registry recovery page reserve')
    @hc.timed('journal_append','journal_append_attempts')
    def log(self,rev,action,key=None):
        require(self.db.execute('select count(*) from c19_event').fetchone()[0]<rv.MAX_EVENTS,'event budget exhausted')
        event=self.db.execute('insert into c19_event(revision,action,key) values(?,?,?)',(rev,action,key)).lastrowid
        if self.db.in_transaction:self._event_writes+=1
        else:hc.count('journal_committed_events')
        return event
    @hc.timed('registry_selection','selection_checks')
    def head(self,kind,expected):
        # Exhausted evidence budget is a fail-closed gate, not permission to reuse silently.
        self.normal_capacity()
        return self.db.execute("""select v.*, (select max(e.id) from c19_event e join c19_version ev on ev.id=e.revision where ev.kind=v.kind and e.action in ('ACTIVATE','ROLLBACK','INVALIDATE','FINITE_CONFLICT')) as generation from c19_version v join c19_head h on h.revision=v.id where h.kind=? and v.kind=? and v.source=? and v.stamp=? and v.valid=1 and exists (select 1 from c19_event e where e.revision=v.id and e.action in ('ACTIVATE','ROLLBACK'))""",(kind,kind,expected,self.stamp)).fetchone()
    def same(self,kind,expected,rev,generation):
        h=self.head(kind,expected);return h is not None and h['id']==rev and h['generation']==generation
    @hc.operation('C19_ACTIVATION',lambda self,kind,*a,**kw: 'FINITE' if kind=='finite' else 'TEXT')
    def activate(self,kind,path,expected,program=None,program_sha=None,*,session=None):
        require(kind in ('finite','text') and pc.sha(expected),'kind/source SHA')
        body=None
        if kind=='finite':
            with hc.phase('brain_integrity'):pc.validate_source(pc.load(path,expected))
            if program is not None:
                require(expected==FINITE_SOURCE and program_sha==FINITE_PROGRAM,'C18 qualification not admitted')
                with hc.phase('brain_integrity'):a=pc.validate(pc.load(program,program_sha))
                require(a['source_sha256']==expected and a['evidence_sha256']==FINITE_EVIDENCE,'C18 provenance')
                body=raw(a)
            else:require(program_sha is None,'program missing')
        else:
            require(program is None and program_sha is None,'text program unsupported')
            import model_inventory as mi
            manager=bc.BrainReader(path,expected) if session is None else session.lease(path,expected,session.scope)
            with hc.phase('brain_integrity'):
                with manager as reader:
                    _,_,decision,_,_=mi.from_brain(reader)
                    require(decision.eligible,'UNSUPPORTED_FEATURE: '+ '; '.join(decision.reasons))
        with self.tx():
            self.normal_capacity()
            v=self.db.execute('select * from c19_version where kind=? and source=? and stamp=?',(kind,expected,self.stamp)).fetchone()
            if v is None:
                require(self.db.execute('select count(*) from c19_version').fetchone()[0]<64,'revision budget')
                rev=self.db.execute('insert into c19_version(kind,source,stamp,program,program_sha,valid) values(?,?,?,?,?,1)',(kind,expected,self.stamp,body,program_sha)).lastrowid
            else:
                require(v['valid']==1 and v['program']==body and v['program_sha']==program_sha,'quarantined or changed capability; new revision required');rev=v['id']
            self.db.execute('insert or replace into c19_head values(?,?)',(kind,rev));generation=self.log(rev,'ACTIVATE')
        return dict(revision=rev,generation=generation,kind=kind,source_sha256=expected,truth=None)
    def rollback(self,kind,revision):
        with self.tx():
            self.normal_capacity()
            v=self.db.execute('select * from c19_version where id=? and kind=? and stamp=? and valid=1',(revision,kind,self.stamp)).fetchone()
            require(v is not None,'rollback revision unavailable')
            self.db.execute('insert or replace into c19_head values(?,?)',(kind,revision));generation=self.log(revision,'ROLLBACK')
        return dict(revision=revision,generation=generation,truth=None)
    def invalidate(self,kind,revision):
        with self.tx():
            require(self.db.execute('update c19_version set valid=0 where id=? and kind=? and valid=1',(revision,kind)).rowcount==1,'revision unavailable')
            self.db.execute('delete from c19_head where kind=? and revision=?',(kind,revision));generation=self.log(revision,'INVALIDATE')
        return dict(revision=revision,generation=generation,invalidated=True,truth=None)
    @hc.operation('FINITE_EXPERIMENTAL','FINITE')
    def finite(self,expected,group,x,path=None,audit=False):
        h=self.head('finite',expected)
        if h is None:return outcome('UNKNOWN',reason='no active revision')
        rev=h['id'];generation=h['generation']
        with hc.phase('brain_integrity'):
            source=pc.validate_source(pc.load(path,expected)) if path is not None else None
        if h['program'] is not None:
            require(expected==FINITE_SOURCE and h['program_sha']==FINITE_PROGRAM,'unqualified program')
            a=decode(h['program'],FINITE_PROGRAM);require(a['source_sha256']==expected and a['evidence_sha256']==FINITE_EVIDENCE,'provenance')
            with hc.phase('finite_program'):
                hc.count('finite_program_calls');candidate=pc.Program(a).predict(group,x)
            if candidate is not None:
                if audit:
                    if source is None:return outcome('UNKNOWN',reason='audit requires source')
                    with hc.phase('finite_oracle'):
                        hc.count('finite_oracle_calls');observed=pc.forward(source,group,x)
                    if observed!=candidate:
                        with self.tx():
                            if not self.same('finite',expected,rev,generation):return outcome('UNKNOWN',reason='revision changed')
                            self.db.execute('update c19_version set valid=0 where id=?',(rev,))
                            self.db.execute('delete from c19_head where kind=? and revision=?',('finite',rev))
                            generation=self.log(rev,'FINITE_CONFLICT',raw(dict(group=group,x=x,program=candidate,neural=observed)).decode())
                        return outcome('CONFLICT',revision=rev,generation=generation,reason='finite differential disagreement')
                if not self.same('finite',expected,rev,generation):return outcome('UNKNOWN',reason='revision changed')
                return outcome('COGNITIVE_C18',revision=rev,generation=generation,hypothesis=candidate,program_sha256=FINITE_PROGRAM)
        if source is not None and pc.in_scope(source['groups'],source['max_x'],group,x):
            with hc.phase('finite_oracle'):
                hc.count('finite_oracle_calls');y=pc.forward(source,group,x)
            if self.same('finite',expected,rev,generation):return outcome('NEURAL_FINITE',revision=rev,generation=generation,hypothesis=y)
        return outcome('UNKNOWN',reason='out of scope or source absent')
    @hc.operation(lambda self,expected,prompt,limit,path=None,budget=ad.DEFAULT_BUDGET,audit=False,**kw: 'C19_AUDIT_DIRECT' if audit is True and kw.get('persist',False) is True else 'C19_EXACT_OPT_IN' if kw.get('persist',False) is True else 'C19_PRIVATE_DIRECT','TEXT')
    def text(self,expected,prompt,limit,path=None,budget=ad.DEFAULT_BUDGET,audit=False,*,cancel=None,on_token=None,admission=None,session=None,expected_generation=None,persist=False):
        require(type(persist) is bool,'explicit persistence policy')
        require(pc.sha(expected) and type(prompt) is str and len(prompt)<=8192 and pc.integer(limit,1,512) and pc.integer(budget,1,128*1024**2),'request bound')
        h=self.head('text',expected)
        if h is None:return outcome('UNKNOWN',reason='no active revision')
        rev=h['id'];generation=h['generation']
        if expected_generation is not None and generation!=expected_generation:return outcome('UNKNOWN',reason='revision changed')
        inp=raw(dict(prompt=prompt,limit=limit,budget=budget));key=sha(inp)
        if path is not None:verify_brain(path,expected,session)
        if cancel is not None and cancel():
            if not self.same('text',expected,rev,generation):return outcome('UNKNOWN',reason='revision changed')
            return outcome('CANCELLED',status='CANCELLED',revision=rev,generation=generation)
        @hc.timed('registry_index','index_lookups')
        def entry():
            e=self.db.execute('select * from c19_entry where rev=? and key=?',(rev,key)).fetchone()
            hc.count('index_row_hits' if e is not None else 'index_row_misses')
            if e is not None:
                require(e['input']==inp and e['state'] in ('PENDING','VERIFIED','REFUSED','CONFLICT'),'registry key/state')
                result=decode(e['body'],e['sha'])
                kind=observation(result)
                if e['state']=='CONFLICT':
                    contrary=decode(e['conflict'],e['conflict_sha'])
                    require(kind is not None and observation(contrary) is not None and contrary!=result,'registry contradiction')
                    require(e['count'] in ((1,2) if kind=='SUCCESS' else (1,)),'registry conflict count')
                else:
                    require(e['conflict'] is None and e['conflict_sha'] is None,'unexpected registry contradiction')
                    require((e['state']=='PENDING' and e['count']==1 and kind=='SUCCESS') or
                            (e['state']=='VERIFIED' and e['count']==2 and kind=='SUCCESS') or
                            (e['state']=='REFUSED' and e['count']==1 and kind=='REFUSAL'),'registry observation count/state')
                return e,result
            return None,None
        with self.tx():
            if not self.same('text',expected,rev,generation):return outcome('UNKNOWN',reason='revision changed')
            if cancel is not None and cancel():return outcome('CANCELLED',status='CANCELLED',revision=rev,generation=generation)
            e,result=entry() if persist else (None,None)
            if e is not None and e['state']=='CONFLICT':return outcome('CONFLICT',revision=rev,generation=generation,key=key)
            if e is not None and e['state']=='VERIFIED' and not audit:
                if path is not None:hc.count('neural_calls_avoided')
                return outcome('EXACT_NEURAL_REUSE',revision=rev,generation=generation,key=key,result=result,observation_state='VERIFIED',provisional=False,persisted=True)
            if persist and not audit:hc.count('exact_misses')
        if path is None:return outcome('UNKNOWN',reason='exact qualified observation or source required')
        if persist:self.normal_capacity()
        extra={}
        if cancel is not None:extra['cancel']=cancel
        # Direct source previews are provisional; Studio C19 does not stream them.
        if on_token is not None:
            def preview(event):
                if self.same('text',expected,rev,generation):on_token(dict(event,provisional=True))
            extra['on_token']=preview
        if admission is not None:extra['admission']=admission
        if session is not None:extra['session']=session
        with hc.phase('neural_text'):
            hc.count('neural_text_calls');result=direct_text(path,expected,prompt,limit,budget,**extra)
        if result['stop_reason']=='CANCELLED':
            if not self.same('text',expected,rev,generation):return outcome('UNKNOWN',reason='revision changed')
            return outcome('NEURAL_C17',status='CANCELLED',revision=rev,generation=generation,key=key,result=result,provisional=True)
        kind=observation(result)
        with self.tx():
            if not self.same('text',expected,rev,generation):return outcome('UNKNOWN',reason='revision changed')
            if cancel is not None and cancel():return outcome('CANCELLED',status='CANCELLED',revision=rev,generation=generation)
            if not persist:
                if kind is None:return outcome('UNKNOWN',reason='non-observational outcome')
                return outcome('NEURAL_C17',revision=rev,generation=generation,result=result,provisional=True,persisted=False)
            self.normal_capacity()
            e,old=entry()
            if e is not None and e['state']=='CONFLICT':return outcome('CONFLICT',revision=rev,generation=generation,key=key)
            if kind is None:
                return outcome('UNKNOWN',revision=rev,generation=generation,key=key,reason='non-observational outcome')
            body=raw(result)
            if e is None:
                require(self.db.execute('select count(*) from c19_entry').fetchone()[0]<1024,'entry budget exhausted')
                state='PENDING' if kind=='SUCCESS' else 'REFUSED'
                self.db.execute('insert into c19_entry values(?,?,?,?,?,1,?,NULL,NULL)',(rev,key,inp,body,sha(body),state))
                self.log(rev,'OBSERVE' if kind=='SUCCESS' else 'OBSERVE_REFUSAL',key)
            elif old!=result:
                # Preserve both original and contrary evidence in the same commit.
                self.db.execute("update c19_entry set state='CONFLICT',conflict=?,conflict_sha=? where rev=? and key=?",(body,sha(body),rev,key));self.log(rev,'CONFLICT',key)
                return outcome('CONFLICT',revision=rev,generation=generation,key=key)
            elif e['state']=='PENDING':
                self.db.execute("update c19_entry set state='VERIFIED',count=2 where rev=? and key=?",(rev,key));self.log(rev,'VERIFY_EXACT',key)
                state='VERIFIED'
            else:
                state=e['state']
        return outcome('NEURAL_C17',revision=rev,generation=generation,key=key,result=result,
                       observation_state=state,provisional=state!='VERIFIED',persisted=True)
    def status(self):
        return dict(revisions=[dict(x) for x in self.db.execute('select id,kind,source,stamp,program_sha,valid from c19_version order by id')],heads=[dict(x) for x in self.db.execute("""select h.*, (select max(e.id) from c19_event e join c19_version v on v.id=e.revision where v.kind=h.kind and e.action in ('ACTIVATE','ROLLBACK','INVALIDATE','FINITE_CONFLICT')) as generation from c19_head h""")],entries=[dict(x) for x in self.db.execute('select state,count(*) as total from c19_entry group by state')],events=self.db.execute('select count(*) from c19_event').fetchone()[0],truth=None)
