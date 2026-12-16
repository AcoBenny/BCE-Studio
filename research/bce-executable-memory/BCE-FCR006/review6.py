"""Read-only secondary checker. No imports from learner, grammar or replay."""
from env6 import HERE,ARMS,check,sha,dump
from source6 import draw
from judge import reference
from verify import permutation
import json,itertools,math


def read(name):
    return json.loads((HERE/'evidence'/(name+'.json')).read_bytes())


def original(bank):
    known = set()
    for a in range(8):
        known.add(tuple(i^a for i in range(8)))
        known.add(tuple((i+a)%8 for i in range(8)))
    for bit in (1,2,4):
        for a,b in itertools.product([i for i in range(8) if not i&bit],repeat=2):
            known.add(tuple(i^(b if i&bit else a) for i in range(8)))
    paths = []
    for depth in (1,2,3):
        for path in itertools.product(range(4 if depth==3 else 8),repeat=depth):
            c = tuple(range(8))
            for a in path:
                c = tuple(bank[a][i] for i in c)
            paths.append(c)
            known.add(c)
    return known,paths


def curve(report,mode):
    size = 0
    values = []
    for h,_,after,state,_,_ in report['rows']:
        size += len(h)//2
        values.append(size+(state if mode=='resume' else after*3))
    return values


def crossover(x,y):
    wins = [a<b for a,b in zip(x,y,strict=True)]
    return [next((i+1 for i,v in enumerate(wins) if v),None),
            next((i+1 for i in range(len(x)) if all(wins[i:])),None)]


def verify():
    seal,opening,freeze = map(read,['seal','opening','freeze'])
    for f,h in seal['code'].items():
        check(sha((HERE/f).read_text())==h,'code revision')
    tasks = draw(opening['seed'])
    check(sha(['FCR006',opening['salt'],opening['seed'],tasks])==seal['commitment']==freeze['seal'],'seal')
    bindings = read('bindings')
    check(sha(bindings)==freeze['bindings'] and len(bindings)==128,'bindings')
    bank = [list(c) for x in tasks[:2] for c in zip(*x['oracle']['transition'])]
    known,paths = original(bank)
    control,truth = [],[]
    for task,(source,proof,machine) in zip(tasks,bindings,strict=True):
        o,s = task['oracle'],task['source']
        check(sha(s)==source and len(proof)==64,'source')
        cols = list(map(list,zip(*o['transition'])))
        check(sha(dict(q=o['initial'],cols=cols))==machine,'lift')
        control.append(reference(s,o))
        prefix = [o['initial']]
        for i in range(341):
            prefix.extend(o['transition'][prefix[i]])
        truth.append(sha(bytes(prefix).hex()))
    costs = read('cost')
    results = {}
    points = [2,4,8,16,32,64,96,128]
    for arm in ARMS:
        item,score = read(arm),read('score_'+arm)
        check(sha(item)==freeze['arms'][arm] and len(item['rows'])==128,'candidate freeze')
        check(sha(truth)==score['truth'],'words')
        if arm=='recursive':
            check(sha(control)==score['controls'],'causal')
        raw = bytes.fromhex(item['library'])
        entries = [(raw[i],permutation(raw[i+1]+256*raw[i+2])) for i in range(0,len(raw),3)]
        creators,seen,new,foreign = [],set(),set(),set()
        calls = transfers = prior = 0
        by_family = {}
        for task,(h,before,after,state,nodes,hyp) in zip(tasks,item['rows'],strict=True):
            check(prior==before<=after<=len(entries) and hyp<=136,'future access')
            o = task['oracle']
            b = bytes.fromhex(h)
            check(b[0]%8==o['initial'] and b[0]<16,'start')
            cursor = 1
            by_family.setdefault(task['family'],[0,0,0])
            group = by_family[task['family']]
            group[0]+=len(b)
            group[1]+=3*(after-before)
            for col in zip(*o['transition']):
                op = 255
                if b[0]>=8:
                    op = b[cursor]
                    cursor+=1
                if op==255:
                    out = permutation(b[cursor]+256*b[cursor+1])
                    cursor+=2
                elif arm=='compose':
                    check(before==8 and op<136,'donor access')
                    out = paths[op]
                else:
                    ix = op if arm=='exact' else op//8
                    check(ix<before,'unseen definition')
                    mode,c = entries[ix]
                    out = c if mode==2 else [(v+op%8)%8 if mode else v^(op%8) for v in c]
                    calls+=1
                    if creators[ix]!=task['family']:
                        transfers+=1
                        group[2]+=1
                    if col not in known:
                        foreign.add(col)
                        if col not in seen:
                            new.add(col)
                check(tuple(out)==col,'decoded action')
            check(cursor==len(b),'frame')
            seen.update(zip(*o['transition']))
            creators.extend([task['family']]*(after-before))
            prior = after
        check(prior==len(entries),'definitions')
        c,r = curve(item,'deploy'),curve(item,'resume')
        metrics = costs['roles'][arm]
        check(len(metrics)==129,'metrics')
        results[arm] = dict(deploy=c,resume=r,definitions=prior,by_family=by_family,
            calls=calls,cross_family_calls=transfers,outside_initial=len(foreign),first_seen_outside=len(new),
            total_child_wall_s=sum(x[0] for x in metrics)/1e9,compute_ms=sum(x[1] for x in metrics)/1e6,
            cpu_s=sum(x[3] for x in metrics),peak_KiB=max(x[2] for x in metrics),
            ipc=sum(x[4]+x[5] for x in metrics),replay_ms=(score['setup']+sum(map(sum,score['timing'])))/1e6,
            nodes_peak=max(row[4] for row in item['rows']))
    ref = results['recursive']
    packed = [math.ceil(n*(3+4*math.log2(40320))/8) for n in range(1,129)]
    cross = {k:crossover(ref['deploy'],v['deploy']) for k,v in results.items()}
    cross['packed_bound'] = crossover(ref['deploy'],packed)
    cross['resume_rank'] = crossover(ref['resume'],results['rank']['resume'])
    cross['resume_compose'] = crossover(ref['resume'],results['compose']['resume'])
    common = costs['roles']['common']
    check(len(common)==134,'common')
    return dict(arms=results,crossover=cross,common_wall_s=sum(x[0] for x in common)/1e9,
                packed_bound=packed[-1],prefixes={n:[results[a]['deploy'][n-1] for a in ARMS] for n in points})

if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,separators=(',',':')))
