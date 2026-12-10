"""BCE-012 read-only local semantic bridge. Standard library only.
Trusted host config, closed local SQLite file; model never controls commands/paths.
A proof of a formal goal is not proof of correct translation of free text.
"""
import argparse, hashlib, http.client, json, re, sqlite3, sys, tempfile, time, unicodedata
from pathlib import Path
from fractions import Fraction
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-011-D'))
from supervisor import bounded
class Rejected(ValueError): pass

def need(x,reason):
    if not x: raise Rejected(reason)
def canon(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def sha(b): return hashlib.sha256(b).hexdigest()
def strict(raw,cap=65536):
    need(type(raw) in (str,bytes),'JSON type'); need(len(raw.encode() if isinstance(raw,str) else raw)<=cap,'JSON cap')
    def obj(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,'duplicate key');d[k]=v
        return d
    def bad(x):raise Rejected('nonfinite JSON')
    try:return json.loads(raw,object_pairs_hook=obj,parse_constant=bad)
    except (ValueError,RecursionError,UnicodeError) as e:raise Rejected(str(e)) from e

def norm(s):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c)).split())

def intent(question):
    """Independent narrow EN/RO intent binding; never infer arbitrary free-text intent."""
    s=norm(question)
    patterns=[(r'what is the (power|current|voltage|resistance) of ([a-z0-9_]+)\?',False),
              (r'care este (puterea|curentul|tensiunea|rezistenta) (?:lui |circuitului )?([a-z0-9_]+)\?',False),
              (r'can ([a-z0-9_]+) reach ([a-z0-9_]+)\?',True),
              (r'poate ([a-z0-9_]+) ajunge la ([a-z0-9_]+)\?',True)]
    names={'puterea':'power','curentul':'current','tensiunea':'voltage','rezistenta':'resistance'}
    for pat,graph in patterns:
        m=re.fullmatch(pat,s)
        if m:
            a,b=m.groups();return [['reach',a,b]] if graph else [[names.get(a,a),b,'?v']]
    return None

def goalcheck(proposal,schema,entities):
    need(type(proposal) is dict and set(proposal)=={'goals'},'proposal fields')
    gs=proposal['goals'];need(type(gs) is list and 1<=len(gs)<=8,'goal count')
    for a in gs:
        need(type(a) is list and len(a)>=2 and type(a[0]) is str and a[0] in schema,'predicate')
        kinds=schema[a[0]];need(len(a)==len(kinds)+1,'arity')
        for v,k in zip(a[1:],kinds):
            if k=='obj':need(type(v) is str and v in entities,'unapproved entity')
            elif k=='int':need(v=='?v' or (type(v) is int and abs(v)<=10**12),'integer')
            else:need(v=='?v','quantity goal must request value')
    need(len({canon(a) for a in gs})==len(gs),'duplicate goal')
    return gs

PROPOSAL_SCHEMA={'type':'object','additionalProperties':False,'required':['goals'],'properties':{'goals':{'type':'array','minItems':1,'maxItems':8,'items':{'type':'array','minItems':2,'maxItems':5,'items':{'anyOf':[{'type':'string'},{'type':'integer'}]}}}}}
ANSWER_SCHEMA={'type':'object','additionalProperties':False,'required':['answer'],'properties':{'answer':{'type':'string'}}}
class Llama:
    def __init__(self,port,model,timeout=40):
        need(type(port) is int and 1<=port<=65535,'local port');need(type(model) is str and 0<len(model)<=128,'model alias');need(0<timeout<=90,'timeout')
        self.port,self.model,self.timeout=port,model,timeout;self.calls=[]
    def call(self,system,user,schema):
        start=time.monotonic();record={'usage':None,'elapsed_ms':None,'status':'HOLD'};self.calls.append(record)
        c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=self.timeout)
        try:
            req={'model':self.model,'messages':[{'role':'system','content':system},{'role':'user','content':user}], 'response_format':{'type':'json_object','schema':schema},'temperature':0,'seed':42,'max_tokens':96,'stream':False,'chat_template_kwargs':{'enable_thinking':False}}
            raw=canon(req).encode();need(len(raw)<=32768,'prompt cap');c.request('POST','/v1/chat/completions',raw,{'Content-Type':'application/json','Connection':'close'})
            r=c.getresponse();need(r.status==200,'model HTTP '+str(r.status));buf=bytearray()
            while True:
                left=self.timeout-(time.monotonic()-start);need(left>0,'model deadline')
                if c.sock:c.sock.settimeout(left)
                b=r.read1(8192);buf.extend(b);need(len(buf)<=65536,'model response cap')
                if not b:break
            v=strict(bytes(buf));usage=v.get('usage') if isinstance(v,dict) else None
            if type(usage) is dict and all(type(usage.get(k)) is int and usage[k]>=0 for k in ('prompt_tokens','completion_tokens','total_tokens')):record['usage']={k:usage[k] for k in ('prompt_tokens','completion_tokens','total_tokens')}
            need(type(v) is dict,'model envelope');choices=v.get('choices');need(type(choices) is list and len(choices)==1,'choice count');ch=choices[0];need(type(ch) is dict and ch.get('finish_reason')=='stop','incomplete model output');msg=ch.get('message');need(type(msg) is dict and not msg.get('tool_calls') and type(msg.get('content')) is str,'model content');record['status']='OK';record['content']=msg['content'];return msg['content']
        except (OSError,ValueError,KeyError,TypeError,http.client.HTTPException) as e:
            record['error']=str(e);raise Rejected('model unavailable/invalid: '+str(e)) from e
        finally:record['elapsed_ms']=(time.monotonic()-start)*1000;c.close()

