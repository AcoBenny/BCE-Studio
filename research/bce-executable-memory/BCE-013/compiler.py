"""BCE-013: trusted-source-bound compiler. Model is proposal-only.
Trusted local operator, closed fixture DB, no automatic owner authorization.
Produces a NEW admitted DB; original is never modified. No security sandbox claim.
"""
from pathlib import Path
import sys, tempfile, os, re, secrets, time, sqlite3
from fractions import Fraction
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-012'))
import bridge as B
from bridge import need,canon,sha,strict,Rejected

SC={'voltage':['obj','U'],'resistance':['obj','R'],'current':['obj','I'],'power':['obj','P'],'edge':['obj','obj'],'reach':['obj','obj']}
# Closed trusted catalog: this is independent domain specification, NOT a model-generated source.
# Source text and expected semantics are separate from the model reply. New knowledge requires a new owner-reviewed record.
SOURCES={
 'power-v1':{'text':'For a circuit, power equals its voltage multiplied by its current.','proposal':{'kind':'rule','predicate':'power','left':'voltage','right':'current','op':'mul','entity':'','value':''}},
 'voltage-c0':{'text':'Circuit c0 has voltage 24 volts.','proposal':{'kind':'fact','predicate':'voltage','left':'','right':'','op':'','entity':'c0','value':'24'}},
}
FIELDS=('kind','predicate','left','right','op','entity','value')
SCHEMA={'type':'object','additionalProperties':False,'required':list(FIELDS),'properties':{k:{'type':'string'} for k in FIELDS}}
SYSTEM='Extract ONE typed fact or rule from the given trusted text. Return JSON with keys kind,predicate,left,right,op,entity,value, all strings. kind=fact or rule. Predicates: voltage,resistance,current,power. Rule: predicate output, left/right input predicates, op=mul/div/add, empty entity/value. Fact: predicate, entity and exact value string, empty left/right/op. Do not invent values. Example for "resistance of c9 is 5": {"kind":"fact","predicate":"resistance","left":"","right":"","op":"","entity":"c9","value":"5"}.'

def record(source):
    need(type(source) is str and source in SOURCES,'untrusted source')
    s=SOURCES[source];return {'id':source,'text':s['text'],'source_sha256':sha(s['text'].encode()),'contract_sha256':sha(canon(s['proposal']).encode())}

def fact(*a):return {'kind':'fact','atom':list(a)}
def rule(head,body,guards):return {'kind':'rule','head':head,'body':body,'guards':guards}
def compile_proposal(p):
    need(type(p) is dict and set(p)==set(FIELDS) and all(type(p[k]) is str and len(p[k])<=64 for k in FIELDS),'proposal shape')
    k=p['predicate'];need(k in SC and SC[k][1] not in ('obj','int'),'concept not in registered quantity schema')
    if p['kind']=='fact':
        need(p['left']==p['right']==p['op']=='' and re.fullmatch(r'[a-z0-9_]{1,32}',p['entity']) is not None,'fact fields')
        try:v=Fraction(p['value'])
        except (ValueError,ZeroDivisionError):raise Rejected('invalid quantity')
        need(str(v)==p['value'],'noncanonical quantity');need(k!='resistance' or v>0,'resistance guard')
        return fact(k,p['entity'],p['value'])
    need(p['kind']=='rule' and p['entity']==p['value']=='' and p['op'] in ('mul','div','add'),'rule fields')
    a,b=p['left'],p['right'];need(a in SC and b in SC and SC[a][1] not in ('obj','int') and SC[b][1] not in ('obj','int'),'rule concepts')
    return rule([k,'?c','?o'],[[a,'?c','?l'],[b,'?c','?r']],[['calc',p['op'],SC[k][1],'?l','?r','?o']])

