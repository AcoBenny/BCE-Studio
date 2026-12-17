"""C2 bounded, goal-directed executable evidence. Authored packets, not neural cells."""
from collections import defaultdict, deque
from fractions import Fraction
import hashlib
import json
import sqlite3
import time
from pathlib import Path
import cer_foundation as cer
import cognitive_ops as c1

MAX_BYTES = 262144
MAX_RULES = 128
MAX_CLUES = 256
MAX_WORK = 20000

def require(ok, message):
    if not ok:
        raise ValueError(message)

def token(v):
    require(type(v) is str and 0 < len(v) <= 64, 'identifier')
    return v

def value(unit, raw):
    token(unit)
    require(type(raw) in (str, int) and len(str(raw)) <= 48, 'value')
    if unit == 'state8':
        require(type(raw) is int and 0 <= raw < 8, 'state8')
        return raw
    v = Fraction(raw)
    require(0 <= v <= 10**12 and v.denominator <= 10**12, 'quantity bounds')
    return v

def read_packet(path):
    with Path(path).open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, 'packet bytes')
    return json.loads(raw)

def solve(packet, route='adaptive'):
    """All reachable alternatives checked; no result accepted on budget exhaustion.
    Origins are caller-supplied identities, not authenticated or independent votes.
    Carrier evolves per node; repeated paths never create new origins.
    """
    require(type(packet) is dict and set(packet) == {'goal','clues','rules','operators','budget'}, 'packet fields')
    require(len(c1.canonical(packet)) <= MAX_BYTES, 'packet bytes')
    goal = token(packet['goal'])
    clues, rows, tables, limit = (packet[k] for k in ('clues','rules','operators','budget'))
    require(type(limit) is int and 1 <= limit <= MAX_WORK, 'budget')
    require(type(clues) is list and len(clues) <= MAX_CLUES, 'clue count')
    require(type(rows) is list and len(rows) <= MAX_RULES, 'rule count')
    require(type(tables) is dict and len(tables) <= 32, 'operator count')
    require(route in ('adaptive','carrier','indexed'), 'route')
    work = 0
    start = time.perf_counter_ns()
    metrics = dict(selector=0, producers=0, sparks=0, duplicate_clues=0,
                   propagation=0, peak_agenda=0)
    revision = c1.digest({k:v for k,v in packet.items() if k != 'budget'})
    selected = route
    db = None
    def tick(n=1):
        nonlocal work
        if work + n > limit:
            raise cer.Hold('work budget')
        work += n
    def result(status, **extra):
        return dict(schema='BCE-C2', status=status, route=selected, work=work,
                    revision=revision, metrics=metrics, elapsed_ns=time.perf_counter_ns()-start,
                    admitted_neural_cells=0, **extra)
    try:
        # Validate rule shapes before selecting. C1 compositions cached per path.
        rules = {}
        for r in rows:
            tick()
            require(type(r) is list and len(r)==7, 'rule shape')
            rid,out,unit,args,units,op,param = r
            for k in (rid,out,unit): token(k)
            require(rid not in rules and type(args) is list and type(units) is list
                    and 1 <= len(args) <= 2 and len(args)==len(units), 'rule signature')
            for k in args+units: token(k)
            require(len(set(args))==len(args), 'duplicate argument')
            if op == 'permute':
                require(unit=='state8' and units==['state8'] and type(param) is list
                        and 1 <= len(param)<=16 and all(type(k) is str and k in tables for k in param), 'permutation rule')
            else:
                require('state8' not in [unit]+units, 'mixed type')
                require(param is None or (type(param) in (str,int) and len(str(param))<=48), 'parameter')
                cer.validate(r)
            rules[rid]=r
        for k,t in tables.items():
            tick(8);token(k);c1.permutation(t)
        # Reuse CRC009 principle: choose by metadata, never run both arms in product.
        # Small catalogs use one linear collection; sparse large catalogs use indexed producers.
        if route=='adaptive':
            tick();metrics['selector']=1
            selected='carrier' if len(rows)<=16 else 'indexed'
        heads=defaultdict(list)
        if selected=='carrier':
            for rid,r in rules.items():
                tick();heads[r[1]].append(rid)
            def producers(n): return heads.get(n,())
        else:
            db=sqlite3.connect(':memory:')
            db.execute('create table recipe(head text, id text)')
            db.execute('create index by_head on recipe(head)')
            for rid,r in rules.items():
                tick();db.execute('insert into recipe values (?,?)',(r[1],rid))
            def producers(n):
                return (x[0] for x in db.execute('select id from recipe where head=? order by rowid',(n,)))
        # CER/BCE009 demand refinement: all producers and all conjunctive prerequisites.
        needed=set(); active={}; frontier=deque([goal])
        while frontier:
            tick();n=frontier.popleft()
            if n in needed:continue
            needed.add(n)
            for rid in producers(n):
                tick();metrics['producers']+=1
                r=rules[rid];active[rid]=r;frontier.extend(r[3])
        # Filter by demand, then latest revision per node and origin; preserve equal-revision conflict.
        latest={}
        for clue in clues:
            tick()
            require(type(clue) is list and len(clue)==5,'clue shape')
            n,unit,raw,origin,rev=clue
            token(n);token(origin)
            require(type(rev) is int and 0<=rev<2**31,'revision')
            v=(unit,value(unit,raw))
            if n not in needed:continue
            key=(n,origin)
            old=latest.get(key)
            if old is None or rev>old[0]:latest[key]=(rev,{v})
            elif rev==old[0]:
                if v in old[1]:metrics['duplicate_clues']+=1
                old[1].add(v)
        vals={}; origins=defaultdict(set); proof=defaultdict(list); witness={}; consumers=defaultdict(list)
        agenda=deque();queued=set();fired=set();compiled={}
        def schedule(n):
            if n not in queued:
                agenda.append(n);queued.add(n)
                metrics['peak_agenda']=max(metrics['peak_agenda'],len(agenda))
        def offer(n,v,origin_set,record):
            tick()
            if n in vals and vals[n]!=v:raise Conflict(n)
            new=n not in vals
            vals[n]=v
            delta=origin_set-origins[n]
            origins[n].update(delta)
            if record is not None:
                proof[n].append(record)
                if new:witness[n]=record
            if new or delta:schedule(n)
        for (n,origin),(rev,vs) in sorted(latest.items()):
            if len(vs)!=1:raise Conflict(n)
            offer(n,next(iter(vs)),{origin},dict(origin=origin,revision=rev))
        for rid,r in active.items():
            tick()
            for a in r[3]:consumers[a].append(rid)
        while agenda:
            tick();n=agenda.popleft();queued.remove(n)
            for rid in consumers[n]:
                tick();r=active[rid];_,out,unit,args,units,op,param=r
                if not all(a in vals for a in args):continue
                origin_set=set()
                for a in args:
                    tick(len(origins[a]));origin_set.update(origins[a])
                if rid in fired:
                    # Origin union may grow along an alternative; do not re-execute the operator.
                    delta=origin_set-origins[out]
                    if delta:
                        metrics['propagation']+=len(delta)
                        offer(out,vals[out],delta,None)
                    continue
                require([vals[a][0] for a in args]==units,'input units')
                if op=='permute':
                    key=tuple(param)
                    if key not in compiled:
                        tick(8*(len(param)+1))
                        bank={k:tables[k] for k in dict.fromkeys(param)}
                        compiled[key]=c1.learn(dict(operators=bank,tasks=[param]))['results'][0]['operator']
                    v=c1.evaluate(compiled[key],vals[args[0]][1])
                else:v=cer.apply(r,[vals[a][1] for a in args])
                fired.add(rid);metrics['sparks']+=1
                offer(out,(unit,v),origin_set,dict(rule=rid,parents=args))
        if goal not in vals:return result('UNKNOWN')
        # Trace grounded, deduplicated origin union; parent edges may include cycles
        # (alternate derivations), and are not votes or a standalone acyclic proof.
        stack=[goal];seen=set()
        while stack:
            tick();n=stack.pop()
            if n in seen:continue
            seen.add(n)
            for record in proof[n]:
                tick();stack.extend(record.get('parents',()))
        u,v=vals[goal]
        return result('OK',unit=u,value=v if u=='state8' else str(v),
                      origins=sorted(origins[goal]), proof={n:proof[n] for n in sorted(seen)},
                      witness={n:witness[n] for n in sorted(seen)}, compiled_paths=len(compiled))
    except Conflict as e:
        return result('CONFLICT',node=str(e))
    except (cer.Hold,ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,OverflowError) as e:
        return result('HOLD',reason=str(e))
    finally:
        if db is not None:db.close()