def file_state(p):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=8*1024**2,'trusted closed source file required')
    need(not any(Path(str(p)+s).exists() for s in ('-wal','-shm','-journal')),'source has live/recovery sidecar');return p.read_bytes()

def read_cells(db,schema):
    conn=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        need(conn.execute("SELECT v FROM meta WHERE k='schema'").fetchone()==(canon(schema),),'schema mismatch')
        out={}
        for slot,rid,raw,on in conn.execute('SELECT slot,id,body,active FROM cell ORDER BY slot'):
            body=strict(raw);need(1<=slot<=16384 and sha(canon(body).encode())==rid and on in (0,1),'cell integrity')
            if on:out[rid]=body
        return out
    finally:conn.close()

def verify(row,goal,cells):
    """Check actual provenance against snapshot and exact bindings, including arithmetic.
    Negative statuses are solver statuses, not independently reconstructed absence proofs.
    """
    need(type(row) is dict and row.get('goal')==goal and row.get('learned') is None,'goal receipt')
    status=row.get('status');need(status in ('OK','UNKNOWN','REFUTED','CONFLICT'),'incomplete result')
    matches,proof=row.get('matches'),row.get('proof');need(type(matches) is list and type(proof) is list,'proof shape')
    if status!='OK':need(not matches and not proof,'negative result contains accepted data');return
    need(bool(matches) and bool(proof),'missing proof');by={}
    for pr in proof:
        need(type(pr) is dict and set(pr)=={'cell','atom','parents'},'proof row');key=canon(pr['atom']);need(key not in by and pr['cell'] in cells,'duplicate/inactive proof cell');by[key]=pr
    def bind(p,a,env):
        need(type(p) is list and type(a) is list and len(p)==len(a) and p[0]==a[0],'binding shape')
        for x,y in zip(p[1:],a[1:]):
            if type(x) is str and x.startswith('?'):
                if x in env:need(env[x]==y,'binding conflict')
                else:env[x]=y
            else:need(x==y,'constant mismatch')
    done=set();visiting=set();steps=[0]
    def walk(k):
        if k in done:return
        need(k in by and k not in visiting,'incomplete/cyclic proof');visiting.add(k);pr=by[k];b=cells[pr['cell']];pa=pr['parents'];need(type(pa) is list,'parents')
        if b['kind']=='fact':need(pr['atom']==b['atom'] and not pa,'fact proof')
        else:
            need(b['kind'] in ('rule','macro') and 1<=len(pa)==len(b['body'])<=8,'rule proof')
            for a in pa:walk(canon(a))
            # Native agenda may seed any premise first. Match parents to body with
            # exact substitutions, not with assumed order; bound verifier search.
            def guards(env):
                def val(v):return env[v] if type(v) is str and v.startswith('?') else v
                for g in b.get('guards',[]):
                    if g[0]=='calc':
                        _,op,typ,x,y,z=g;u,w=Fraction(val(x)),Fraction(val(y));need(op in ('add','mul','div'),'calc opcode');need(op!='div' or w!=0,'zero divisor');v=u+w if op=='add' else u*w if op=='mul' else u/w
                        if typ in ('R','L','W','H'):need(v>0,'quantity domain')
                        need(v.numerator.bit_length()<=4096 and v.denominator.bit_length()<=4096,'quantity cap');res=str(v)
                        if z in env:need(env[z]==res,'calc conflict')
                        else:env[z]=res
                    else:
                        op,x,y=g;a,c=val(x),val(y);need(op in ('eq','neq','gt','ge'),'guard');need((a==c if op=='eq' else a!=c if op=='neq' else type(a) is int and type(c) is int and (a>c if op=='gt' else a>=c)),'guard false')
                need(all(not(type(x) is str and x.startswith('?')) or x in env for x in b['head'][1:]),'unbound head');bind(b['head'],pr['atom'],env)
            def search(i,env,left):
                steps[0]+=1;need(steps[0]<=100000,'proof verifier budget')
                if i==len(b['body']):
                    try:guards(env);return True
                    except (Rejected,ValueError,KeyError,TypeError,ZeroDivisionError):return False
                for j,a in enumerate(left):
                    e=env.copy()
                    try:bind(b['body'][i],a,e)
                    except Rejected:continue
                    if search(i+1,e,left[:j]+left[j+1:]):return True
                return False
            need(search(0,{},pa),'rule bindings or guards invalid')
        visiting.remove(k);done.add(k)
    for a in matches:bind(goal,a,{});walk(canon(a))
    need(done==set(by),'extraneous proof rows')

