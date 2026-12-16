"""Fresh product CLI qualification; reference answers never supplied to worker."""
import collections,hashlib,itertools,json,os,pathlib,subprocess,sys,tempfile,time,zipfile
import product as p
import source6
P=pathlib.Path
HERE=P(__file__).resolve().parent
checks=0
def ok(x):
    global checks
    if not x:raise AssertionError('check '+str(checks))
    checks+=1
def put(path,obj):path.write_text(json.dumps(obj),encoding='utf-8');return path
def call(db,*args,good=True):
    t=time.perf_counter_ns()
    r=subprocess.run([sys.executable,str(HERE/'product.py'),'--db',str(db),*map(str,args)],capture_output=True,text=True)
    wall=time.perf_counter_ns()-t
    ok((r.returncode==0)==good)
    if not good:return dict(error=r.stderr.strip(),outer_wall_ns=wall)
    out=json.loads(r.stdout);out['outer_wall_ns']=wall;return out
def fact(n,s,k,r,v):return dict(node=n,source=s,fact=k,revision=r,sign=v)
class Reference:
    def __init__(self):self.nodes=set();self.edges=set();self.facts=[];self.machines={}
    def apply(self,x,truths=()):
        self.nodes.update(x.get('nodes',[]));self.edges.update(map(tuple,x.get('edges',[])));self.edges.difference_update(map(tuple,x.get('remove_edges',[])))
        self.facts.extend(x.get('facts',[]))
        for m,t in zip(x.get('machines',[]),truths):self.machines[m['node']]=(m['revision'],p.core.f.sha(m['source']),t)
    def judge(self,req,out):
        start=set(req['seeds']);reach=set(start)
        while True:
            new=reach|{b for a,b in self.edges if a in reach}
            if new==reach:break
            reach=new
        latest={}
        for f in self.facts:
            if f['node'] in reach and f['fact']==req['fact']:
                key=(f['node'],f['source']);latest[key]=max(f['revision'],latest.get(key,-1))
        truth={(f['node'],f['source'],f['revision'],f['sign']) for f in self.facts if latest.get((f['node'],f['source']))==f['revision'] and f['fact']==req['fact']}
        seen={(f['node'],f['source'],f['revision'],f['sign']) for f in out['evidence']}
        ok(out['complete']);ok(set(out['reachable'])==reach);ok(seen==truth)
        signs={x[-1] for x in truth};ok(out['status']==('contradicted' if len(signs)==2 else 'supported' if signs=={1} else 'refuted' if signs=={-1} else 'unknown'))
        for e in out['evidence']+out['predictions']:
            path=e['path'];ok(path[0] in start and path[-1]==e['node'] and all(z in self.edges for z in zip(path,path[1:])))
        expected={}
        if 'word' in req:
            for n,(r,h,m) in self.machines.items():
                if n in reach:
                    v=m['initial']
                    for a in req['word']:v=m['transition'][v][a]
                    expected[n]=(r,h,v)
        ok({e['node']:(e['revision'],e['source_hash'],e['state']) for e in out['predictions']}==expected)
def fixture(size,seed):
    nodes=['n'+str(i) for i in range(size)]
    edges=[[nodes[i],nodes[i+1]] for i in range(size-2)]+[[nodes[-2],nodes[0]],[nodes[0],nodes[2]]]
    draw=source6.draw(seed)[:6]
    packet=dict(nodes=nodes,edges=edges,facts=[fact(n,'inventory','background',0,1) for n in nodes]+[fact(nodes[2],'meter-a','ready',0,1),fact(nodes[4],'meter-b','ready',0,1),fact(nodes[-1],'other','ready',0,-1)],
      machines=[dict(node=nodes[i],revision=0,source=x['source']) for i,x in enumerate(draw)])
    return packet,[x['oracle'] for x in draw]
def outcome_subset(out):
    return {k:out[k] for k in ('status','complete','evidence','predictions','reachable')}
def scenario(folder,size,mode,seed,updates):
    start=checks;folder.mkdir();db=folder/'memory.db';ref=Reference();packet,truths=fixture(size,seed)
    results=[];packet_path=put(folder/'initial.json',packet);ref.apply(packet,truths)
    results.append(call(db,'--mode',mode,'--budget',8192,'import',packet_path))
    req=dict(seeds=['n0'],fact='ready');unknown=dict(seeds=['n0'],fact='missing')
    q=[dict(req,word=[3,0,2,1,2]),unknown]+[req]*30
    batch=put(folder/'queries.json',q)
    res=call(db,'--budget',8192,'ask-many',batch);results.append({k:v for k,v in res.items() if k!='results'})
    for x,y in zip(q,res['results']):ref.judge(x,y)
    ok(len(res['results'])==len(q))
    ok(res['results'][0]['predictions']!=[])
    first=outcome_subset(res['results'][-1])
    c=call(db,'consolidate','--seed','n0','--fact','ready');ok(c['state']=='positive');results.append(c)
    for i in range(1,updates+1):
        pkt=dict(facts=[fact('n4','meter-b','ready',i,-1 if i%2 else 1)])
        if i%2==0:pkt['edges']=[['n'+str(size-2),'n'+str(size-1)]]
        else:pkt['remove_edges']=[['n'+str(size-2),'n'+str(size-1)]]
        # Reachability changes cause isolated negative evidence once linked.
        if i%2==0:pkt['facts'].append(fact('n'+str(size-1),'other','ready',i,1))
        ref.apply(pkt);results.append(call(db,'import',put(folder/'update.json',pkt)))
        ans=call(db,'ask','--seed','n0','--fact','ready');ref.judge(req,ans);results.append({k:v for k,v in ans.items() if k not in ('evidence','reachable','predictions')})
        con=call(db,'consolidate','--seed','n0','--fact','ready');ok(con['state']==('conflicted' if i%2 else 'positive'));results.append(con)
    h=call(db,'hypotheses','--seed','n0','--fact','ready');ok(len(h['history'])==updates+1);ok(bool(h['history'][1]['counterexamples']))
    partial=call(db,'ask','--seed','n0','--fact','ready','--limit',1);ok(partial['status']=='incomplete' and not partial['complete'])
    history=call(db,'history','n4');ok(len([x for x in history['facts'] if x[2]=='ready'])==updates+1)
    archive=folder/'backup.zip';ex=call(db,'export',archive);results.append(ex);restored=folder/'restored.db';rr=call(restored,'restore',archive);results.append(rr)
    ok(p.hashfile(db)==p.hashfile(restored));a=call(db,'ask','--seed','n0','--fact','ready','--word',3,1,0);b=call(restored,'ask','--seed','n0','--fact','ready','--word',3,1,0)
    ref.judge(dict(req,word=[3,1,0]),b);ok(outcome_subset(a)==outcome_subset(b))
    h2=call(restored,'hypotheses','--seed','n0','--fact','ready');ok(h['history']==h2['history'])
    return dict(size=size,mode=mode,updates=updates,checks=checks-start,first=first,final=outcome_subset(b),history=h['history'],db_bytes=db.stat().st_size,archive_bytes=archive.stat().st_size,results=results)
