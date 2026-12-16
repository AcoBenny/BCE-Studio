"""Bounded finite operator composition, using FCR006 factor/execute and FCR004 codec."""
import hashlib,json,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
for name in ('BCE-FCR004','BCE-FCR006','BCE-FCR005'):
    sys.path.insert(0,str(BASE/name))
import grammar,codec

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def permutation(x):
    if not isinstance(x,list) or len(x)!=8 or any(type(v) is not int for v in x) or sorted(x)!=list(range(8)):raise ValueError('finite permutation required')
    return x
def compile_operator(table):
    table=permutation(table)
    pool={};root=grammar.factor(table,pool);nodes=list(pool)
    if [grammar.execute(nodes,root,i) for i in range(8)]!=table:raise ValueError('factor mismatch')
    direct=dict(kind='rank',value=codec.rank(table))
    macro=dict(kind='factor',nodes=nodes,root=root)
    return min((direct,macro),key=lambda x:len(canonical(x)))
def evaluate(op,i):
    if type(i) is not int or not 0<=i<8:raise ValueError('state')
    if op['kind']=='rank':return codec.unrank(op['value'])[i]
    if op['kind']=='factor':return grammar.execute(op['nodes'],op['root'],i)
    raise ValueError('operator kind')
def learn(packet):
    if set(packet)!= {'operators','tasks'}:raise ValueError('packet fields')
    tables=packet['operators'];tasks=packet['tasks']
    if not isinstance(tables,dict) or not 1<=len(tables)<=32 or not isinstance(tasks,list) or len(tasks)>128:raise ValueError('budget')
    if any(not isinstance(k,str) or not 1<=len(k)<=64 for k in tables):raise ValueError('name')
    bank={k:compile_operator(v) for k,v in tables.items()}
    revision=digest(tables);cache={};results=[]
    for path in tasks:
        if not isinstance(path,list) or not 1<=len(path)<=16 or any(not isinstance(k,str) or k not in bank for k in path):raise ValueError('path')
        key=tuple(path);hit=key in cache
        if not hit:
            table=list(range(8))
            for k in path:table=[evaluate(bank[k],i) for i in table]
            cache[key]=compile_operator(table)
        op=cache[key]
        expected=list(range(8))
        for k in path:expected=[tables[k][i] for i in expected]
        if [evaluate(op,i) for i in range(8)]!=expected:raise ValueError('composition mismatch')
        results.append(dict(path=path,operator=op,table=expected,reused=hit,revision=revision))
    return dict(schema='BCE-FINITE-C1',revision=revision,bank=bank,results=results,admitted_neural_cells=0)
def smoke():
    a=[i^1 for i in range(8)];b=[(i+1)%8 for i in range(8)]
    p=dict(operators=dict(a=a,b=b),tasks=[['a','b'],['b','a'],['a','b']])
    r=learn(p);assert r['results'][2]['reused']
    assert r['results'][0]['table']!=r['results'][1]['table']
    assert r['results'][0]['table']==[b[a[i]] for i in range(8)]
    p['operators']['a']=list(range(8));assert learn(p)['revision']!=r['revision']
    for bad in ([0]*8,list(range(7)),[False]+list(range(1,8))):
        try:compile_operator(bad)
        except ValueError:pass
        else:raise AssertionError('invalid table accepted')
    print(json.dumps(dict(status='PASS',scope='finite authored operators',checks=['composition','order','reuse','revision','invalid inputs'],result=r)))
if __name__=='__main__':smoke()
