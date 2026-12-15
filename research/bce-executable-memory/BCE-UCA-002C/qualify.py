"""UCA-002C native execution: reuse exact UCA-002B converter, no teacher."""
import hashlib,itertools,json,random,resource,shutil,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-UCA-002B'))
import qualify as B
PINS={'suffix':'49eb6bb15b8db45bd4af3a0742bfb4b7e9b53736c57bcfc2c2d099192336c11a',
      'mod3':'5f88455cef7e62876268b1a440c5663227270f3c5773dcbc4a2b1249e42e0a00'}
def oracle(task,w):
    return int(w.endswith('1011')) if task=='suffix' else int(w.count('1')%3==0)
def direct(raw,w):
    n,q,t,o=B.decode(raw)
    for b in w:q=t[2*q+int(b)]
    return o[q]
def testwords(task):
    rng=random.Random(191)
    groups=[[''.join(x) for x in itertools.product('01',repeat=11)]]
    groups += [[''.join(rng.choices('01',k=n)) for _ in range(256)] for n in (32,64,128)]
    cases=[]
    for group in groups:
        for cls in (0,1):
            selected=list(dict.fromkeys(w for w in group if oracle(task,w)==cls))[:2]
            B.ck('class_coverage',len(selected)==2)
            cases.extend(selected)
    cases+= ['011','1011'] if task=='suffix' else ['11','111']
    return cases
def main():
    exe=Path(sys.argv[1]).resolve();rep={'engine_sha256':B.digest(exe),'tasks':{},'scope':'fresh native BCE-011-D, no teacher model'}
    with tempfile.TemporaryDirectory(prefix='uca002c-') as td:
        root=Path(td)
        for task,pin in PINS.items():
            raw=bytes.fromhex((HERE/(task+'.hex')).read_text())
            B.ck('payload_pin',hashlib.sha256(raw).hexdigest()==pin)
            n,start,t,o=B.decode(raw)
            d=root/task;d.mkdir();base=d/'base.db';snap,m=B.build(exe,base,raw)
            B.ck('state_cell_count',len(snap['cells'])==3*n+3)
            row={'states':n,'payload_bytes':len(raw),'payload_sha256':pin,'cells':len(snap['cells']),
                 'body_bytes':sum(len(B.canon(x['body']).encode()) for x in snap['cells']),
                 'db_file_bytes':base.stat().st_size,'import':m,'cases':[]}
            basehash=B.digest(base)
            for i,w in enumerate(testwords(task)):
                expect=oracle(task,w)
                B.ck('independent_oracle_vs_table',direct(raw,w)==expect)
                q=d/f'case{i}';q.mkdir();db=q/'case.db';shutil.copyfile(base,db)
                _,setup=B.run(exe,db,B.additions(B.steps(w)),True)
                a,ma=B.query(exe,db,w,'horn',expect);b,mb=B.query(exe,db,w,'tree',expect)
                B.ck('route_agreement',a['matches']==b['matches'])
                row['cases'].append({'bits':w,'expected':expect,'setup':setup,'horn':ma,'tree':mb,'db_file_bytes':db.stat().st_size})
            B.ck('base_unchanged',B.digest(base)==basehash)
            # Omit an indispensable edge: UNKNOWN, not a guessed answer.
            q=d/'missing';q.mkdir();db=q/'case.db';shutil.copyfile(base,db)
            rid=snap['cells'][2*start]['id']
            B.run(exe,db,[B.req('revoke',id=rid)]+B.additions(B.steps('0')),True)
            B.query(exe,db,'0','tree',None,False)
            # Ambiguous externally supplied transition: existing general solver
            # may return multiple values. The finite-state adapter must refuse.
            q=d/'ambiguous';q.mkdir();db=q/'case.db';shutil.copyfile(base,db)
            other=next(j for j in range(n) if o[j]!=o[t[2*start]])
            B.run(exe,db,B.additions([B.C.fact('transition',f's{start}','b0',f's{other}')]+B.steps('0')),True)
            (r,),_=B.run(exe,db,[B.req('query',goal=['answer','n1','?v'],route='tree',budget=1_000_000,trace=True)])
            B.ck('ambiguity_observed',r['status']=='CONFLICT' or set(tuple(x) for x in r['matches'])=={('answer','n1','b0'),('answer','n1','b1')},r)
            B.ck('singleton_adapter_refuses',not (r['status']=='OK' and len(r['matches'])==1))
            row['ambiguity']={'engine_status':r['status'],'matches':r['matches'],'adapter_accepts':False}
            (r,),_=B.run(exe,db,[B.req('query',goal=['answer','n1','?v'],route='tree',budget=1,trace=True)])
            B.ck('budget_hold',r['status']=='HOLD' and not r['matches'] and not r['proof'])
            for bad in (b'',raw+b'\x00',bytes([0])+raw[1:],raw[:2]+b'\xff'+raw[3:],raw[:1]+bytes([n])+raw[2:]):
                try:B.lower(bad)
                except ValueError:B.COUNTS['bad_payload_rejected']+=1
                else:raise AssertionError('malformed payload accepted')
            rep['tasks'][task]=row
    rep['checks']=dict(B.COUNTS);rep['total']=sum(B.COUNTS.values());rep['harness_peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    rep['status']='PASS_SCOPED_NATIVE_BCE_UCA002C'
    print('UCA002C_RECEIPT '+B.canon(rep),flush=True)
if __name__=='__main__':main()
