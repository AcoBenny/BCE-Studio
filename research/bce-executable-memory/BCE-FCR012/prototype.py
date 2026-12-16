"""BCE FCR012: runnable source->grammar->evidence->query->durable restart lab.
CLI JSON-lines. Standard library plus pinned FCR006/FCR008 source modules."""
import argparse,array,bisect,collections,hashlib,json,os,pathlib,sqlite3,sys,time
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(pathlib.Path(os.environ.get('FCR008_DIR',ROOT.parent/'BCE-FCR008'))))
import experiment as f
import lift6
MAX_NODES=100000;MAX_PACKET=4*1024*1024
def valid(ok,msg):
    if not ok:raise ValueError(msg)
def nodeid(x):valid(type(x) is int and 0<=x<MAX_NODES,'node id');return x
def token(x):valid(type(x) is str and 0<len(x)<=128,'token');return x
def rev(x):valid(type(x) is int and 0<=x<2**31,'revision');return x
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
SCHEMA="""
create table if not exists meta(k text primary key,v blob not null);
create table if not exists nodes(id integer primary key);
create table if not exists edges(a integer references nodes(id),b integer references nodes(id),primary key(a,b));
create table if not exists facts(node integer references nodes(id),source text,fact text,rev integer,sign integer check(sign in (-1,1)),primary key(node,source,fact,rev,sign));
create index if not exists fact_lookup on facts(fact,node,source,rev);
create table if not exists pending(k integer primary key,n integer not null,c integer not null);
create table if not exists machines(node integer references nodes(id),rev integer,n integer unique,source_hash text,proof text,source blob,code blob,additions blob,primary key(node,rev));
create table if not exists hypotheses(scope text,version integer,geometry blob,state text,evidence_hash text,evidence blob,counterexamples blob,primary key(scope,version));
create table if not exists events(seq integer primary key,kind text,body_hash text,body blob);
"""
LATEST="not exists(select 1 from facts newer where newer.node=x.node and newer.source=x.source and newer.fact=x.fact and newer.rev>x.rev)"
class Prototype:
    def __init__(self,path,mode='unified',budget=2048):
        valid(mode in ('unified','classic'),'mode');valid(type(budget) is int and 0<=budget<=1048576,'budget')
        self.path=pathlib.Path(path);self.mode=mode;self.arm='recursive' if mode=='unified' else 'canonical';self.budget=budget
        self.m=collections.Counter();self.cache=None;self.last=None
        t=time.perf_counter_ns();self.db=sqlite3.connect(path)
        self.db.execute('pragma foreign_keys=ON');self.db.execute('pragma journal_mode=DELETE');self.db.execute('pragma synchronous=FULL');self.db.execute('pragma cache_size=-64')
        self.db.executescript(SCHEMA)
        with self.db:
            for k,v in [('n',b'0'),('library',b''),('topology',b'0'),('format',b'FCR012-1')]:self.db.execute('insert or ignore into meta values(?,?)',(k,v))
        valid(self.meta('format')==b'FCR012-1','format')
        self.m['open_ns']+=time.perf_counter_ns()-t;self.peak()
    def sql(self,q,args=()):
        self.m['sql_calls']+=1;return self.db.execute(q,args)
    def meta(self,k):return self.sql('select v from meta where k=?',(k,)).fetchone()[0]
    def integer(self,k):return int(self.meta(k))
    def put(self,k,v):self.sql('update meta set v=? where k=?',(v,k))
    def peak(self):
        files=[self.path,self.path.with_name(self.path.name+'-journal'),self.path.with_name(self.path.name+'-wal'),self.path.with_name(self.path.name+'-shm')]
        stats=[x.stat() for x in files if x.exists()]
        self.m['peak_durable_bytes']=max(self.m['peak_durable_bytes'],sum(x.st_size for x in stats))
        self.m['peak_allocated_bytes']=max(self.m['peak_allocated_bytes'],sum(getattr(x,'st_blocks',0)*512 for x in stats))
    def event(self,kind,body):self.sql('insert into events(kind,body_hash,body) values(?,?,?)',(kind,digest(body),canonical(body)))
    def commit(self):
        self.peak();t=time.perf_counter_ns();self.db.commit();self.m['commit_ns']+=time.perf_counter_ns()-t;self.m['commits']+=1;self.peak()
    def graph(self,body):
        valid(set(body)<= {'op','nodes','edges','remove_edges','facts'},'graph fields')
        t=time.perf_counter_ns();changed=False
        try:
            self.sql('begin immediate')
            for n in body.get('nodes',[]):
                changed|=bool(self.sql('insert or ignore into nodes values(?)',(nodeid(n),)).rowcount)
            for a,b in body.get('edges',[]):
                changed|=bool(self.sql('insert or ignore into edges values(?,?)',(nodeid(a),nodeid(b))).rowcount)
            for a,b in body.get('remove_edges',[]):
                changed|=bool(self.sql('delete from edges where a=? and b=?',(nodeid(a),nodeid(b))).rowcount)
            for row in body.get('facts',[]):
                valid(len(row)==5,'fact row')
                n,s,k,r,sign=row;n=nodeid(n);s=token(s);k=token(k);r=rev(r);valid(type(sign) is int and sign in (-1,1),'sign')
                hi=self.sql('select max(rev) from facts where node=? and source=? and fact=?',(n,s,k)).fetchone()[0]
                valid(hi is None or r>=hi,'stale fact revision')
                self.sql('insert or ignore into facts values(?,?,?,?,?)',(n,s,k,r,sign));self.m['fact_inputs']+=1
            if changed:self.put('topology',str(self.integer('topology')+1).encode())
            self.event('graph',body);self.commit()
        except BaseException:self.db.rollback();raise
        if changed:self.cache=None;self.last=None;self.m['topology_invalidations']+=1
        self.m['graph_ns']+=time.perf_counter_ns()-t
        return dict(ok=True,topology=self.integer('topology'))
    def learn(self,body):
        valid(set(body)=={'op','node','revision','source'},'learn fields')
        node=nodeid(body['node']);revision=rev(body['revision']);source=body['source']
        raw=canonical(source);valid(len(raw)<=MAX_PACKET,'source bytes')
        sha=f.sha(source);t=time.perf_counter_ns();lift=lift6.extract(dict(source=source,digest=sha))
        self.m['lift_ns']+=time.perf_counter_ns()-t
        task=dict(q=lift['q'],cols=lift['cols'])
        t=time.perf_counter_ns()
        try:
            self.sql('begin immediate')
            valid(self.sql('select 1 from nodes where id=?',(node,)).fetchone() is not None,'unknown node')
            old=self.sql('select max(rev) from machines where node=?',(node,)).fetchone()[0]
            valid(old is None or revision>old,'stale machine revision')
            n=self.integer('n');lib=self.meta('library');count=self.sql('select count(*) from pending').fetchone()[0]
            valid(n<128,'FCR006 task horizon reached')
            # Prior known count only, split explicit cache payload budget.
            st=time.perf_counter_ns();packed=self.mode=='unified' and count*4+32<=self.budget//2
            self.m['pending_selector_ns']+=time.perf_counter_ns()-st
            if packed:
                pending=f.Packed(self.m)
                for k,a,c in self.sql('select k,n,c from pending order by k'):pending.data.extend(f.U.pack(f.pack(k,a,c)))
                self.m['pending_load_bytes']+=len(pending.data);self.m['packed_learns']+=1
            else:
                pending=f.SQLPending(self.db,self.m);self.m['disk_learns']+=1
            ste=time.perf_counter_ns();code,add,ops=f.learn(n,lib,pending,task,self.arm)
            self.m['grammar_ns']+=time.perf_counter_ns()-ste
            if packed:
                self.m['packed_payload_peak']=max(self.m['packed_payload_peak'],len(pending.data))
                if len(pending.data)>self.budget//2:self.m['packed_budget_overshoots']+=1
                for flag,k,a,c in ops:
                    if flag:self.sql('insert or replace into pending values(?,?,?)',(k,a,c))
                    else:self.sql('delete from pending where k=?',(k,))
            self.put('n',str(n+1).encode());self.put('library',lib+add)
            self.sql('insert into machines values(?,?,?,?,?,?,?,?)',(node,revision,n,sha,lift['proof'],raw,code,add))
            self.event('learn',{'node':node,'revision':revision,'source_hash':sha});self.commit()
        except BaseException:self.db.rollback();raise
        self.m['learn_ns']+=time.perf_counter_ns()-t;self.m['promotions']+=len(add)//3
        return dict(ok=True,code=code.hex(),source_hash=sha,proof=lift['proof'],promoted=len(add)//3,task_index=n)
    def reach(self,seeds,limit):
        topology=self.integer('topology');key=(topology,tuple(seeds));self.m['reach_requests']+=1
        if self.mode=='unified' and self.cache is not None and self.cache[0]==key and len(self.cache[1])<=limit:
            self.m['reach_cache_hits']+=1;return self.cache[1],True
        q=collections.deque(seeds);seen=set(seeds);visited=[]
        while q and len(visited)<limit:
            n=q.popleft();visited.append(n);self.m['node_visits']+=1
            for b, in self.sql('select b from edges where a=? order by b',(n,)):
                self.m['edge_visits']+=1
                if b not in seen:seen.add(b);q.append(b)
                else:self.m['duplicate_frontier']+=1
            self.m['frontier_peak']=max(self.m['frontier_peak'],len(q))
        self.m['visited_peak']=max(self.m['visited_peak'],len(seen));done=not q
        if self.mode=='unified' and done and self.last==key and len(visited)*4<=self.budget//2:
            arr=array.array('I',sorted(visited));self.cache=(key,arr);self.m['reach_cache_builds']+=1
            self.m['reach_cache_payload_peak']=max(self.m['reach_cache_payload_peak'],len(arr)*arr.itemsize)
            result=arr
        else:result=sorted(visited)
        self.last=key
        return result,done
    def query(self,body):
        valid(set(body)<= {'op','seeds','fact','word','limit'},'query fields')
        seeds=sorted(set(nodeid(x) for x in body['seeds']));valid(bool(seeds),'empty seeds')
        limit=body.get('limit',MAX_NODES);valid(type(limit) is int and 0<=limit<=MAX_NODES,'limit')
        for n in seeds:valid(self.sql('select 1 from nodes where id=?',(n,)).fetchone() is not None,'unknown seed')
        fact=body.get('fact');fact=token(fact) if fact is not None else None
        word=body.get('word');valid(word is None or type(word) is list and len(word)<=5 and all(type(a) is int and 0<=a<4 for a in word),'word')
        t=time.perf_counter_ns();reach,complete=self.reach(seeds,limit);facts=[];pred=[]
        st=time.perf_counter_ns();route='node'
        if self.mode=='unified' and fact is not None:
            # Counts include historical rows; cost charged as SQL selector access.
            count=self.sql('select count(*) from facts where fact=?',(fact,)).fetchone()[0]
            self.m['selector_rows']+=count
            if count<len(reach):route='posting'
        self.m['route_selector_ns']+=time.perf_counter_ns()-st;self.m['route_'+route]+=1
        if route=='posting':
            for row in self.sql('select node,source,fact,rev,sign from facts x where fact=? and '+LATEST,(fact,)):
                self.m['fact_candidates']+=1
                i=bisect.bisect_left(reach,row[0])
                if i<len(reach) and reach[i]==row[0]:facts.append(list(row))
        else:
            for n in reach:
                query='select node,source,fact,rev,sign from facts x where node=? and '+LATEST
                for row in self.sql(query+(' and fact=?' if fact is not None else ''),(n,fact) if fact is not None else (n,)):
                    self.m['fact_candidates']+=1;facts.append(list(row))
        facts.sort();signs={}
        for _,_,k,_,v in facts:signs.setdefault(k,set()).add(v)
        contradictions=sorted(k for k,v in signs.items() if len(v)>1)
        if word is not None:
            lib=self.meta('library');env=f.load_library(lib,self.arm)
            for n in reach:
                row=self.sql('select rev,source_hash,code from machines where node=? order by rev desc limit 1',(n,)).fetchone()
                if row is None:continue
                revision,sha,code=row;q,cols=f.decode(code,self.arm,env)
                for a in word:q=cols[a][q];self.m['program_steps']+=1
                pred.append([n,revision,sha,q])
        self.m['query_ns']+=time.perf_counter_ns()-t
        return dict(complete=complete,reachable=list(reach),evidence=facts,contradictions=contradictions,predictions=pred)
    def consolidate(self,body):
        valid(set(body)=={'op','seeds','fact'},'consolidate fields')
        geometry=dict(seeds=sorted(set(body['seeds'])),fact=token(body['fact']))
        scope=digest(geometry);out=self.query(dict(op='query',**geometry))
        valid(out['complete'],'incomplete scope')
        rows=out['evidence']; signs={v[-1] for v in rows}
        # Conservative finite-scope macro, not a universal or predictive rule.
        distinct=len({(v[0],v[1]) for v in rows})
        state='conflicted' if len(signs)>1 else ('positive' if signs=={1} else 'negative') if distinct>=2 else 'unknown'
        h=digest(rows);prev=self.sql('select version,state,evidence_hash from hypotheses where scope=? order by version desc limit 1',(scope,)).fetchone()
        if prev is not None and prev[2]==h and prev[1]==state:
            self.m['consolidation_reuses']+=1
            return dict(scope=scope,version=prev[0],state=state,counterexamples=[],reused=True)
        version=0 if prev is None else prev[0]+1
        counter=[v for v in rows if v[-1]==(-1 if prev[1]=='positive' else 1)] if prev and prev[1] in ('positive','negative') else []
        t=time.perf_counter_ns()
        try:
            self.sql('begin immediate')
            self.sql('insert into hypotheses values(?,?,?,?,?,?,?)',(scope,version,canonical(geometry),state,h,canonical(rows),canonical(counter)))
            self.event('consolidate',dict(scope=scope,version=version,evidence_hash=h,state=state));self.commit()
        except BaseException:self.db.rollback();raise
        self.m['consolidate_ns']+=time.perf_counter_ns()-t;self.m['hypotheses']+=1;self.m['counterexamples']+=len(counter)
        return dict(scope=scope,version=version,state=state,counterexamples=counter,reused=False)
    def hypotheses(self,body):
        valid(set(body)=={'op','seeds','fact'},'hypothesis fields')
        scope=digest(dict(seeds=sorted(set(nodeid(n) for n in body['seeds'])),fact=token(body['fact'])))
        return dict(history=[dict(version=v,state=s,evidence_hash=h,evidence=json.loads(b),counterexamples=json.loads(c)) for v,s,h,b,c in self.sql('select version,state,evidence_hash,evidence,counterexamples from hypotheses where scope=? order by version',(scope,))])
    def history(self,body):
        valid(set(body)=={'op','node'},'history fields');n=nodeid(body['node'])
        return dict(facts=[list(x) for x in self.sql('select node,source,fact,rev,sign from facts where node=? order by node,source,fact,rev,sign',(n,))],
                    machines=[list(x) for x in self.sql('select node,rev,source_hash,hex(code) from machines where node=? order by rev',(n,))])
    def state(self):
        return dict(n=self.integer('n'),library=self.meta('library').hex(),pending={f.keyhex(k):[n,c] for k,n,c in self.sql('select k,n,c from pending order by k')})
    def compact(self):
        t=time.perf_counter_ns();self.sql('pragma optimize');self.sql('vacuum');self.peak();self.m['compact_ns']+=time.perf_counter_ns()-t
        return dict(ok=True)
    def inventory(self):
        # Logical payloads (not SQLite page sizes); all persisted metadata charged in DB size.
        source,code,defs=self.sql('select coalesce(sum(length(source)),0),coalesce(sum(length(code)),0),coalesce(sum(length(additions)),0) from machines').fetchone()
        events,evbytes=self.sql('select count(*),coalesce(sum(length(body)),0) from events').fetchone()
        hyps,hbytes=self.sql('select count(*),coalesce(sum(length(geometry)+length(evidence)+length(counterexamples)),0) from hypotheses').fetchone()
        return dict(source_payload=source,program_payload=code,definition_history_payload=defs,
                    library_payload=len(self.meta('library')),pending_packed_equivalent=4*self.sql('select count(*) from pending').fetchone()[0],
                    graph_nodes=self.sql('select count(*) from nodes').fetchone()[0],graph_edges=self.sql('select count(*) from edges').fetchone()[0],
                    fact_history_rows=self.sql('select count(*) from facts').fetchone()[0],events=events,event_body_payload=evbytes,
                    hypothesis_versions=hyps,hypothesis_body_payload=hbytes)
    def stats(self):
        return dict(mode=self.mode,n=self.integer('n'),pending=self.sql('select count(*) from pending').fetchone()[0],
                    definitions=len(self.meta('library'))//3,topology=self.integer('topology'),
                    logical_bytes=self.path.stat().st_size,page_count=self.sql('pragma page_count').fetchone()[0],
                    free_pages=self.sql('pragma freelist_count').fetchone()[0],inventory=self.inventory(),metrics=dict(self.m))
    def execute(self,obj):
        valid(type(obj) is dict,'object');op=obj.get('op')
        if op=='graph':return self.graph(obj)
        if op=='learn':return self.learn(obj)
        if op=='query':return self.query(obj)
        if op=='history':return self.history(obj)
        if op=='consolidate':return self.consolidate(obj)
        if op=='hypotheses':return self.hypotheses(obj)
        if op=='audit':
            after=obj.get('after',0);limit=obj.get('limit',100)
            valid(type(after) is int and after>=0 and type(limit) is int and 1<=limit<=100,'audit range')
            return dict(events=[[i,k,h,json.loads(b)] for i,k,h,b in self.sql('select seq,kind,body_hash,body from events where seq>? order by seq limit ?',(after,limit))])
        if op=='stats':return self.stats()
        if op=='compact':return self.compact()
        raise ValueError('unsupported operation')
    def close(self):self.db.close()
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--db',required=True);parser.add_argument('--mode',choices=('unified','classic'),default='unified');parser.add_argument('--budget',type=int,default=2048)
    args=parser.parse_args();db=Prototype(args.db,args.mode,args.budget)
    try:
        for i,line in enumerate(sys.stdin,1):
            try:
                valid(len(line.encode())<=MAX_PACKET,'packet size')
                obj=json.loads(line);out=db.execute(obj);print(json.dumps(dict(line=i,result=out),separators=(',',':')),flush=True)
            except (ValueError,TypeError,KeyError,sqlite3.Error) as ex:
                print(json.dumps(dict(line=i,error=str(ex))),flush=True);return 1
        return 0
    finally:db.close()
if __name__=='__main__':raise SystemExit(main())