def faults(folder):
    start=checks;folder.mkdir();db=folder/'f.db'
    call(db,'import',put(folder/'init.json',dict(nodes=['root','leaf'],edges=[['root','leaf']],facts=[fact('leaf','a','ready',0,1)])))
    baseline=p.hashfile(db)
    # First graph transaction on staged copy succeeds; invalid second learning action fails.
    bad=dict(nodes=['new'],edges=[['leaf','new']],machines=[dict(node='new',revision=0,source={})])
    call(db,'import',put(folder/'bad.json',bad),good=False);ok(p.hashfile(db)==baseline)
    call(db,'import',put(folder/'bad.json',dict(facts=[fact('leaf','a','ready',1,-1),fact('leaf','a','ready',0,1)])),good=False);ok(p.hashfile(db)==baseline)
    dup=folder/'dup.json';dup.write_text('{"nodes":[],"nodes":["bad"]}');call(db,'import',dup,good=False);ok(p.hashfile(db)==baseline)
    giant=folder/'giant.json';giant.write_bytes(b' '* (p.MAX_INPUT+1));call(db,'import',giant,good=False);ok(p.hashfile(db)==baseline)
    call(db,'--mode','classic','import',put(folder/'bad.json',{}),good=False);ok(p.hashfile(db)==baseline)
    call(db,'ask','--seed','nonexistent','--fact','ready',good=False)
    # Real unclean child exit after staged graph commit, before publication.
    child=subprocess.run([sys.executable,__file__,'--crash',str(db)])
    ok(child.returncode==77);ok(p.hashfile(db)==baseline);ok(p.stagepath(db).exists())
    recovered=call(db,'ask','--seed','root','--fact','ready');ok(recovered['orphan_stage_discarded']);ok(not p.stagepath(db).exists());ok(recovered['status']=='supported');ok(p.hashfile(db)==baseline)
    arc=folder/'ok.zip';call(db,'export',arc)
    with zipfile.ZipFile(arc) as z: manifest=json.loads(z.read('manifest.json'));body=z.read('memory.db')
    badarc=folder/'bad.zip'
    with zipfile.ZipFile(badarc,'w') as z:z.writestr('manifest.json',json.dumps(manifest));z.writestr('memory.db',body[:-1]+bytes([body[-1]^1]))
    dst=folder/'bad.db';call(dst,'restore',badarc,good=False);ok(not dst.exists())
    call(db,'restore',arc,good=False);ok(p.hashfile(db)==baseline)
    extra=folder/'extra.zip'
    with zipfile.ZipFile(extra,'w') as z:z.writestr('manifest.json',json.dumps(manifest));z.writestr('memory.db',body);z.writestr('../evil','x')
    call(dst,'restore',extra,good=False);ok(not dst.exists());ok(not (folder.parent/'evil').exists())
    with p.lock(db):call(db,'stats',good=False)
    return dict(checks=checks-start,crash_exit=77,orphan_recovered=True,baseline_hash=baseline,scope='process exit before atomic replace; not physical crash or direct SQLite writer')
def main():
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        folder=P(d)
        for size,u,seed in [(512,2,'a013'*16),(40,8,'b013'*16)]:
            for mode in ('classic','unified'):rows.append(scenario(folder/(str(size)+mode),size,mode,seed,u))
            a,b=rows[-2:];ok(a['first']==b['first']);ok(a['final']==b['final']);ok(a['history']==b['history'])
        f=faults(folder/'faults')
    return dict(checks=checks,rows=rows,faults=f,host=sys.platform,python=sys.version,limitations='Author oracle, synthetic FCR source fixtures; no Windows/physical SSD/independent or total RAM cap qualification. CLI subprocess timings single observations. Full database staging cost charged. Product proof paths independently checked for valid directed edges.')
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--crash':
        path=P(sys.argv[2])
        with p.lock(path):p.mutation(path,'unified',2048,packet=dict(nodes=['unpublished'],edges=[['leaf','unpublished']]),hook=lambda:os._exit(77))
    else:print(json.dumps(main(),separators=(',',':')))
