"""Post-run cross-check using direct arithmetic. No compiler or codec imports."""
import json, sys
from pathlib import Path
from audit import check, digest, sha, fixtures, reference, custodian, commitment, continuity


def permutation(n):
    check(0<=n<40320,'permutation rank')
    perm = []
    for radix in range(1,9):
        n,k = divmod(n,radix)
        perm = [k]+[v+int(v>=k) for v in perm]
    return perm


def confirm(h,start,t):
    b = bytes.fromhex(h)
    tag = chr(b[0])
    check(len(b)==dict(P=10,T=14,C=5,F=5)[tag],'size')
    x = int.from_bytes(b[1:],'little')
    if tag in 'PT':
        check(x%8==start,'start')
        x >>= 3
        if tag=='P':
            check(x<2**64,'P padding')
            for j in range(4):
                check(permutation(x//65536**j%65536)==[row[j] for row in t],'P')
        else:
            check(x==sum(v*8**(4*i+j) for i,row in enumerate(t) for j,v in enumerate(row)),'T')
        return
    orbit = permutation(x%65536)
    check(start==orbit[0],'orbit')
    x >>= 16
    check(x<(4096 if tag=='C' else 16384),'padding')
    for i,src in enumerate(orbit):
        for j,dst in enumerate(t[src]):
            if tag=='C':
                z = (i+x//8**j%8)%8
            elif j!=x%4:
                z = i ^ (1 << [a for a in range(4) if a!=x%4].index(j))
            else:
                z = 0
                for bit in range(3):
                    coeff = [(x>>(2+3*k+bit))&1 for k in range(4)]
                    z += ((coeff[0]+sum(coeff[k+1]*((i>>k)&1) for k in range(3)))%2)<<bit
            check(orbit[z]==dst,'structure')


def main(root):
    buf = (root/'frozen.json').read_bytes()
    reports = json.loads(buf)
    d = json.loads((root/'receipt.json').read_bytes())
    check(d['frozen']==digest(buf)==sha(reports) and d['inherited']==continuity(),'root')
    cases = list(fixtures())
    check(d['public_seal']==commitment([[n,sha(s),sha(o)] for n,s,o in cases],bytes(range(32))),'seal')
    check(len(reports)==len(cases)==24,'cases')
    seen = {}
    count = 0
    for (n,s,o),row in zip(cases,d['results'],strict=True):
        r = reports[n]
        check(row['name']==n and r['source']==sha(s),'identity')
        (q,t),ctrl = reference(s,o)
        check(sha(ctrl)==row['controls'] and row['controls_pass']==len(ctrl)==32,'controls')
        truth = bytes(o['outputs'].index(custodian.oracle_eval(o,w)) for w in custodian.words(o['alphabet']))
        check(digest(truth)==row['gold'] and len(truth)==row['words']==1365 and row['long']==1280,'oracle')
        key = sha(['v1',o['alphabet'],o['outputs'],q,t])
        check(key==r['semantic'] and row['reused']==(key in seen),'revision')
        expected = {'T','P'} | ({'F'} if n.startswith('STRUCT') else {'C'} if n.startswith('CYCLE') else set())
        check(set(row['bytes'])==set(r['programs'])==expected,'arms')
        for tag,h in r['programs'].items():
            check(chr(int(h[:2],16))==tag and len(h)==2*row['bytes'][tag],'format')
            confirm(h,q,t)
            count+=1
        raw = bytes.fromhex(r['programs'][r['selected']])
        check(len(raw)==min(row['bytes'].values()) and seen.setdefault(key,raw)==raw,'store')
    check(count==64 and len(seen)==6 and sum(map(len,seen.values()))==d['unique_bytes']==40,'total')
    print('PASS 24 source bindings, 64 finite program checks, 6 semantic revisions. Same-author only.')


if __name__=='__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent)
