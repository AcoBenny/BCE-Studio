"""UCA-002B: lower the existing E1 artifact to ordinary BCE-011-D facts/rules.
No teacher import/training, no new solver, disposable SQLite fixtures only."""
import collections, hashlib, json, os, pathlib, random, resource, shutil, sqlite3, statistics, subprocess, sys, tempfile, time
P=pathlib.Path
HERE=P(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-011-C'))
import test_reasoning as C
SC={'transition':['obj','obj','obj'],'output':['obj','obj'],'state':['obj','obj'],'step':['obj','obj','obj'],'answer':['obj','obj']}
SHA='3ae732e1287ee3dac1328fc0ebb5c831092563c1ea3c7e4375ff0f59d8fb9978'
COUNTS=collections.Counter()
def ck(key,ok,detail=None):
    if not ok: raise AssertionError((key,detail))
    COUNTS[key]+=1
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def decode(raw):
    if len(raw)<2: raise ValueError('header')
    n,start=raw[:2]
    if not 1<=n<=16 or start>=n or len(raw)!=2+3*n: raise ValueError('shape')
    t=raw[2:2+2*n];o=raw[2+2*n:]
    if any(v>=n for v in t) or any(v>1 for v in o):raise ValueError('range')
    return n,start,t,o
def lower(raw):
    n,start,t,o=decode(raw)
    # Generic binary-alphabet DFA, no parity operator in the converter.
    facts=[C.fact('transition',f's{s}',f'b{b}',f's{t[2*s+b]}') for s in range(n) for b in (0,1)]
    facts += [C.fact('output',f's{s}',f'b{o[s]}') for s in range(n)]
    return facts+[C.fact('state','n0',f's{start}'),
        C.rule(['state','?next','?new'],[['state','?prev','?old'],['step','?prev','?bit','?next'],['transition','?old','?bit','?new']]),
        C.rule(['answer','?node','?value'],[['state','?node','?s'],['output','?s','?value']])]
def req(op,**kw):return dict(op=op,**kw)
def additions(bodies):return [req('add',body=b) for b in bodies]
def steps(bits):return [C.fact('step',f'n{i}',f'b{v}',f'n{i+1}') for i,v in enumerate(bits)]
def address(slot):
    n=slot-1
    return [n>>8,(n>>6)&3,(n>>4)&3,(n>>2)&3,n&3]
def run(exe,db,requests,write=False,expect=0):
    # Fresh actual BCE process. GNU time measures child peak RSS, not aggregate.
    tf=db.parent/'rss.txt'
    tf.unlink(missing_ok=True)
    cmd=['/usr/bin/time','-f','%M','-o',str(tf),str(exe),str(db),canon(SC)]+(['--write'] if write else [])
    begin=time.perf_counter_ns()
    proc=subprocess.run(cmd,input=''.join(canon(x)+'\n' for x in requests),text=True,
        encoding='utf-8',capture_output=True,timeout=30,cwd=db.parent)
    ms=(time.perf_counter_ns()-begin)/1e6
    ck('process_exit',proc.returncode==expect,(proc.returncode,proc.stderr[:500]))
    if expect!=0:
        ck('failed_no_output',not proc.stdout)
        return [],{'ms':ms,'rss_kib':int(tf.read_text().strip().splitlines()[-1])}
    rows=[json.loads(line) for line in proc.stdout.splitlines()]
    ck('response_count',len(rows)==len(requests))
    ck('transport_ok',all(r['status']=='OK' for r in rows),[r for r in rows if r['status']!='OK'][:1])
    return [r['value'] for r in rows],{'ms':ms,'rss_kib':int(tf.read_text().strip().splitlines()[-1])}
def build(exe,db,raw):
    bodies=lower(raw)
    rows,metric=run(exe,db,additions(bodies)+[req('snapshot')],True)
    snap=rows[-1];ids=[r['id'] for r in rows[:-1]]
    ck('seed_cell_count',len(snap['cells'])==len(bodies))
    ck('seed_add_spark',all(any(e['event']=='spark_memory_add' and e['cell']==r['id'] for e in r['events']) for r in rows[:-1]))
    ck('seed_body_identity',all(r['body']==b and r['id']==C.digest(b) and r['active'] for r,b in zip(snap['cells'],bodies)))
    before=digest(db)
    read,_=run(exe,db,[req('snapshot')]+[req('inspect',id=i) for i in ids])
    ck('restart_snapshot',read[0]==snap)
    for row,ins in zip(snap['cells'],read[1:]):
        ck('rsm_address',ins['address']==address(row['slot']))
        ck('rsm_id_body',ins['id']==row['id'] and ins['body']==row['body'])
    ck('seed_read_unchanged',digest(db)==before)
    return snap,metric
def query(exe,db,bits,route,expected,positive=True):
    goal=['answer',f'n{len(bits)}','?v']
    before=digest(db)
    (r,),m=run(exe,db,[req('query',goal=goal,route=route,trace=True,budget=1_000_000)])
    ck('read_unchanged',digest(db)==before)
    ck('status',r['status']==('OK' if positive else 'UNKNOWN'),r)
    if positive:
        ck('exact_answer',r['matches']==[['answer',f'n{len(bits)}',f'b{expected}']],r['matches'])
        ck('spark_execution',any(e['event']=='spark' and e.get('atom')==r['matches'][0] for e in r['events']))
        ck('tree_clue',route!='tree' or (r['route']=='tree' and any(e['event']=='clue' for e in r['events'])))
        ck('horn_solver',r['solver']=='horn')
        proofdb=db.parent/'proof-copy.db'
        shutil.copyfile(db,proofdb)
        c=C.Runtime(proofdb,SC)
        try:ck('existing_proof_checker',C.proof_check(c,r),r['proof'])
        finally:c.close()
        proofdb.unlink()
    else:ck('no_invented_answer',not r['matches'] and not r['proof'])
    m.update({'work':r['work'],'events':len(r['events']),'proof_rows':len(r['proof'])})
    return r,m
def main():
    exe=P(sys.argv[1]).resolve();raw=bytes.fromhex((HERE/'converted.hex').read_text())
    ck('e1_payload_hash',hashlib.sha256(raw).hexdigest()==SHA and len(raw)==8)
    for bad in (b'',raw+b'\x00',bytes([0])+raw[1:],raw[:2]+b'\xff'+raw[3:],raw[:1]+b'\x02'+raw[2:]):
        try:lower(bad)
        except ValueError:COUNTS['bad_payload_rejected']+=1
        else:raise AssertionError('malformed payload accepted')
    rng=random.Random(20261215)
    cases=['','0','1','00','01','10','11','10101','1111111111111','0'*31,'1'*31]
    cases += [''.join(str(rng.randrange(2)) for _ in range(n)) for n in (13,17,31,64,64)]
    report={'source':'E1 exact 8 byte artifact','source_sha256':SHA,'engine_sha256':digest(exe),'cases':[]}
    with tempfile.TemporaryDirectory(prefix='uca002b-') as td:
        root=P(td);base=root/'base.db';snap,m=build(exe,base,raw)
        report['seed']={'cells':len(snap['cells']),'body_bytes':sum(len(canon(r['body']).encode()) for r in snap['cells']),
                        'db_file_bytes':base.stat().st_size,'import':m,'snapshot':snap}
        base_hash=digest(base)
        for i,bits in enumerate(cases):
            d=root/f'case{i}';d.mkdir();db=d/'case.db';shutil.copyfile(base,db)
            if bits:_,setup=run(exe,db,additions(steps(bits)),True)
            else:setup=None
            expected=bits.count('1')%2 # evaluation oracle only, never provided to engine
            a,ma=query(exe,db,bits,'horn',expected)
            b,mb=query(exe,db,bits,'tree',expected)
            ck('route_agreement',a['matches']==b['matches'])
            report['cases'].append({'bits':bits,'expected':expected,'setup':setup,'horn':ma,'tree':mb,'db_file_bytes':db.stat().st_size})
            if i==8:report['proof_sample']={'proof':b['proof'],'events':b['events'][:30],'route':b['route']}
        ck('base_unchanged',digest(base)==base_hash)
        # Negative: remove needed transition in a disposable copy.
        d=root/'missing';d.mkdir();db=d/'case.db';shutil.copyfile(base,db)
        rid=snap['cells'][0]['id'];run(exe,db,[req('revoke',id=rid)]+additions(steps('0')),True)
        query(exe,db,'0','tree',None,False)
        # Counterfactual valid table: mutation of t(0,0) => 1 must change result.
        d=root/'alternate';d.mkdir();db=d/'case.db';alt=bytearray(raw);alt[2]=1
        build(exe,db,bytes(alt));run(exe,db,additions(steps('0')),True)
        query(exe,db,'0','tree',1);COUNTS['counterfactual_not_hardcoded']+=1
        # Tamper a canonical body without updating its identity. Reopen fails closed.
        d=root/'tamper';d.mkdir();db=d/'case.db';shutil.copyfile(base,db)
        with sqlite3.connect(db) as con:con.execute("UPDATE cell SET body='{}' WHERE slot=1")
        run(exe,db,[req('snapshot')],expect=2)
        COUNTS['corrupt_store_rejected']+=1
    report['checks']=dict(COUNTS);report['total']=sum(COUNTS.values())
    report['host']=os.uname().sysname+' '+os.uname().machine
    report['harness_peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    report['status']='PASS_SCOPED_NATIVE_BCE'
    print('UCA002B_RECEIPT '+canon(report),flush=True)
if __name__=='__main__':main()
