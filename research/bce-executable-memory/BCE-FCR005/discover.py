"""No generator, oracle, replay or evaluator imports."""
from common import worker, check, sha
import itertools
import lift, codec, wir


def learn(p):
    s,bank = p['source'],p['bank']
    check(set(p)=={'source','bank','digest','revision'} and sha(s)==p['digest']
          and sha(bank)==p['revision'],'binding')
    check(len(bank) in (0,8) and all(sorted(c)==list(range(8))
          and all(type(v) is int for v in c) for c in bank),'bank')
    if s['schema']=='BOTH':
        wir.keys(s,{'schema','core','left','right'})
        core = lift.contract(dict(schema='POST',core=s['core'],matrix=s['right']))
        s = dict(schema='PRE',core=core,matrix=s['left'])
    r = lift.extract(s,sha(s))
    q,t = codec.decode(bytes.fromhex(r['programs']['T']))
    check('P' in r['programs'],'permutation domain')
    table = bytes.fromhex(r['programs']['P'])
    log = []
    def refine(col,states):
        # A local rule is proposed using the first state only.
        i = states[0]
        for op in (i^col[i],8+(col[i]-i)%8):
            bad = next((j for j in states if (j^op if op<8 else (j+op)%8)!=col[j]),None)
            if bad is None:
                return bytes([op])
            log.append([op,i,bad,col[bad]])
        # Split on a bit separating witness and anchor. Strict descent.
        bit = ((i^bad)&-(i^bad)).bit_length()-1
        return bytes([16+bit])+b''.join(refine(col,[j for j in states if j>>bit&1==v])
                                        for v in (0,1))
    cols = list(zip(*t))
    def literal(c):
        return b'\xff'+codec.rank(c).to_bytes(2,'little')
    def pack(options):
        return min([table,b'R'+bytes([q])+b''.join(options)],key=len).hex()
    trees = [refine(c,list(range(8))) for c in cols]
    def compact(tree):
        # A two-leaf XOR split preserving the selector bit has 3*4*4 forms.
        if len(tree)==3:
            bit = tree[0]-16
            domain = [x for x in range(8) if not x&(1<<bit)]
            if tree[1] in domain and tree[2] in domain:
                return bytes([168+16*bit+4*domain.index(tree[1])+domain.index(tree[2])])
        return tree
    expanded = trees
    trees = list(map(compact,trees))
    literals = list(map(literal,cols))
    out = {'P':table.hex(),'T':r['programs']['T'],
           'cold':pack([min(a,b,key=len) for a,b in zip(trees,literals)])}
    # Enumerate programs without looking at task IDs or labels.
    proposals = {}
    count = 0
    for depth in (1,2,3):
        for path in itertools.product(range(min(len(bank),4 if depth==3 else 8)),repeat=depth):
            v = tuple(range(8))
            for a in path:
                v = tuple(bank[a][i] for i in v)
            proposals.setdefault(v,32+count)
            count+=1
    exact,adaptive,composed = [],[],[]
    for c,lit,tree in zip(cols,literals,trees):
        token = proposals.get(c,255)
        exact.append(bytes([token]) if token<40 else lit)
        composed.append(bytes([token]) if token<255 else lit)
        adaptive.append(min([bytes([token]) if token<255 else lit,tree,lit],key=len))
    out.update(composition=pack(composed),dictionary=pack(exact),warm=pack(adaptive))
    check(count+len(log)+8<=256,'search cap')
    return dict(binding=p['digest'],revision=p['revision'],programs=out,failures=log,
                proposals=count,proof=r['proof'],trees=[x.hex() for x in expanded])

if __name__=='__main__':
    worker(learn)
