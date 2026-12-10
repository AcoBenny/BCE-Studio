"""Deterministic differential harness against exact frozen BCE-009 Python source.
No external model; author-run tests, not independent review. Stdlib only.
"""
import collections, hashlib, json, os, platform, random, statistics, subprocess, sys, time
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'BCE-009'))
from core import Core, Hold, address, quantity, canon, digest
from genesis import validate_rule,validate_value
from adaptive import hv,bundle
S={'edge':['obj','obj'],'n':['obj','int'],'voltage':['obj','U'],'resistance':['obj','R'],'current':['obj','I'],'power':['obj','P'],'length':['obj','L'],'!bad':['obj']}
S.pop('!bad')
SEED=11001

def hx(x):return x.to_bytes(128,'little').hex()

def cases():
    rng=random.Random(SEED);out=[]
    def add(group,req,fn):
        try:expected={'status':'OK','value':fn()}
        except (Hold,ValueError,TypeError,KeyError,ZeroDivisionError):expected={'status':'HOLD'}
        out.append((group,req,expected))
    def negative(group,req):out.append((group,req,{'status':'HOLD'}))
    for i in range(1,16385):
        a=list(address(i));add('address',{'op':'address','slot':i},lambda a=a:a);add('slot',{'op':'slot','address':a},lambda i=i:i)
    for i in [-1,0,16385,2**32,2**63-1]:add('address_boundary',{'op':'address','slot':i},lambda i=i:list(address(i)))
    for a in [[64,0,0,0,0],[0,4,0,0,0],[-1,0,0,0,0],[0,0,0,0],[0,0,0,0,True]]:negative('slot_boundary',{'op':'slot','address':a})
    for v in [None,True,False,0,2**63-1,-2**63,{},[],{'z':'é😃\x7f\x00\n\b\r\f\t\\"','a':1,'é':'ș'}, {'\U00010000':3,'\ue000':2},['漢字',{'a':[-4,True,None]}]]:
        add('canonical',{'op':'identity','value':v},lambda v=v:{'canonical':canon(v),'sha256':digest(v)})
    for i in range(250):
        v={'kind':'fact','atom':['edge',f'x{i}',f'y{rng.randrange(100)}']};add('canonical',{'op':'identity','value':v},lambda v=v:{'canonical':canon(v),'sha256':digest(v)})
    negative('policy_non_dsl_float',{'op':'identity','value':1.25})
    ts=['U','R','I','P','L','W','H','AREA','VOL','X','Y','Z']
    for i in range(500):
        t=rng.choice(ts);x=str(F(rng.randint(-10**30,10**30),rng.randint(1,10**20)));add('quantity',{'op':'quantity','type':t,'value':x},lambda t=t,x=x:str(quantity(t,x)))
    for t in ['U','R','missing']:
        for x in ['0','-0','-1','+1','01','2/4','1/0','1/-2','1/01','1/1','1/2','1/3/4','1.2','1e3','1_000',' 1','9'*128,'9'*129,True,1,None]:
            add('quantity_boundary',{'op':'quantity','type':t,'value':x},lambda t=t,x=x:str(quantity(t,x)))
    def calc(out,a,x,b,y,kind):
        validate_rule(out,[a,b],kind);u,v=quantity(a,x),quantity(b,y)
        z={'mul':lambda:u*v,'div':lambda:u/v,'add':lambda:u+v}[kind]()
        z=str(validate_value(out,z));quantity(out,z);return z
    ops=[('I','U','R','div'),('P','U','I','mul'),('AREA','L','W','mul'),('VOL','AREA','H','mul'),('X','L','W','add'),('R','U','I','div'),('P','U','U','mul'),('I','U','R','add'),('U','U','U','bad')]
    for i in range(600):
        o,a,b,k=rng.choice(ops);x=str(F(rng.randint(-10**30,10**30),rng.randint(1,10**20)));y=str(F(rng.randint(-10**30,10**30),rng.randint(1,10**20)));add('calc',{'op':'calc','out':o,'a':a,'x':x,'b':b,'y':y,'kind':k},lambda o=o,a=a,x=x,b=b,y=y,k=k:calc(o,a,x,b,y,k))
    for o,a,x,b,y,k in [('R','U','1','I','0','div'),('P','U','9'*120,'I','9'*120,'mul'),('I','U','24','R','6','div'),('P','U','24','I','4','mul'),('U','U','1/3','U','1/6','add'),('I','U','-24','R','6','div')]:add('calc_boundary',{'op':'calc','out':o,'a':a,'x':x,'b':b,'y':y,'kind':k},lambda o=o,a=a,x=x,b=b,y=y,k=k:calc(o,a,x,b,y,k))
    e=Core(':memory:',S)
    def cell(v):e.validate(v);return digest(v)
    try:
        for i in range(250):
            for v in [{'kind':'fact','atom':['edge',f'x{i}',f'y{i}']},{'kind':'fact','atom':['n','obj',rng.randint(-10**12,10**12)]},{'kind':'fact','atom':['resistance','r',str(F(rng.randint(-10,10),3))]}]:add('cell_fact',{'op':'cell','schema':S,'body':v},lambda v=v:cell(v))
        for a in [['!edge','a','b'],['!!edge','a','b'],['edge','a','?x'],['edge','a','bad space'],['n','a',True],['n','a',10**12+1],['n','a',1.0],['current','a','2/4'],['edge','a'],['unknown','a']]:
            v={'kind':'fact','atom':a};add('cell_boundary',{'op':'cell','schema':S,'body':v},lambda v=v:cell(v))
        rs=[{'kind':'rule','head':['current','?c','?i'],'body':[['voltage','?c','?u'],['resistance','?c','?r']],'guards':[['calc','div','I','?u','?r','?i']]},{'kind':'rule','head':['power','?c','?p'],'body':[['voltage','?c','?u'],['current','?c','?i']],'guards':[['calc','mul','P','?u','?i','?p']]},{'kind':'rule','head':['edge','?a','?c'],'body':[['edge','?a','?b'],['edge','?b','?c']],'guards':[]},{'kind':'rule','head':['n','?a','?v'],'body':[['n','?a','?v']],'guards':[['ge','?v',0]]},{'kind':'rule','head':['edge','?a','?c'],'body':[['edge','?a','?b']],'guards':[]},{'kind':'rule','head':['edge','?a','?b'],'body':[['edge','?a','?b']],'guards':[['gt','?a','?b']]},{'kind':'rule','head':['current','?c','?i'],'body':[['voltage','?c','?u'],['resistance','?c','?r']],'guards':[['calc','mul','I','?u','?r','?i']]},{'kind':'rule','head':['edge','?a','?b'],'body':[['n','?a','?b']],'guards':[]},{'kind':'rule','head':['edge','?a','?b'],'body':[['edge','?a','?b']],'guards':[['neq','?a','?b']]}]
        for v in rs:add('cell_rule',{'op':'cell','schema':S,'body':v},lambda v=v:cell(v))
        # Macro authority is explicitly deferred to the store/solver port.
        negative('policy_macro',{'op':'cell','schema':S,'body':{**rs[2],'kind':'macro','deps':['0'*64,'1'*64],'at':0}})
    finally:e.close()
    fs=['','tie','ș','🤖','out:edge','a\x00b']+[f'feature:{i}' for i in range(200)]
    for f in fs:add('hdc_vector',{'op':'hv','feature':f},lambda f=f:hx(hv(f)))
    for n in [0,1,2,3,4,7,8,15,16,31,32,63,64,127,128,255,256,511,512,1023,1024]:
        f=[f'large:{i}' for i in range(n)];add('hdc_bundle',{'op':'bundle','features':f},lambda f=f:hx(bundle(f)))
    for i in range(200):
        f=[rng.choice(fs) for _ in range(rng.randrange(0,40))];add('hdc_bundle',{'op':'bundle','features':f},lambda f=f:hx(bundle(f)))
    for i in range(300):
        x,y=rng.choice(fs),rng.choice(fs);a,b=hx(hv(x)),hx(hv(y));add('hdc_distance',{'op':'distance','a':a,'b':b},lambda x=x,y=y:(hv(x)^hv(y)).bit_count())
    negative('hdc_bound',{'op':'bundle','features':['x']*1025});negative('hdc_bound',{'op':'distance','a':'a'*255,'b':'b'*256});negative('hdc_bound',{'op':'hv','feature':'x'*4097})
    return out

