"""Post-run accounting on frozen results. No changes to the learner."""
from review6 import read,verify,draw,ARMS,check,permutation,sha
import json,time,hashlib


def mixed_pack(rankrows):
    n = 0
    count = 1
    for row in rankrows:
        b = bytes.fromhex(row[0])
        check(len(b)==9 and b[0]<8)
        n = n*8+b[0]
        count *= 8
        for i in range(1,9,2):
            n = n*40320+int.from_bytes(b[i:i+2],'little')
            count *= 40320
    return n.to_bytes(((count-1).bit_length()+7)//8,'big')


def unpack(buf,count):
    n = int.from_bytes(buf,'big')
    rows = []
    for _ in range(count):
        cols = []
        for _ in range(4):
            n,k = divmod(n,40320)
            cols.append(permutation(k))
        n,q = divmod(n,8)
        rows.append((q,list(reversed(cols))))
    check(n==0,'overflow')
    return list(reversed(rows))


def account():
    tasks = draw(read('opening')['seed'])
    rank = read('rank')['rows']
    rec = read('recursive')
    check(sha(rec)==read('freeze')['arms']['recursive'])
    t = time.perf_counter_ns()
    packed = mixed_pack(rank)
    split = time.perf_counter_ns()
    ms = unpack(packed,len(tasks))
    decoded = time.perf_counter_ns()
    hashes = []
    for (q,cols),task in zip(ms,tasks,strict=True):
        table = list(map(list,zip(*cols)))
        check(q==task['oracle']['initial'] and table==task['oracle']['transition'])
        rows = bytearray([q])
        for i in range(341):
            rows.extend(table[rows[i]])
        hashes.append(sha(rows.hex()))
    check(sha(hashes)==read('score_rank')['truth'])
    lib = bytes.fromhex(rec['library'])
    calls = {}
    combos = {}
    creator = []
    collapsed = []
    for task,(code,before,after,*_) in zip(tasks,rec['rows'],strict=True):
        f = task['family']
        entries = {}
        for j in range(before):
            mode = lib[3*j]
            base = permutation(int.from_bytes(lib[3*j+1:3*j+3],'little'))
            for a in range(8):
                col = tuple(v^a if mode==0 else (v+a)%8 for v in base)
                entries.setdefault(col,j)
        hits = [entries[c] for c in zip(*task['oracle']['transition']) if c in entries]
        calls.setdefault(f,[0,0,0])
        calls[f][0]+=len(hits)
        calls[f][1]+=sum(creator[j]!=f for j in hits)
        if len(code)==18:
            calls[f][2]+=len(hits)
        combos.setdefault(f,[]).append(len(hits))
        creator.extend([f]*(after-before))
        check(len(code)//2==min(9,13-2*len(hits)),'framing')
        collapsed.append(9-len(code)//2)
    return dict(packed_bytes=len(packed),packed_sha256=hashlib.sha256(packed).hexdigest(),
                pack_ns=split-t,unpack_ns=decoded-split,rank_words=len(tasks)*1365,
                available_cross_discarded=calls,gross_saved=sum(collapsed),library_bytes=len(lib),
                mixed_hits=combos['mix'],identical_codes=all(a[0]==b[0] for a,b in
                zip(rec['rows'],read('canonical')['rows'],strict=True)))

if __name__=='__main__':
    print(json.dumps(account(),sort_keys=True))