class Conflict(Exception):
    pass

def memory_requests(bindings):
    """Explicit mapping from existing signed BCE facts to a finite state8 input."""
    require(type(bindings) is list and len(bindings)<=16,'memory binding count')
    result=[]
    for b in bindings:
        require(type(b) is dict and set(b)=={'input','seeds','fact'},'memory binding')
        token(b['input']);token(b['fact'])
        require(type(b['seeds']) is list and 1<=len(b['seeds'])<=8,'memory seeds')
        for s in b['seeds']:token(s)
        result.append(dict(seeds=b['seeds'],fact=b['fact'],limit=128))
    return result

def solve_memory(packet,bindings,answers):
    require(len(bindings)==len(answers),'memory answers')
    copied=dict(packet,clues=list(packet['clues']))
    refs=[]
    for binding,answer in zip(bindings,answers):
        if not answer['complete']:
            return dict(schema='BCE-C2',status='HOLD',reason='incomplete memory scope')
        if answer['status']=='contradicted':
            return dict(schema='BCE-C2',status='CONFLICT',node=binding['input'],memory_evidence=answer['evidence'])
        if answer['status'] not in ('supported','refuted','unknown'):
            return dict(schema='BCE-C2',status='HOLD',reason='memory status')
        for e in answer['evidence']:
            if len(copied['clues'])>=MAX_CLUES:
                return dict(schema='BCE-C2',status='HOLD',reason='memory clue cap')
            # Source identity, not path or node count, defines the origin group.
            origin=hashlib.sha256(e['source'].encode()).hexdigest()
            copied['clues'].append([binding['input'],'state8',int(e['sign']==1),origin,e['revision']])
            refs.append(dict(input=binding['input'],origin=origin,evidence=e))
    out=solve(copied)
    out['memory_evidence']=refs
    return out
