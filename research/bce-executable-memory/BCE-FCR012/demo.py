"""Generate a small runnable demo JSONL with source-only FCR imports."""
import prototype
import custodian,audit,random,json
def events():
    yield dict(op='graph',nodes=[0,1,2,3],edges=[[0,1],[0,2],[1,3],[2,3],[3,0]],facts=[[1,'sensor-a','available',0,1],[2,'sensor-b','available',0,1]])
    rng=random.Random(1212)
    cols=[list(range(1,8))+[0],list(range(8)),[x^1 for x in range(8)],[x^2 for x in range(8)]]
    truth=dict(alphabet=list('uvwx'),outputs=['k'+str(j) for j in range(8)],initial=0,transition=list(map(list,zip(*cols))),output_map=['k'+str(j) for j in range(8)])
    yield dict(op='learn',node=3,revision=0,source=audit.expand(custodian.compile_fixture(truth,rng),'PRE'))
    yield dict(op='query',seeds=[0,2],fact='available',word=[0,2,3])
    yield dict(op='consolidate',seeds=[0,2],fact='available')
    yield dict(op='graph',facts=[[2,'sensor-b','available',1,-1]])
    yield dict(op='consolidate',seeds=[0,2],fact='available')
    yield dict(op='graph',facts=[[2,'sensor-b','available',2,1]])
    yield dict(op='consolidate',seeds=[0,2],fact='available')
    yield dict(op='query',seeds=[0,2],fact='available',word=[0,2,3])
    yield dict(op='history',node=2)
    yield dict(op='hypotheses',seeds=[0,2],fact='available')
    yield dict(op='stats')
if __name__=='__main__':
    for x in events():print(json.dumps(x,separators=(',',':')))
