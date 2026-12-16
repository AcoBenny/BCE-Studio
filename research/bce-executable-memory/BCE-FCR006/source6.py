from env6 import worker,check
import random, custodian
from audit import expand


def draw(seed):
    r = random.Random(bytes.fromhex(seed))
    def perm():
        return r.sample(range(8),8)
    def cycle():
        order = perm()
        return [order[(order.index(i)+1)%8] for i in range(8)]
    bases = [perm() for _ in range(12)]
    def shift(k,mode):
        a = r.randrange(8)
        return [x^a if mode==0 else (x+a)%8 for x in bases[k]]
    def product():
        a,b = r.sample(donors,2)
        return [b[i] for i in a]
    tasks, donors = [],[]
    for i in range(128):
        if i<2:
            family = 'seed'
            cols = [cycle(),perm(),perm(),perm()]
            donors.extend(cols)
        else:
            if i<16:
                family = 'A'
                tail = [shift(k,0) for k in range(3)]
            elif i<32:
                family = 'B'
                tail = [shift(k,1) for k in range(3,6)]
            elif i<64:
                family = 'mix'
                tail = [shift(r.randrange(3),0),shift(r.randrange(3,6),1),product()]
            elif i<96:
                family = 'drift'
                tail = [shift(k,k%2) for k in r.sample(range(6,12),3)]
            else:
                family = 'noise'
                tail = [perm(),perm(),perm()]
            cols = [cycle()]+tail
            r.shuffle(cols)
        oracle = dict(alphabet=list('uvwx'),outputs=['k'+str(j) for j in range(8)],
                      initial=r.randrange(8),transition=list(map(list,zip(*cols))),
                      output_map=['k'+str(j) for j in range(8)])
        base = custodian.compile_fixture(oracle,r)
        if i%3==2:
            pre = expand(base,'PRE')
            post = expand(pre['core'],'POST')
            s = dict(schema='BOTH',core=post['core'],left=pre['matrix'],right=post['matrix'])
        else:
            s = expand(base,('PRE','POST')[i%3])
        tasks.append(dict(source=s,oracle=oracle,family=family))
    check(len({str(x['oracle']['transition']) for x in tasks})==128,'duplicate')
    return tasks


if __name__=='__main__':
    worker(draw)
