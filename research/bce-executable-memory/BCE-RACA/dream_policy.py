"""DEV007: finite adaptive replay policy. Derived observations, never answer authority."""
import random
import structural as R
import executable_catalog as E

ARMS=('direct','indexed','ondemand','uniform','adaptive')
ROOTS_MAX=2
MAX_HISTORY=64

def need(ok,msg):
    if not ok: raise ValueError(msg)

def fresh():
    return {'history':{},'records':{},'prefixes':{},'decisions':[]}

def reset_revision(state,binding):
    # Historical cost observations are hints only. Exact records never cross revision.
    state['records']={}
    state['prefixes']={}
    state['binding']=binding
    state['decisions']=[]

def remember(state,root,group):
    need(group['complete'] and group['binding']==state['binding'],'Unbound observation')
    if group['compiled']:
        rec=E.capture(group['binding'],group)
        state['records'][root]=rec
        # Intern exact ordered prefixes shared by descriptors. No claim that an
        # arbitrary prefix is an independent executable/proof; native recertifies.
        steps=rec['descriptor']['steps']
        parent=None
        for step in steps:
            body={'parent':parent,'step':step}
            key=R.identity(body)
            state['prefixes'][key]=body
            parent=key
    elif group['fallback_reason'] is not None:
        state['records'][root]={'format':R.FORMAT,'kind':'plan-exception','authority':False,
            'binding':group['binding'],'root':root,'reason':group['fallback_reason']}
    need(len(state['records'])<=ROOTS_MAX and len(state['prefixes'])<=16,'Derived state cap')

def route(state,arm,root):
    if arm=='direct':return 'direct',None
    if arm=='indexed':return 'indexed',None
    rec=state['records'].get(root)
    if rec and rec.get('binding')==state['binding']:
        if rec['kind']=='plan-exception':
            return 'direct',None
        if rec['kind']=='executable-plan':
            return 'plan',rec['descriptor']
    return 'plan',None

def select(state,arm,roots,episode,seed):
    """Same one-attempt allowance for uniform and adaptive.
    Prior observed query groups only; no future labels or query order.
    Positive replay cannot save recertification and gets no projected saving.
    """
    if arm not in ('uniform','adaptive'):return None,{'reason':'no-replay-baseline'}
    need(len(roots)<=ROOTS_MAX,'Root cap')
    if arm=='uniform':
        root=random.Random(seed+episode).choice(sorted(roots))
        return root,{'reason':'uniform','root':root}
    if episode==0:
        root=sorted(roots)[0]
        return root,{'reason':'one bounded cold exploration','root':root}
    candidates=[]
    for root in sorted(roots):
        h=state['history'].get(root)
        if not h or not h['observations']:continue
        # Observed compile/fallback overhead vs actual replay cost. No positive
        # result caching, and no free assumption about future reuse.
        negative=h['negative']/h['observations']
        benefit=negative*h['groups']*h['mean_overhead']
        cost=h['mean_probe_upper']
        candidates.append({'root':root,'predicted_saving':benefit,'predicted_cost':cost,
                           'net':benefit-cost})
    if not candidates:return None,{'reason':'no evidence','candidates':[]}
    best=max(candidates,key=lambda x:(x['net'],x['root']))
    return (best['root'] if best['net']>0 else None),{'reason':'positive forecast' if best['net']>0 else 'no positive forecast',
                                                        'candidates':candidates}

def update_history(state,observed):
    # Only current episode's actual task observations; replay is not a future-use count.
    # On a direct exception route the prior witnessed negative certificate remains
    # an exact revision-specific label, not a new verification of generality.
    for root,groups in observed.items():
        cert=[g for g in groups if g['mode']=='plan']
        if not cert:
            # Do not extrapolate new cost estimates from absent observations.
            continue
        negatives=[g for g in cert if not g['compiled']]
        h={'observations':len(cert),'negative':len(negatives),'groups':len(groups),
           'mean_overhead':sum(g['compile_work']+len(g['rows']) for g in negatives)/max(1,len(negatives)),
           # One probe conservatively costs a whole observed group, not just compile.
           'mean_probe_upper':sum(g['work'] for g in cert)/len(cert)}
        state['history'][root]=h
    need(len(state['history'])<=MAX_HISTORY,'History cap')

def snapshot(state):
    payload={'format':R.FORMAT,'kind':'dream-state','authority':False,'binding':state['binding'],
             'history':state['history'],'records':state['records'],'prefixes':state['prefixes'],
             'decisions':state['decisions']}
    need(len(R.canonical(payload))<=R.MAX_BYTES,'Dream state cap')
    return payload

def reload(path,binding):
    s=R.read_catalog(path,binding)
    need(s['kind']=='dream-state' and len(s['records'])<=ROOTS_MAX and len(s['prefixes'])<=16,
         'Dream state shape')
    for root,record in s['records'].items():
        need(record['authority'] is False and record['binding']==binding,'Stale record')
        if record['kind']=='executable-plan':
            d=record['descriptor']
            need(d['root']==root and record['symbol']==R.identity(d),'Descriptor identity')
            parent=None
            for step in d['steps']:
                body={'parent':parent,'step':step}; key=R.identity(body)
                need(s['prefixes'].get(key)==body,'Broken recursive reference')
                parent=key
        else:
            need(record['kind']=='plan-exception' and record['root']==root,'Exception shape')
    # A self-authored valid hash is not authority. Positive records still require
    # native expected-descriptor recertification; negative can only choose exact direct.
    return s
