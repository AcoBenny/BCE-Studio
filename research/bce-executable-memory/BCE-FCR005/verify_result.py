"""Read-only postcheck. Second implementation of all selected formats."""
from common import sha, check, Path, dump, BASE
import generate, judge, json, statistics, itertools
from verify import confirm
import audit

HERE = Path(__file__).parent
def read(n):
    return json.loads((HERE/'evidence'/(n+'.json')).read_bytes())


def verify():
    receipt, frozen, seal, lock, opening = map(read,('receipt','frozen','seal','lock','opening'))
    for name,h in seal['code'].items():
        check(sha((HERE/name).read_text())==h,'code')
    seed = opening['seed']
    tasks = generate.generate(seed)
    check(sha(['FCR005',opening['salt'],seed,tasks])==lock['seal']==seal['commitment'],'opening')
    check(sha(frozen)==lock['frozen']==receipt['frozen'],'freeze')
    check(len(frozen)==len(receipt['results'])==30 and len(receipt['metrics'])==91,'count')
    check(len(set(x['binding'] for x in frozen))==30,'sources')
    bank = [list(c) for x in tasks[:2] for c in zip(*x['oracle']['transition'])]
    check(all(read('bank'+str(k))==bank for k in range(3)),'bank')
    paths = [(a,) for a in range(8)]+list(itertools.product(range(8),repeat=2))+list(itertools.product(range(4),repeat=3))
    novel = 0
    for i,(r,result) in enumerate(zip(frozen,receipt['results'])):
        view,j = divmod(i,10)
        task = tasks[j]
        s,o = task['views'][view],task['oracle']
        check(r['binding']==sha(s) and r['revision']==sha(bank if j>=2 else []),'origin')
        check(judge.reference(s,o)==result['causal'] and result['kind']==task['kind'],'treatments')
        t,q = o['transition'],o['initial']
        check(r['programs']==frozen[j]['programs'] and len(r['programs'])==6,'arms')
        # Walk the full prefix frontier from the oracle.
        rows = [q]
        for k in range(341):
            rows.extend(t[rows[k]])
        check(sha(bytes(rows).hex())==result['truth'] and result['words']==1365 and result['long']==1280,'truth')
        # Recover counterexample ownership from the deterministic pre-order.
        witnesses = []
        def refine(a,states):
            i = states[0]
            for op in (i^t[i][a],8+(t[i][a]-i)%8):
                bad = [j for j in states if (j^op if op<8 else (j+op)%8)!=t[j][a]]
                if not bad:
                    return
                witnesses.append([op,i,bad[0],t[bad[0]][a]])
            bit = next(k for k in range(3) if (bad[0]^i)&(1<<k))
            for v in range(2):
                refine(a,[j for j in states if j>>bit&1==v])
        for a in range(4):
            refine(a,list(range(8)))
        check(witnesses==r['failures'],'witnesses')
        for arm,h in r['programs'].items():
            if h[:2]!='52':
                confirm(h,q,t)
                continue
            raw = bytes.fromhex(h)
            check(len(raw)==6 and raw[1]==q and arm in ('composition','warm') and j>=2,'observed subset')
            for a,op in enumerate(raw[2:]):
                check(32<=op<168,'index')
                col = list(range(8))
                for ix in paths[op-32]:
                    col = [bank[ix][v] for v in col]
                check(col==[row[a] for row in t],'macro')
                novel += int(not view and arm=='warm' and col not in bank)
        # Reconstruct every recursive tree, including candidates rejected on size.
        for a,h in enumerate(r['trees']):
            stream = iter(bytes.fromhex(h))
            def evaluate(states):
                op = next(stream)
                if op<16:
                    check(all((i^op if op<8 else (i+op-8)%8)==t[i][a] for i in states),'leaf')
                else:
                    check(op<=18,'split')
                    for b in range(2):
                        sub = [v for v in states if v>>(op-16)&1==b]
                        check(0<len(sub)<len(states),'partition')
                        evaluate(sub)
            evaluate(list(range(8)))
            check(next(stream,None) is None,'unused')
    print('30 bindings, 180 programs, 120 trees, 960 causal rows. Novel columns across four composed tasks:',novel)
    for arm in frozen[0]['programs']:
        print(arm,'new bytes',sum(len(r['programs'][arm])//2 for r in frozen[2:10]),
              'median decode+replay ns',statistics.median(sum(x['timings'][arm]) for x in receipt['results']))
    print('Witness records',sum(len(r['failures']) for r in frozen),'IPC bytes',
          sum(m['read']+m['written'] for m in receipt['metrics']))
    old = BASE/'BCE-FCR004'
    f = json.loads((old/'frozen.json').read_bytes())
    d = json.loads((old/'receipt.json').read_bytes())
    check(sha(f)==d['frozen'] and d['inherited']==audit.continuity(),'legacy')
    check(sum(x['words']*len(x['bytes']) for x in d['results'])==87360
          and sum(x['controls_pass'] for x in d['results'])==768,'legacy totals')
    print('FCR004 historical 87360/87360 and 768/768, FCR003 archive linked.')

if __name__=='__main__':
    verify()