class Native:
    def __init__(self,exe,db,schema,entities,budget=100000):
        self.exe=Path(exe).resolve();self.db=Path(db).absolute();self.schema=schema;self.entities=frozenset(entities);self.budget=budget
        need(type(budget) is int and 1<=budget<=1000000,'host budget')
    def query(self,goals):
        goals=goalcheck({'goals':goals},self.schema,self.entities);before=file_state(self.db);h=sha(before);start=time.monotonic()
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'snapshot.db';p.write_bytes(before);cells=read_cells(p,self.schema)
            r=bounded([self.exe,p,canon(self.schema),'--gate'],{'op':'batch','goals':goals,'budget':self.budget,'route':'auto','trace':False})
            need(r.get('status')=='OK','native HOLD: '+str(r.get('reason') or r.get('response',{}).get('reason')))
            v=r['response']['value'];need(v.get('complete') is True and type(v.get('results')) is list and len(v['results'])==len(goals),'incomplete batch')
            for row,goal in zip(v['results'],goals):verify(row,goal,cells)
        need(sha(file_state(self.db))==h,'source changed; reconcile')
        return {'rows':v['results'],'snapshot_sha256':h,'native_elapsed_ms':r.get('elapsed_ms'),'bridge_native_ms':(time.monotonic()-start)*1000}

def render(row):
    if row['status']!='OK':return row['status']
    if row['goal'][0]=='reach':return 'YES'
    values=sorted({str(a[-1]) for a in row['matches']});return ','.join(values)

def answer_text(raw):
    v=strict(raw);need(type(v) is dict and set(v)=={'answer'} and type(v['answer']) is str and len(v['answer'])<=256,'answer shape');return v['answer']

def bridge(question,native,model=None,confirmed=None,fallback=False):
    need(type(question) is str and 0<len(question.encode())<=4096,'question size');start=time.monotonic();i=len(model.calls) if model else 0
    result={'status':'HOLD','verified':False,'answer':None,'source':'none'}
    try:
        expected=intent(question) if confirmed is None else goalcheck({'goals':confirmed},native.schema,native.entities)
        if model:
            system='Translate only to JSON goals; never answer or write. Schema: '+canon(native.schema)+'; allowed objects: '+canon(sorted(native.entities))+'. For quantity use ?v; reach uses two objects. Example: {"goals":[["power","c1","?v"]]}.'
            raw=model.call(system,question,PROPOSAL_SCHEMA);goals=goalcheck(strict(raw),native.schema,native.entities)
        else:goals=expected;need(goals is not None,'independent route requires supported intent or host-confirmed goal')
        result['proposed_goals']=goals
        if expected is None:result.update(status='CONFIRM_REQUIRED',reason='free-form semantic intent requires explicit host confirmation');return result
        need(goals==expected,'translation differs from independently bound intent');data=native.query(goals);rows=data['rows'];result.update(status='OK' if all(r['status']=='OK' for r in rows) else 'SOLVER_STATUS',verified=all(r['status']=='OK' for r in rows),answer=';'.join(render(r) for r in rows),source='BCE',**data)
    except (Rejected,ValueError,KeyError,TypeError,sqlite3.Error,OSError,RecursionError) as e:
        result['reason']=str(e)
        if model and fallback:
            try:result.update(status='UNVERIFIED',answer=answer_text(model.call('Answer briefly in JSON {"answer":"..."}. If insufficient information say UNKNOWN. No tools.',question,ANSWER_SCHEMA)),source='LLM fallback',verified=False)
            except (Rejected,ValueError,KeyError,TypeError) as f:result['fallback_error']=str(f)
    finally:
        result['model_calls']=model.calls[i:] if model else [];result['elapsed_ms']=(time.monotonic()-start)*1000
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--exe',required=True);p.add_argument('--db',required=True);p.add_argument('--schema',required=True);p.add_argument('--entities',required=True);p.add_argument('--port',type=int);p.add_argument('--model',default='local');p.add_argument('--question',required=True);p.add_argument('--confirmed-goals',help='explicit trusted operator goal JSON, not model input');p.add_argument('--fallback',action='store_true');a=p.parse_args()
    n=Native(a.exe,a.db,strict(Path(a.schema).read_bytes()),strict(Path(a.entities).read_bytes()));m=Llama(a.port,a.model) if a.port else None
    print(json.dumps(bridge(a.question,n,m,strict(a.confirmed_goals) if a.confirmed_goals else None,a.fallback),ensure_ascii=False,allow_nan=False))
if __name__=='__main__':main()
