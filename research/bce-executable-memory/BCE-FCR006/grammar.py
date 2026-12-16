"""One-byte operator calls. Normal forms are data, not privileged labels."""
from env6 import check
import codec,itertools


def norm(c,m):
    return tuple(x^c[0] if m==0 else (x-c[0])%8 for x in c)


def factor(col,pool):
    # Top down: try a local XOR leaf, split on a contradictory input.
    # Bottom up: collapse equivalent branches, intern shared subprograms.
    def visit(states):
        first = states[0]
        delta = first ^ col[first]
        bad = next((i for i in states if i^delta!=col[i]),None)
        if bad is None:
            node = (delta,)
        else:
            bit = ((first^bad)&-(first^bad)).bit_length()-1
            children = [visit([i for i in states if i>>bit&1==v]) for v in (0,1)]
            if children[0]==children[1]:
                return children[0]
            node = (bit,*children)
        return pool.setdefault(node,len(pool))
    return visit(list(range(8)))


def execute(nodes,root,i):
    for _ in range(4):
        n = nodes[root]
        if len(n)==1:
            return i^n[0]
        root = n[1+(i>>n[0]&1)]
    raise ValueError('depth')


def load_library(raw,arm):
    check(len(raw)%3==0 and len(raw)<=3*(128 if arm=='exact' else 16),'bank size')
    entries, pool = [],{}
    for k in range(0,len(raw),3):
        m = raw[k]
        col = codec.unrank(int.from_bytes(raw[k+1:k+3],'little'))
        check((arm in ('recursive','canonical') and m<2 and col[0]==0) or
              (arm in ('compose','exact') and m==2),'type')
        root = factor(col,pool) if arm=='recursive' else None
        entries.append((m,col,root))
    return entries,list(pool)


def expand_call(op,arm,env):
    entries,nodes = env
    if arm=='compose':
        check(len(entries)==8 and op<136,'path')
        if op<8:
            path = [op]
        elif op<72:
            path = divmod(op-8,8)
        else:
            path = [(op-72)//16,(op-72)//4%4,(op-72)%4]
        col = list(range(8))
        for a in path:
            col = [entries[a][1][i] for i in col]
        return col
    if arm=='exact':
        check(op<len(entries),'exact index')
        return entries[op][1]
    ix,a = divmod(op,8)
    check(ix<len(entries),'definition')
    m,col,root = entries[ix]
    if arm=='recursive':
        col = [execute(nodes,root,i) for i in range(8)]
    return [x^a if m==0 else (x+a)%8 for x in col]


def decode(buf,arm,env):
    check(len(buf)>=1 and buf[0]<16,'header')
    if buf[0]<8:
        check(len(buf)==9,'rank length')
        return buf[0],[codec.unrank(int.from_bytes(buf[i:i+2],'little')) for i in range(1,9,2)]
    check(arm!='rank' and 5<=len(buf)<9,'mixed length')
    it = iter(buf[1:])
    cols = []
    for _ in range(4):
        op = next(it,-1)
        check(op>=0,'truncated')
        if op==255:
            b = bytes(itertools.islice(it,2))
            check(len(b)==2,'short rank')
            cols.append(codec.unrank(int.from_bytes(b,'little')))
        else:
            cols.append(expand_call(op,arm,env))
    check(next(it,None) is None,'trailing')
    return buf[0]-8,cols