def quarantine(folder,source,raw,base,origin='model'):
    """Store even invalid raw proposals before semantic verification. No writes to cognitive DB."""
    need(type(raw) is str and len(raw.encode())<=65536,'proposal byte cap')
    rec=record(source);rec.update(raw=raw,origin=origin,base_sha256=sha(B.file_state(base)))
    data=canon(rec).encode();qid=sha(data);folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);p=folder/(qid+'.json')
    try:
        with p.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    except FileExistsError:need(p.read_bytes()==data,'quarantine collision')
    return p,qid

def verify_packet(path,qid,base):
    data=Path(path).read_bytes();need(sha(data)==qid,'quarantine bytes changed');v=strict(data,131072)
    need(type(v) is dict and set(v)=={'id','text','source_sha256','contract_sha256','raw','origin','base_sha256'},'packet fields')
    rec=record(v['id']);need(all(v[k]==x for k,x in rec.items()),'source/contract changed')
    need(sha(B.file_state(base))==v['base_sha256'],'stale base')
    p=strict(v['raw']);body=compile_proposal(p)
    # The source record explicitly defines semantics. Examples alone cannot admit novel rules.
    need(p==SOURCES[v['id']]['proposal'],'source semantic mismatch')
    return v,body

def direct_first(question,native,model=None,confirmed=None,fallback=False):
    """Known intent -> BCE without LLM. Unknown formal goal is not silently overridden."""
    if confirmed is not None or B.intent(question) is not None:
        r=B.bridge(question,native,None,confirmed=confirmed);r['route']='direct';return r
    r=B.bridge(question,native,model,confirmed=confirmed,fallback=fallback);r['route']='model_proposal' if model else 'unsupported';return r

class Backend:
    """Native write only into disposable or new staged copy. No model path/command control."""
    def __init__(self,exe=None):self.exe=Path(exe).resolve() if exe else None
    def add(self,db,body):
        rid=sha(canon(body).encode())
        if self.exe:
            r=B.bounded([self.exe,db,canon(SC),'--write','--gate'],{'op':'add','body':body});need(r.get('status')=='OK','native write HOLD: '+str(r.get('reason') or r.get('response')));need(r['response']['value']['id']==rid,'native identity')
        else:
            sys.path.insert(0,str(HERE.parent/'BCE-009'));from runtime import Runtime
            c=Runtime(db,SC)
            try:need(c.add(body)==rid,'oracle identity')
            finally:c.close()
        return rid
    def native(self,db,entities):
        if self.exe:return B.Native(self.exe,db,SC,entities)
        # Independent reference execution; never represent it as Rust.
        class Oracle:
            schema=SC
            def __init__(self,p,e):self.db=p;self.entities=frozenset(e)
            def query(self,goals):
                sys.path.insert(0,str(HERE.parent/'BCE-009'));from runtime import Runtime
                r=Runtime(self.db,SC)
                try:rows=strict(canon([r.query(g,trace=False) for g in goals]),1048576)
                finally:r.close()
                cells=B.read_cells(self.db,SC)
                for g,row in zip(goals,rows):B.verify(row,g,cells)
                return {'rows':rows,'snapshot_sha256':sha(B.file_state(self.db))}
        return Oracle(db,entities)

def exact_rows(p):
    con=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
    try:return list(con.execute('SELECT slot,id,body,active FROM cell ORDER BY slot'))
    finally:con.close()

