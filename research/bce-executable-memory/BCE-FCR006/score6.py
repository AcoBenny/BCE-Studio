from env6 import worker,check,sha
from judge import reference
import itertools


def grade(p):
    tasks = p['tasks']
    check(len(tasks)==len(p['rows'])==128 and sha(tasks)==p['commit'],'tasks')
    rows = []
    for x,(q,cols,actual,_,_) in zip(tasks,p['rows']):
        o = x['oracle']
        check(q==o['initial'] and list(map(list,zip(*cols)))==o['transition'],'edges')
        def truth(w):
            i = o['initial']
            for j in w:
                i = o['transition'][i][j]
            return i
        gold = bytes(truth(w) for k in range(6) for w in itertools.product(range(4),repeat=k))
        check(bytes.fromhex(actual)==gold and len(gold)==1365,'truth')
        ctrl = reference(x['source'],o) if p['causal'] else None
        rows.append([sha(actual),ctrl])
    return rows

if __name__=='__main__':
    worker(grade)
