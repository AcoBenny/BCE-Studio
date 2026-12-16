"""Count subexpression sharing and distinct calls in the frozen archive."""
from review6 import read,permutation,sha,check
import json


def measure():
    r = read('recursive')
    check(sha(r)==read('freeze')['arms']['recursive'])
    data = bytes.fromhex(r['library'])
    counts = []
    shared = set()
    for pos in range(0,len(data),3):
        c = permutation(int.from_bytes(data[pos+1:pos+3],'little'))
        nodes = []
        def build(xs):
            d = c[xs[0]]^xs[0]
            bad = next((x for x in xs if c[x]!=d^x),None)
            if bad is None:
                node = ('leaf',d)
            else:
                bit = next(b for b in (1,2,4) if (bad^xs[0])&b)
                l = build([x for x in xs if not x&bit])
                h = build([x for x in xs if x&bit])
                node = l if l==h else ('select',bit,l,h)
            nodes.append(node)
            return node
        build(list(range(8)))
        counts.append([len(nodes),len(set(nodes))])
        shared.update(nodes)
    used = {}
    for h,*_ in r['rows']:
        b = bytes.fromhex(h)
        if b[0]<8:
            continue
        i = 1
        while i<len(b):
            if b[i]!=255:
                used.setdefault(b[i]//8,set()).add(b[i]%8)
            i+=3 if b[i]==255 else 1
    check(len(shared)==r['rows'][-1][4])
    return dict(raw=sum(x for x,y in counts),within=sum(y for x,y in counts),shared=len(shared),
                definitions=len(counts),called=len(used),multi_argument=sum(len(x)>1 for x in used.values()))

if __name__=='__main__':
    print(json.dumps(measure()))
