"""Generator only. Random secret is disclosed for audit after freezing."""
from common import worker, check
from audit import expand
import custodian, random

def generate(seed):
    rng = random.Random(bytes.fromhex(seed))
    def perm():
        return rng.sample(range(8),8)
    def cycle():
        order = perm()
        return [order[(order.index(i)+1)%8] for i in range(8)]
    def compose(*ps):
        out = list(range(8))
        for p in ps:
            out = [p[i] for i in out]
        return out
    def piece():
        bit = 1<<rng.randrange(3)
        mask = [i for i in range(8) if not i&bit]
        a,b = rng.sample(mask,2)
        return [i^(a if i&bit else b) for i in range(8)]
    bank, tasks = [], []
    for i in range(10):
        if i<2:
            cols = [cycle(),perm(),perm(),perm()]
            bank.extend(cols)
            kind = 'donor'
        elif i<6:
            # One generator guarantees reachability. Compose across donors.
            cols = [bank[4*(i%2)],compose(bank[i-2],bank[i+2]),
                    compose(bank[i+2],bank[(i+1)%4]),compose(*rng.sample(bank[:4],3))]
            rng.shuffle(cols)
            kind = 'composed'
        elif i<8:
            cols = [cycle(),piece(),piece(),piece()]
            kind = 'piecewise'
        else:
            cols = [cycle(),perm(),perm(),perm()]
            kind = 'unrelated'
        o = dict(alphabet=list('uvwx'),outputs=['k'+str(j) for j in range(8)],
                 initial=rng.randrange(8),transition=list(map(list,zip(*cols))),
                 output_map=['k'+str(j) for j in range(8)])
        base = custodian.compile_fixture(o,rng)
        pre = expand(base,'PRE')
        post = expand(custodian.symmetry(base),'POST')
        nested = expand(expand(custodian.compile_fixture(o,rng),'PRE')['core'],'POST')
        both = dict(schema='BOTH',core=nested['core'],left=pre['matrix'],right=nested['matrix'])
        tasks.append(dict(kind=kind,oracle=o,views=[pre,post,both]))
    check(len({str(t['oracle']['transition']) for t in tasks})==10,'duplicate task')
    return tasks

if __name__=='__main__':
    worker(generate)
