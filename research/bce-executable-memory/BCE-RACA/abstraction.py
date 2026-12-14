"""DEV008 bounded structural abstraction. All learned templates are provisional.
Native BCE remains the only execution/proof authority. No learned rule insertion.
"""
import structural as R

DIM={'U':(1,0,0),'R':(1,-1,0),'I':(0,1,0),'P':(1,1,0),
     'L':(0,0,1),'W':(0,0,1),'H':(0,0,1),'X':(0,0,1),'Y':(0,0,1),'Z':(0,0,1),
     'AREA':(0,0,2),'VOL':(0,0,3)}
POS={'R','L','W','H'}
MAX_NODES=8
MAX_TRAIN=16
MAX_TEMPLATES=128

def need(ok,msg):
    if not ok: raise ValueError(msg)

def dimensions(out,left,right,op):
    need(out in DIM and left in DIM and right in DIM,'unknown type')
    a,b=DIM[left],DIM[right]
    if op=='mul':d=tuple(x+y for x,y in zip(a,b))
    elif op=='div':d=tuple(x-y for x,y in zip(a,b))
    elif op=='add' and a==b:d=a
    else:raise ValueError('unsupported operation')
    need(d==DIM[out],'dimension mismatch')

def extract(root,cells,schema):
    """Graph from concrete rule bodies, preserving direction, aliasing and types.
    Guard operand order (not body list order) determines canonical graph roles.
    A graph does not certify uniqueness of facts or absence of contrary."""
    by={}
    for cid,b in cells.items():
        if b['kind'] in ('rule','macro'):by.setdefault(b['head'][0],[]).append((cid,b))
    nodes=[];ids={};active=set();rules=[]
    def visit(p):
        need(p not in active,'cycle')
        if p in ids:return ids[p]
        need(len(ids)+len(active)<MAX_NODES,'node cap')
        need(p in schema and len(schema[p])==2 and schema[p][0]=='obj' and schema[p][1] in DIM,'typed role')
        typ=schema[p][1];active.add(p)
        found=by.get(p,[])
        need(len(found)<=1,'alternative derivation')
        if not found:node={'type':typ,'op':'input','args':[]}
        else:
            cid,b=found[0];h=b['head'];body=b['body'];g=b['guards']
            need(b['kind']=='rule' and len(h)==3 and h[1].startswith('?') and h[2].startswith('?')
                 and h[1]!=h[2] and len(body)==2 and len(g)==1 and len(g[0])==6,'unsupported structure')
            need(all(len(a)==3 and a[1]==h[1] and a[2].startswith('?') and a[2]!=h[1] for a in body),'binding shape')
            env={a[2]:a[0] for a in body}
            need(len(env)==2,'shared variable alias')
            calc,op,out,x,y,z=g[0]
            need(calc=='calc' and out==typ and z==h[2] and z not in env and {x,y}==set(env),'guard binding')
            left,right=env[x],env[y]
            need(left in schema and right in schema,'unknown input role')
            dimensions(typ,schema[left][1],schema[right][1],op)
            node={'type':typ,'op':op,'args':[visit(left),visit(right)]}
            rules.append(cid)
        active.remove(p)
        ids[p]=len(nodes);nodes.append(node)
        return ids[p]
    top=visit(root)
    need(nodes[top]['op']!='input','no derived output')
    return {'nodes':nodes,'root':top,'roles':{str(i):p for p,i in ids.items()},
            'rule_ids':sorted(rules)}

def concrete(graph):
    return {'nodes':graph['nodes'],'root':graph['root']}

def skeleton(graph):
    return [(n['op'],tuple(n['args'])) for n in graph['nodes']]

def typed_lgg(a,b):
    """First-order least-general type pattern on the same ordered DAG skeleton.
    A repeated mismatch pair reuses its variable. No topology wildcard,
    operator weakening or commutativity assumption."""
    if a['root']!=b['root'] or skeleton(a)!=skeleton(b):return None
    variables={};nodes=[]
    for x,y in zip(a['nodes'],b['nodes'],strict=True):
        tx,ty=x['type'],y['type']
        if tx==ty:t=tx
        else:
            pair=(tx,ty)
            if pair not in variables:variables[pair]='?T'+str(len(variables))
            t=variables[pair]
        nodes.append({'type':t,'op':x['op'],'args':x['args']})
    return {'nodes':nodes,'root':a['root']}

def match(pattern,graph):
    if pattern['root']!=graph['root'] or skeleton(pattern)!=skeleton(graph):return False
    env={}
    for a,b in zip(pattern['nodes'],graph['nodes'],strict=True):
        x,y=a['type'],b['type']
        if x.startswith('?'):
            if x in env and env[x]!=y:return False
            env[x]=y
        elif x!=y:return False
    return True

def motif(graph,i):
    n=graph['nodes'][i];need(n['op']!='input','not a rule motif')
    ids={};nodes=[];args=[]
    for j in n['args']:
        if j not in ids:
            ids[j]=len(nodes);nodes.append({'type':graph['nodes'][j]['type'],'op':'input','args':[]})
        args.append(ids[j])
    nodes.append({'type':n['type'],'op':n['op'],'args':args})
    return {'nodes':nodes,'root':len(nodes)-1}

def unique(items):
    return list({R.identity(x):x for x in items}.values())

def patterns(graphs):
    base=unique(graphs);out=list(base);work=0
    for i,a in enumerate(base):
        for b in base[i+1:]:
            work+=1
            g=typed_lgg(a,b)
            if g is not None:out.append(g)
    out=unique(out);need(len(out)<=MAX_TEMPLATES,'template cap')
    return out,work

def learn(observations):
    """Only verified positive training witnesses are accepted by harness.
    No test graph, label or target template is supplied to this function."""
    need(0<len(observations)<=MAX_TRAIN,'training cap')
    full=[concrete(o['graph']) for o in observations]
    local=[motif(o['graph'],i) for o in observations for i,n in enumerate(o['graph']['nodes']) if n['op']!='input']
    whole,w=patterns(full);parts,v=patterns(local)
    prefixes={}
    # Content-addressed abstract local subgraphs, not a bypass of native proof.
    for p in parts:prefixes[R.identity(p)]=p
    return {'format':'raca-abstraction-v1','canonical':unique(full),'whole':whole,'parts':parts,
            'interned':prefixes,'training':observations,'pair_checks':w+v}

def classify(model,graph,arm):
    if graph is None:return {'transfer':False,'reason':'unsupported graph','checks':0}
    checks=0
    for p in model['canonical'] if arm in ('canonical','no_transfer') else model['whole']:
        checks+=1
        if match(p,graph):return {'transfer':True,'reason':'whole template','checks':checks,'template':R.identity(p)}
    if arm in ('composed_anti','raca','no_refine'):
        used=[]
        for i,n in enumerate(graph['nodes']):
            if n['op']=='input':continue
            local=motif(graph,i);found=None
            for p in model['parts']:
                checks+=1
                if match(p,local):found=R.identity(p);break
            if found is None:return {'transfer':False,'reason':'unmatched motif','checks':checks}
            used.append(found)
        if used:return {'transfer':True,'reason':'composed template','checks':checks,'templates':used}
    return {'transfer':False,'reason':'no template','checks':checks}
