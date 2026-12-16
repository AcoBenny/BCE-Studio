from env6 import ARMS,sha,check,worker
from grammar import load_library,decode
import time


def replay(p):
    check(set(p)=={'archive','revision'} and sha(p['archive'])==p['revision'],'archive')
    a = p['archive']
    check(a['arm'] in ARMS and len(a['codes'])==128,'contract')
    start = time.perf_counter_ns()
    env = load_library(bytes.fromhex(a['library']),a['arm'])
    setup = time.perf_counter_ns()-start
    results = []
    for h in a['codes']:
        t = time.perf_counter_ns()
        q,cols = decode(bytes.fromhex(h),a['arm'],env)
        rows = list(zip(*cols))
        split = time.perf_counter_ns()
        out = bytearray([q])
        for i in range(341):
            out.extend(rows[out[i]])
        end = time.perf_counter_ns()
        results.append([q,cols,out.hex(),split-t,end-split])
    return dict(setup=setup,results=results)

if __name__=='__main__':
    worker(replay)