def run(exe):
    allcases=cases();requests=''.join(json.dumps(x[1],ensure_ascii=True,separators=(',',':'))+'\n' for x in allcases)
    t=time.perf_counter();p=subprocess.run([exe],input=requests,encoding='utf-8',capture_output=True,timeout=60,check=True);elapsed=(time.perf_counter()-t)*1000
    rows=p.stdout.splitlines();assert len(rows)==len(allcases),(len(rows),len(allcases));counts=collections.Counter();fail=[]
    for row,(group,req,exp) in zip(rows,allcases):
        actual=json.loads(row);ok=actual.get('status')==exp['status'] and (exp['status']!='OK' or actual.get('value')==exp['value'])
        if ok:counts[group]+=1
        elif len(fail)<10:fail.append({'group':group,'request':req,'expected':exp,'actual':actual})
    result={'seed':SEED,'platform':platform.platform(),'python':sys.version,'fixture_sha256':hashlib.sha256(requests.encode()).hexdigest(),'expected_sha256':hashlib.sha256(canon([x[2] for x in allcases]).encode()).hexdigest(),'total':len(allcases),'passed':sum(counts.values()),'groups':dict(counts),'failures':fail,'transport_ms':elapsed}
    print('BCE_DIFFERENTIAL '+json.dumps(result,sort_keys=True),flush=True);assert not fail,'differential mismatch'
    # Identical feature names, vector bytes, pair order and checksum. Python uses
    # its existing optimized integer bit_count, not a byte-at-a-time strawman.
    start=time.perf_counter();aa=[hv(f'bench:cell:{i}') for i in range(4096)];qq=[hv(f'bench:query:{i}') for i in range(64)];setup=(time.perf_counter()-start)*1000;ms=[];sums=[]
    for _ in range(5):
        start=time.perf_counter();sums.append(sum((a^b).bit_count() for a in qq for b in aa));ms.append((time.perf_counter()-start)*1000)
    start=time.perf_counter();r=subprocess.run([exe],input='{"op":"benchmark"}\n',encoding='utf-8',capture_output=True,timeout=30,check=True);e2e=(time.perf_counter()-start)*1000;rr=json.loads(r.stdout);assert rr['status']=='OK',rr;rr=rr['value'];assert rr['sums']==sums and rr['pairs']==4096*64 and rr['rounds']==5,rr
    print('BCE_BENCHMARK '+json.dumps({'pairs':rr['pairs'],'rounds':5,'checksums':sums,'python_ms':ms,'python_median_ms':statistics.median(ms),'python_setup_ms':setup,'python_int_payload_est_bytes':sum(sys.getsizeof(x) for x in aa+qq),'rust_ms':rr['ms'],'rust_median_ms':statistics.median(rr['ms']),'rust_setup_ms':rr['setup_ms'],'rust_vector_payload_bytes':rr['vector_payload_bytes'],'rust_cli_e2e_ms':e2e,'ratio':statistics.median(ms)/statistics.median(rr['ms']),'scope':'distance only; precomputed vectors; no full BCE or RSS claim'},sort_keys=True),flush=True)

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--oracle-only':
        c=cases();print(json.dumps({'total':len(c),'groups':dict(collections.Counter(x[0] for x in c)),'fixture_sha256':hashlib.sha256(''.join(json.dumps(x[1],ensure_ascii=True,separators=(',',':'))+'\n' for x in c).encode()).hexdigest()}))
    else:run(sys.argv[1])
