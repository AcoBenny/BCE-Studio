"""Public archive continuity, custody rehearsal and fixture reference."""
import io, json, zipfile, random, itertools, hashlib, sys
from pathlib import Path
OLD = Path(__file__).resolve().parent.parent/'BCE-FCR003'
sys.path.insert(0,str(OLD))
import custodian, verifier
from verifier import one, affine, idx, sha, data


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def continuity():
    m = json.loads((OLD/'EVIDENCE_MANIFEST.json').read_bytes())
    raw = b''
    for part in m['parts']:
        b = (OLD/part['name']).read_bytes()
        check(digest(b)==part['sha256'] and len(b)==part['bytes'], 'part')
        raw += b
    check(digest(raw)==m['archive_sha256']=='8a2580486f7a2c51c7e5371d5fae2b130e2dacff1af026bfd9e573583b3ab2e6','archive')
    z = zipfile.ZipFile(io.BytesIO(raw))
    check(len(z.namelist())==len(m['members'])==len(set(z.namelist()))==63,'members')
    replay = causal = 0
    for member in m['members']:
        name = member['path']
        buf = z.read(name)
        check(digest(buf)==member['sha256'] and len(buf)==member['bytes'],'member')
        if name.endswith('_causal.json'):
            rows = json.loads(buf)['rows']
            check(len(rows)==32 and all(r['pass'] is True for r in rows),'legacy causal')
            causal += len(rows)
        if name.endswith('_replay.json'):
            rows = json.loads(buf)['rows']
            oracle = json.loads(z.read(name.rsplit('_',2)[0]+'_oracle.json'))
            words = list(custodian.words(oracle['alphabet']))
            check(len(rows)==1365 and rows==[[list(w),dict(status='OK',value=custodian.oracle_eval(oracle,w))]
                                               for w in words], 'legacy replay')
            replay += len(rows)
    check(replay==16380 and causal==256 and z.read('evidence/unit_tests_final.txt').count(b'... ok')==21,'totals')
    return dict(archive=digest(raw), members=63, recorded_tests=21, replay_checked=replay, causal_recorded=causal)


def commitment(packet, salt):
    check(type(salt) is bytes and len(salt)==32, 'salt')
    return digest(b'FCR004/public/v1\0'+salt+data(packet))


def inspect_freeze(packet, salt, seal, frozen, actual):
    check(commitment(packet,salt)==seal,'commitment')
    check(sha(actual)==frozen,'freeze')
    return 'NOT_BLIND/INDEPENDENT_HOLD'


def expand(s, kind):
    if kind=='PRE':
        # Adjacent pair shear and inverse. Negative weights only after ReLU.
        m = [one(12,i) for i in range(12)]
        for i in range(0,12,2):
            m[i][i+1]=1
        g = [[x if i%2==0 else x-row[i-1] for i,x in enumerate(row)] for row in s['gate_weights']]
        core = dict(s,gate_weights=g)
    else:
        # Project to a signed difference basis, split signs, integrate.
        v = s['transition_weights']
        core = dict(s,transition_weights=[v[0]]+[[x-y for x,y in zip(v[i],v[i-1])] for i in range(1,8)])
        m = [[int(j<=i) for j in range(8)]+[-int(j<=i) for j in range(8)] for i in range(8)]
    return dict(schema=kind,core=core,matrix=m)


def fixtures():
    for family, variant in itertools.product(('LUT','STRUCT','CYCLE'),'AB'):
        s,o = custodian.make_public('LUT' if family=='CYCLE' else family,variant)
        if family=='CYCLE':
            steps = (1,2,3,5) if variant=='A' else (7,3,4,2)
            o = dict(o, family=family, transition=[[(i+x)%8 for x in steps] for i in range(8)])
            s = custodian.compile_fixture(o,random.Random('FCR004'+variant))
        for suffix, graph in [('',s),('_S',custodian.symmetry(s))]:
            for kind in ('PRE','POST'):
                yield family+variant+suffix+'_'+kind, expand(graph,kind), o


def reference(s,o):
    c,m = s['core'],s['matrix']
    def gates(i,j):
        x = one(8,i)+one(4,j)
        if s['schema']=='PRE':
            x = [max(0,v) for v in affine(m,[0]*12,x)]
        return [max(0,v) for v in affine(c['gate_weights'],c['gate_bias'],x)]
    def downstream(h):
        z = affine(c['transition_weights'],c['transition_bias'],h)
        if s['schema']=='POST':
            z = affine(m,[0]*8,[max(0,v) for v in z+[-x for x in z]])
        return z
    names = [verifier.source_output(c,i) for i in range(8)]
    check(len(set(names))==8 and names[c['initial']]==o['output_map'][o['initial']],'outputs')
    labels = [o['outputs'].index(x) for x in names]
    table = [[None]*4 for _ in range(8)]
    controls = []
    for i,j in itertools.product(range(8),range(4)):
        h = gates(i,j)
        live = [k for k in range(len(h)) if any(r[k] for r in c['transition_weights'])]
        dead = next(k for k in range(len(h)) if k not in live)
        knock = [0 if k in live and v else v for k,v in enumerate(h)]
        rescue = [h[k] if k in live else v for k,v in enumerate(knock)]
        placebo = h.copy()
        placebo[dead]+=1
        inactive = next(k for k in live if not h[k])
        control = h.copy()
        control[inactive]=0
        def target(q):
            return names.index(o['output_map'][o['transition'][o['output_map'].index(names[q])][j]])
        clean = target(i)
        donor = target((i+1)%8)
        observed = [downstream(v) for v in (h,knock,rescue,placebo,control,gates((i+1)%8,j))]
        check(clean!=donor and observed==[one(8,clean),[0]*8]+[one(8,clean)]*3+[one(8,donor)],'intervention')
        table[labels[i]][j]=labels[idx(observed[0])]
        controls.append([i,j,clean,donor,sha(observed)])
    return (labels[c['initial']],table),controls
