"""C3: durable typed knowledge revisions and bounded, optional result caching.
The canonical FCR013 graph is separate; its evidence is always read fresh.
"""
from collections import OrderedDict, Counter
from contextlib import contextmanager
import hashlib, json, sqlite3, zlib
from pathlib import Path
import carrier_spark as c

MAX_VERSIONS=1024
MAX_REFS=16
MAX_RESOLVED=64
MAX_RESULT=65536
MAX_WARM=524288
MAX_HOT=262144
EMPTY={'clues':[],'rules':[],'operators':{}}

def raw(x):return c.c1.canonical(x)
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):c.require(ok,msg)

def pack(obj):
    b=raw(obj);require(len(b)<=c.MAX_BYTES,'fragment bytes')
    z=zlib.compress(b,6)
    return ('zlib',z,sha(b),len(b)) if len(z)<len(b) else ('raw',b,sha(b),len(b))

def unpack(codec,b,digest,n,cap=c.MAX_BYTES):
    require(type(n) is int and 0<=n<=cap and len(b)<=cap,'payload limit')
    if codec=='raw':v=b
    elif codec=='zlib':
        z=zlib.decompressobj();v=z.decompress(b,n+1)
        require(z.eof and not z.unused_data and not z.unconsumed_tail,'compressed payload')
    else:raise ValueError('codec')
    require(len(v)==n and sha(v)==digest,'payload integrity')
    return json.loads(v)

def merge(parts):
    clues={};rules={};ops={}
    for f in parts:
        require(type(f) is dict and set(f)==set(EMPTY),'fragment fields')
        require(type(f['clues']) is list and type(f['rules']) is list and type(f['operators']) is dict,'fragment shape')
        for x in f['clues']:
            require(type(x) is list and len(x)==5,'clue shape')
            clues.setdefault(raw(x),x)
        for x in f['rules']:
            require(type(x) is list and len(x)==7,'rule shape')
            k=c.token(x[0]);require(k not in rules or rules[k]==x,'rule collision');rules[k]=x
        for k,x in f['operators'].items():
            c.token(k);require(k not in ops or ops[k]==x,'operator collision');ops[k]=x
        require(len(clues)<=c.MAX_CLUES and len(rules)<=c.MAX_RULES and len(ops)<=32,'merged scope cap')
    out=dict(clues=list(clues.values()),rules=list(rules.values()),operators=ops)
    require(len(raw(out))<=c.MAX_BYTES,'merged bytes')
    return out

def validate_fragment(f):
    nodes={x[0] for x in f['clues']}|{x[1] for x in f['rules']}|{a for x in f['rules'] for a in x[3]}
    sentinel='__validate__'
    while sentinel in nodes:sentinel+='x'
    ans=c.solve(dict(f,goal=sentinel,budget=c.MAX_WORK))
    require(ans['status']=='UNKNOWN','invalid fragment: '+str(ans.get('reason',ans['status'])))

class Governor:
    """Hot RAM is disposable. Warm results and cold knowledge live on disk.
    Only serialized hot bytes bounded, not Python/SQLite/process RSS."""
    def __init__(self):
        self.hot=OrderedDict();self.bytes=0;self.peak=0;self.epoch=None;self.metrics=Counter()
    def clear(self):
        self.hot.clear();self.bytes=0
    def configure(self,epoch,budget):
        require(type(budget) is int and 0<=budget<=MAX_HOT,'RAM payload budget')
        if self.epoch!=epoch:self.clear();self.epoch=epoch
        self.budget=budget
        while self.bytes>budget:self.evict()
    def evict(self):
        _,v=self.hot.popitem(last=False);self.bytes-=len(v);self.metrics['demotions']+=1
    def read(self,key,digest):
        b=self.hot.get(key)
        if b is None:return None
        if sha(b)!=digest:
            self.bytes-=len(self.hot.pop(key));self.metrics['hot_invalidations']+=1;return None
        self.hot.move_to_end(key);self.metrics['hot_hits']+=1
        return json.loads(b)
    def admit(self,key,b,hits):
        # Admission from observed recurrence, not predicted future accesses.
        if hits<2 or len(b)>self.budget or not self.budget:return
        if key in self.hot:return
        while self.bytes+len(b)>self.budget:self.evict()
        self.hot[key]=b;self.bytes+=len(b);self.peak=max(self.peak,self.bytes);self.metrics['promotions']+=1