def exercise(backend,base,body):
    """Independent counterexamples on disposable databases, plus exact old-cell preservation."""
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'candidate.db';p.write_bytes(B.file_state(base));old=exact_rows(p);rid=backend.add(p,body);new=exact_rows(p)
        need(new[:len(old)]==old and len(new)==len(old)+1 and new[-1][1]==rid and new[-1][3]==1,'unexpected cell delta or duplicate')
        checked=[]
        if body['kind']=='rule':
            # Independently derived arithmetic oracle. New entity/value combinations never in model prompt.
            for i,(u,r) in enumerate([(7,2),(24,5),(0,3),(-9,2),(91,7),(123,11),(1,8),(3,2)]):
                e=f'held{i}';backend.add(p,fact('voltage',e,str(u)));backend.add(p,fact('resistance',e,str(r)))
                q=backend.native(p,[e]);row=q.query([['power',e,'?v']])['rows'][0];expected=str(Fraction(u*u,r));need(row['status']=='OK' and B.render(row)==expected,'counterexample '+str((u,r,row,expected)));need(any(x['cell']==rid for x in row['proof']),'compiled rule absent from proof');checked.append({'entity':e,'expected':expected,'actual':B.render(row)})
            backend.add(p,fact('voltage','missing','17'));row=backend.native(p,['missing']).query([['power','missing','?v']])['rows'][0];need(row['status']=='UNKNOWN','missing premise');checked.append({'entity':'missing','expected':'UNKNOWN','actual':row['status']})
        else:
            a=body['atom'];row=backend.native(p,[a[1]]).query([[a[0],a[1],'?v']])['rows'][0];need(row['status']=='OK' and B.render(row)==a[2],'fact counterexample');need(any(x['cell']==rid for x in row['proof']),'compiled fact absent');checked.append({'entity':a[1],'expected':a[2],'actual':B.render(row)})
        return {'cell_id':rid,'checks':checked,'old_cells_preserved':len(old),'source_sha256':sha(B.file_state(base))}

class OwnerSession:
    """Trusted host-only session. No model API exposes authorize/admit. Not authentication of a human.
    Operator must separately confirm digest, or explicitly preauthorize a synthetic test fixture.
    """
    def __init__(self,backend):self.backend=backend;self._grants={}
    def prepare(self,path,qid,base):
        v,body=verify_packet(path,qid,base);proof=exercise(self.backend,base,body)
        need(proof["source_sha256"]==v["base_sha256"],"base changed during review")
        review={'qid':qid,'base_sha256':v['base_sha256'],'source_sha256':v['source_sha256'],'contract_sha256':v['contract_sha256'],'body':body,'validation':proof}
        return review,sha(canon(review).encode())
    def authorize(self,review,digest,operator_confirmed_digest):
        need(type(operator_confirmed_digest) is str and digest==operator_confirmed_digest==sha(canon(review).encode()),'explicit operator digest required')
        key=secrets.token_hex(32);self._grants[key]=digest;return key
    def admit(self,path,qid,base,dest,review,digest,grant):
        need(type(grant) is str and self._grants.pop(grant,None)==digest,'no live host grant')
        actual,actual_digest=self.prepare(path,qid,base);need(actual==review and actual_digest==digest,'review changed')
        base=Path(base);dest=Path(dest);need(not dest.exists() and not dest.is_symlink() and dest.absolute()!=base.absolute(),'destination must be new')
        need(dest.parent.is_dir(),'destination parent')
        before=B.file_state(base)
        with tempfile.TemporaryDirectory(dir=dest.parent) as d:
            tmp=Path(d)/'admitted.db';tmp.write_bytes(before);rid=self.backend.add(tmp,review['body']);old=exact_rows(base);new=exact_rows(tmp)
            need(new[:len(old)]==old and len(new)==len(old)+1 and new[-1][1]==rid,'unexpected admission delta')
            need(sha(B.file_state(base))==review['base_sha256'],'source changed: reconcile')
            data=B.file_state(tmp);need(rid==review['validation']['cell_id'],'identity mismatch')
            with tmp.open('r+b') as f:os.fsync(f.fileno())
            # The staged file is on the destination volume. Windows rename
            # refuses existing destinations, including a late competing write.
            if os.name=='nt':os.rename(tmp,dest)
            else:os.link(tmp,dest)
        need(sha(B.file_state(dest))==sha(data),'published output mismatch: reconcile')
        return {'status':'ADMITTED_FIXTURE','cell_id':rid,'base_sha256':sha(before),'output_sha256':sha(data),'review_sha256':digest,'source_sha256':review['source_sha256'],'quarantine_sha256':qid}
