"""Bounded decoder and replay. No source or expected answers."""
from common import check, worker, sha
import codec, itertools, time

def decode(h,bank):
    raw = bytes.fromhex(h)
    check(1<=len(raw)<=62,'length')
    if raw[:1]!=b'R':
        check(raw[:1] in (b'P',b'T'),'opcode')
        return codec.decode(raw)
    check(len(raw)>=6 and raw[1]<8,'header')
    stream = iter(raw[2:])
    def node(depth):
        check(depth<=3,'depth')
        op = next(stream,-1)
        if 0<=op<16:
            return [i^op if op<8 else (i+op)%8 for i in range(8)]
        if 16<=op<=18:
            pair = [node(depth+1),node(depth+1)]
            return [pair[(i>>(op-16))&1][i] for i in range(8)]
        if 168<=op<216:
            bit,k = divmod(op-168,16)
            domain = [x for x in range(8) if not x&(1<<bit)]
            return [i ^ domain[k%4 if i&(1<<bit) else k//4] for i in range(8)]
        if op==255:
            b = bytes(itertools.islice(stream,2))
            check(len(b)==2,'literal')
            return codec.unrank(int.from_bytes(b,'little'))
        check(32<=op<168 and len(bank)==8,'reference')
        if op<40:
            path = [op-32]
        elif op<104:
            path = divmod(op-40,8)
        else:
            path = [(op-104)//16,(op-104)//4%4,(op-104)%4]
        col = list(range(8))
        for a in path:
            col = [bank[a][i] for i in col]
        return col
    cols = [node(0) for _ in range(4)]
    check(next(stream,None) is None,'trailing')
    return raw[1],list(map(list,zip(*cols)))

def replay(p):
    check(sha(p['bank'])==p['revision'],'revision')
    result = {}
    items = sorted(p['programs'].items())
    k = p.get('order',0)%len(items)
    for arm,h in items[k:]+items[:k]:
        start = time.perf_counter_ns()
        q,t = decode(h,p['bank'] if arm in ('warm','dictionary','composition') else [])
        check(all(sorted(c)==list(range(8)) for c in zip(*t)),'not permutation')
        split = time.perf_counter_ns()
        out = bytearray([q])
        for i in range(341):
            out.extend(t[out[i]])
        end = time.perf_counter_ns()
        result[arm] = [q,t,out.hex(),split-start,end-split]
    return result

if __name__=='__main__':
    worker(replay)
