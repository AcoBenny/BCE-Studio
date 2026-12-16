from env6 import ARMS,check,sha,worker
from grammar import norm,load_library,expand_call
import codec


def train(p):
    check(set(p)=={'arm','machine','state','revision'} and sha(p['state'])==p['revision'],'revision')
    arm,state = p['arm'],p['state']
    check(arm in ARMS and set(state)=={'library','pending','n'},'arm')
    lib = bytes.fromhex(state['library'])
    pending,n = state['pending'],state['n']
    check(0<=n<128 and len(pending)<=1024,'budget')
    m = p['machine']
    check(set(m)=={'q','cols'} and len(m['cols'])==4 and type(m['q']) is int and 0<=m['q']<8,'machine')
    cols = m['cols']
    check(all(sorted(c)==list(range(8)) and all(type(x) is int for x in c) for c in cols),'permutation')
    env = load_library(lib,arm)
    index = {}
    if arm=='compose' and n>=2:
        for i in range(136):
            index.setdefault(tuple(expand_call(i,arm,env)),i)
    elif arm=='exact':
        index = {tuple(c):i for i,(_,c,_) in enumerate(env[0])}
    elif arm in ('canonical','recursive'):
        for i in range(8*len(env[0])):
            index.setdefault(tuple(expand_call(i,arm,env)),i)
    def rank(c):
        return codec.rank(c).to_bytes(2,'little')
    raw = bytes([m['q']])+b''.join(map(rank,cols))
    mixed = bytes([8+m['q']])+b''.join(bytes([index[tuple(c)]]) if tuple(c) in index
                                         else b'\xff'+rank(c) for c in cols)
    code = min(raw,mixed,key=len)
    # No current-task promotion can affect current-task evaluation.
    additions = []
    if arm=='compose' and n<2:
        additions = [b'\x02'+rank(c) for c in cols]
    if arm in ('exact','canonical','recursive'):
        modes = [2] if arm=='exact' else [0,1]
        cap = 128 if arm=='exact' else 16
        existing = {lib[k:k+3] for k in range(0,len(lib),3)}
        for c in cols:
            if tuple(c) in index or len(existing)>=cap:
                continue
            for mode in modes:
                key = bytes([mode])+rank(c if mode==2 else norm(c,mode))
                if key in existing:
                    break
                first = pending.get(key.hex())
                if first is None:
                    pending[key.hex()] = [n,c[0]]
                elif first[0]<n and (mode==2 or first[1]!=c[0]):
                    existing.add(key)
                    additions.append(key)
                    del pending[key.hex()]
                    break
    lib += b''.join(additions)
    return dict(code=code.hex(),state=dict(library=lib.hex(),pending=pending,n=n+1),
                nodes=len(env[1]),hypotheses=len(index))


if __name__=='__main__':
    worker(train)