SCHEMA="""
create table if not exists c3_meta(id integer primary key check(id=1),epoch integer not null,format text not null);
insert or ignore into c3_meta values(1,0,'C3-1');
create table if not exists c3_version(name text,rev integer,codec text,body blob,digest text,n integer,deps text,primary key(name,rev));
create table if not exists c3_head(name text primary key,rev integer,active integer check(active in (0,1)));
create table if not exists c3_warm(key text primary key,body blob,digest text,n integer,hits integer,last integer);
"""

class Store:
    def __init__(self,path,governor=None):
        self.path=Path(path);self.g=governor or Governor();self.m=Counter()
        self.db=sqlite3.connect(path,timeout=5,isolation_level=None)
        self.db.execute('pragma synchronous=FULL')
        self.db.execute('pragma cache_size=-64')
        self.db.execute('pragma mmap_size=0')
        self.db.executescript(SCHEMA)
        require(self.db.execute('select format from c3_meta').fetchone()[0]=='C3-1','format')
    def close(self):self.db.close()
    @contextmanager
    def txn(self):
        self.db.execute('begin immediate')
        try:yield;self.db.commit()
        except BaseException:self.db.rollback();self.g.clear();raise
    def epoch(self):return self.db.execute('select epoch from c3_meta').fetchone()[0]
    def change(self):
        # Conservative revision-wide invalidation, no stale cached result.
        self.db.execute('update c3_meta set epoch=epoch+1')
        self.db.execute('delete from c3_warm');self.g.clear()
    def head(self,name):
        return self.db.execute('select rev,active from c3_head where name=?',(name,)).fetchone()
    def resolve(self,refs):
        require(type(refs) is list and len(refs)<=MAX_REFS,'reference cap')
        combined=EMPTY;identities={};stack=set()
        def visit(name,pin=None):
            nonlocal combined
            c.token(name)
            require(name not in stack,'dependency cycle')
            row=self.head(name)
            require(row is not None and row[1]==1,'missing or inhibited: '+name)
            rev=row[0]
            require(pin is None or pin==rev,'stale dependency: '+name)
            if name in identities:return
            require(len(identities)+len(stack)<MAX_RESOLVED and len(stack)<MAX_REFS,'dependency scope cap')
            stack.add(name)
            codec,b,digest,n,deps=self.db.execute('select codec,body,digest,n,deps from c3_version where name=? and rev=?',(name,rev)).fetchone()
            for dep,v in json.loads(deps):visit(dep,v)
            f=unpack(codec,b,digest,n)
            self.m['cold_reads']+=1;self.m['cold_bytes']+=len(b)
            identities[name]=[rev,digest];combined=merge([combined,f]);stack.remove(name)
        for name in refs:visit(name)
        return combined,identities
    def register(self,name,revision,fragment,depends):
        c.token(name);require(type(revision) is int and 0<=revision<2**31,'revision')
        require(type(depends) is list and len(depends)<=MAX_REFS and len(set(depends))==len(depends),'dependency list')
        require(name not in depends,'self dependency')
        f=merge([fragment]);validate_fragment(f)
        with self.txn():
            old=self.head(name)
            require(old is None or revision>old[0],'non-increasing revision')
            require(self.db.execute('select count(*) from c3_version').fetchone()[0]<MAX_VERSIONS,'history capacity; no destructive eviction')
            inherited,ids=self.resolve(depends)
            require(name not in ids,'dependency cycle')
            validate_fragment(merge([inherited,f]))
            pins=[[d,ids[d][0]] for d in depends]
            codec,b,digest,n=pack(f)
            self.db.execute('insert into c3_version values(?,?,?,?,?,?,?)',(name,revision,codec,b,digest,n,json.dumps(pins)))
            self.db.execute('insert or replace into c3_head values(?,?,1)',(name,revision))
            self.change()
        return dict(status='OK',name=name,revision=revision,codec=codec,stored_bytes=len(b),raw_bytes=n,dependencies=pins)
    def consolidate(self,name,revision,refs):
        # Alias the exact union, rather than duplicate facts or promote new truth.
        require(bool(refs),'empty consolidation')
        return self.register(name,revision,EMPTY,refs)
    def mask(self,name,revision,active):
        c.token(name);require(type(revision) is int and type(active) is bool,'mask fields')
        with self.txn():
            old=self.head(name);require(old is not None and old[0]==revision,'stale mask revision')
            if old[1]!=int(active):
                self.db.execute('update c3_head set active=? where name=?',(int(active),name));self.change()
        return dict(status='OK',name=name,revision=revision,active=active)
    def stats(self):
        return dict(epoch=self.epoch(),versions=self.db.execute('select count(*) from c3_version').fetchone()[0],
                    active=self.db.execute('select count(*) from c3_head where active=1').fetchone()[0],
                    stored_bytes=self.db.execute('select coalesce(sum(length(body)),0) from c3_version').fetchone()[0],
                    warm_bytes=self.db.execute('select coalesce(sum(n),0) from c3_warm').fetchone()[0],
                    hot_bytes=self.g.bytes,hot_peak=self.g.peak,metrics=dict(self.m+self.g.metrics))
    def execute(self,packet,solver=c.solve,mode='adaptive',ram_budget=32768,cacheable=True):
        require(mode in ('adaptive','disk','direct'),'cache mode')
        require(type(packet) is dict,'goal packet')
        local=dict(packet);refs=local.pop('refs',[])
        require(set(local)=={'goal','clues','rules','operators','budget'},'goal fields')
        try:
            with self.txn():
                self.g.configure((str(self.path.resolve()),self.epoch()),ram_budget if mode=='adaptive' else 0)
                inherited,ids=self.resolve(refs)
                merged=dict(merge([inherited,{k:local[k] for k in EMPTY}]),goal=local['goal'],budget=local['budget'])
                # Executable cache version is tied to trusted source files, including C1/C2.
                version=ENGINE_VERSION
                key=sha(raw([version,self.epoch(),ids,merged]))
                cacheable=cacheable and mode!='direct'
                tier='direct';out=None
                if cacheable:
                    meta=self.db.execute('select digest,n,hits from c3_warm where key=?',(key,)).fetchone()
                    if meta:
                        digest,n,hits=meta
                        require(0<=n<=MAX_RESULT,'warm payload cap')
                        if mode=='adaptive':out=self.g.read(key,digest)
                        if out is not None:tier='hot'
                        else:
                            b=self.db.execute('select body from c3_warm where key=?',(key,)).fetchone()[0]
                            require(len(b)==n and sha(b)==digest,'warm integrity')
                            out=json.loads(b);tier='warm';self.m['warm_reads']+=1;self.m['warm_read_bytes']+=n
                            if mode=='adaptive':self.g.admit(key,b,hits+1)
                        # Avoid an unbounded counter; access age from monotonic store-local sequence.
                        self.db.execute('update c3_warm set hits=min(hits+1,255),last=(select coalesce(max(last),0)+1 from c3_warm) where key=?',(key,))
                if out is None:
                    self.m['executions']+=1;out=solver(merged)
                    if cacheable and out.get('status')=='OK':
                        b=raw(out)
                        if len(b)<=MAX_RESULT:
                            while self.db.execute('select coalesce(sum(n),0) from c3_warm').fetchone()[0]+len(b)>MAX_WARM or self.db.execute('select count(*) from c3_warm').fetchone()[0]>=128:
                                victim=self.db.execute('select key from c3_warm order by last,key limit 1').fetchone()[0]
                                self.db.execute('delete from c3_warm where key=?',(victim,))
                                if victim in self.g.hot:self.g.bytes-=len(self.g.hot.pop(victim))
                            self.db.execute('insert into c3_warm values(?,?,?,?,1,(select coalesce(max(last),0)+1 from c3_warm))',(key,b,sha(b),len(b)))
                return dict(out,c3=dict(tier=tier,dependencies=ids,epoch=self.epoch(),**self.stats_without_epoch()))
        except (ValueError,TypeError,KeyError,IndexError,sqlite3.Error) as e:
            return dict(schema='BCE-C3',status='HOLD',reason=str(e))
    def stats_without_epoch(self):
        return {k:v for k,v in self.stats().items() if k!='epoch'}

def engine_version():
    import sys
    modules=('carrier_spark','cognitive_ops','cer_foundation','grammar','codec','env6','common','adaptive_memory')
    # Source candidate only. Frozen candidates require a separate package gate.
    paths=[Path(__file__) if n=='adaptive_memory' else Path(sys.modules[n].__file__) for n in modules]
    return sha(raw([sys.version]+[sha(p.read_bytes()) for p in paths]))

ENGINE_VERSION=engine_version()
