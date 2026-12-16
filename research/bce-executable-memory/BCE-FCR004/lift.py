"""Source-only static contraction and exact finite synthesis."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'BCE-FCR003'))
import compiler, wir
from codec import encode, decode, rank, require


def contract(s):
    if s.get('schema') == 'SINT-1':
        return s
    wir.keys(s, {'schema', 'core', 'matrix'})
    core, m = s['core'], s['matrix']
    compiler.source_shape(core)
    require(s['schema'] in ('PRE', 'POST'))
    d = 12 if s['schema'] == 'PRE' else 8
    require(type(m) is list and len(m) == d)
    for row in m:
        require(type(row) is list and len(row) == (d if d==12 else 16) and
                all(type(x) is int and (-16 if d==8 else 0) <= x <= 16 for x in row))
    def mul(a, b):
        return [[sum(x*y for x,y in zip(row,col,strict=True))
                 for col in zip(*b)] for row in a]
    # PRE ReLU(M x) is linear on the nonnegative input cone.
    if d == 12:
        return dict(core, gate_weights=mul(core['gate_weights'], m))
    # POST M ReLU([z,-z]) = M_left z iff paired columns cancel.
    require(all(row[:8] == [-x for x in row[8:]] for row in m))
    left = [row[:8] for row in m]
    return dict(core, transition_weights=mul(left, core['transition_weights']),
                transition_bias=[r[0] for r in mul(left, [[x] for x in core['transition_bias']])])


def propose(q, t):
    candidates = [encode(b'T', [(q,3)]+[(x,3) for row in t for x in row])]
    rejected = []
    if all(len(set(col)) == 8 for col in zip(*t)):
        candidates.append(encode(b'P', [(q,3)]+[(rank(col),16) for col in zip(*t)]))
    else:
        rejected.append('not permutation')
    for a in range(4):
        orbit = [q]
        for _ in range(7):
            orbit.append(t[orbit[-1]][a])
        if len(set(orbit)) != 8:
            rejected.append(['short orbit', a])
            continue
        p = encode(b'C', [(rank(orbit),16)]+[(orbit.index(x),3) for x in t[q]])
        u = decode(p)[1]
        bad = next(((i,j) for i in range(8) for j in range(4) if u[i][j]!=t[i][j]), None)
        if bad is None:
            candidates.append(p)
            break
        rejected.append(['shift witness', a, list(bad)])
    coords, _, log = compiler.factor(t)
    if coords is not None:
        special = next(iter(set(range(4))-set(log[-1]['triple'])))
        orbit = [coords.index(i ^ coords[q]) for i in range(8)]
        f = [orbit.index(t[x][special]) for x in orbit]
        candidates.append(encode(b'F', [(rank(orbit),16),(special,2),(f[0],3)] +
                                 [(f[i]^f[0],3) for i in (1,2,4)]))
    for raw in candidates:
        require(decode(raw) == (q,t))
    return dict(programs={chr(p[0]): p.hex() for p in candidates},
                selected=chr(min(candidates,key=len)[0]), rejected=rejected, gf2=log)


def extract(s, digest):
    require(wir.digest(s) == digest and len(wir.canonical(s)) <= 4194304)
    flat = contract(s)
    r = compiler.extract(flat, wir.digest(flat))
    labels = [flat['outputs'].index(x) for x in r['output_map']]
    t = [[labels[r['rows'][4*labels.index(i)+a]['derived'].index(1)]
          for a in range(4)] for i in range(8)]
    q = labels[flat['initial']]
    return dict(source=digest, normalized=r['source_sha256'], proof=wir.digest(r),
                semantic=wir.digest(['v1', flat['alphabet'], flat['outputs'], q, t]),
                **propose(q,t))


if __name__ == '__main__':
    data = sys.stdin.buffer.read(4194305)
    require(len(data) <= 4194304)
    sys.stdout.buffer.write(wir.canonical(extract(wir.parse(data), sys.argv[1])))
