"""BCE-015 isolated fixture/pilot. No production authorization or blind claim."""
import argparse, json, platform, sys, tempfile
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'BCE-013'))
import compiler as C
B=C.B

def proposal(k,a,b,op):
    return dict(kind='rule',predicate=k,left=a,right=b,op=op,entity='',value='')
CAT={
    'current-v1':{'text':'For a circuit, current equals its voltage divided by its resistance.','proposal':proposal('current','voltage','resistance','div')},
    'voltage-v1':{'text':'For a circuit, voltage equals its resistance multiplied by its current.','proposal':proposal('voltage','resistance','current','mul')},
}
PROFILES={'A':('power-v1','current-v1'),'B':('power-v1','voltage-v1')}

def branch(kind):
    q={'enum':['voltage','resistance','current','power']};empty={'const':''}
    return {'type':'object','additionalProperties':False,'required':list(C.FIELDS),'properties':{
        'kind':{'const':kind},'predicate':q,'left':q if kind=='rule' else empty,
        'right':q if kind=='rule' else empty,'op':{'enum':['mul','div','add']} if kind=='rule' else empty,
        'entity':empty if kind=='rule' else {'type':'string'},'value':empty if kind=='rule' else {'type':'string'}}}
SCHEMA={'anyOf':[branch('fact'),branch('rule')]}
SYSTEM=C.SYSTEM+' In a rule entity and value MUST be empty strings; in a fact left, right and op MUST be empty strings. Extract only the given source.'
# Separate source semantics from proposed JSON and from the query workload.
SEM={'power-v1':('power','voltage','current',lambda x,y:x*y),
     'current-v1':('current','voltage','resistance',lambda x,y:x/y),
     'voltage-v1':('voltage','resistance','current',lambda x,y:x*y)}

def exercise(backend,base,source,body):
    k,a,b,op=SEM[source];before=B.sha(B.file_state(base));checks=[]
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/'review.db';db.write_bytes(B.file_state(base));old=C.exact_rows(db)
        rid=backend.add(db,body);new=C.exact_rows(db)
        B.need(new[:len(old)]==old and len(new)==len(old)+1 and new[-1][1]==rid,'unexpected rule delta')
        for i,(x,y) in enumerate([(7,2),(-9,3),(0,5),(11,7),(2,9),(31,4)]):
            if a=='resistance':x,y=y,x
            e=f'admit{i}';backend.add(db,C.fact(a,e,str(x)));backend.add(db,C.fact(b,e,str(y)))
            row=backend.native(db,[e]).query([[k,e,'?v']])['rows'][0];expected=str(op(F(x),F(y)))
            B.need(row['status']=='OK' and B.render(row)==expected and rid in [z['cell'] for z in row['proof']],'rule counterexample')
            checks.append(dict(entity=e,expected=expected,actual=B.render(row)))
        e='missing_admit';backend.add(db,C.fact(a,e,'7'));row=backend.native(db,[e]).query([[k,e,'?v']])['rows'][0]
        B.need(row['status']=='UNKNOWN','missing premise');checks.append(dict(entity=e,expected='UNKNOWN',actual=row['status']))
    B.need(B.sha(B.file_state(base))==before,'base changed')
    return dict(cell_id=rid,checks=checks,old_cells_preserved=len(old),source_sha256=before)

class Session(C.OwnerSession):
    def prepare(self,path,qid,base):
        v,body=C.verify_packet(path,qid,base)
        proof=exercise(self.backend,base,v['id'],body)
        B.need(proof['source_sha256']==v['base_sha256'],'base changed during review')
        review=dict(qid=qid,base_sha256=v['base_sha256'],source_sha256=v['source_sha256'],contract_sha256=v['contract_sha256'],body=body,validation=proof)
        return review,B.sha(B.canon(review).encode())

def cases():
    out=[]
    for i,(x,y) in enumerate([(13,7),(-8,3),(0,11),(29,4),(5,9),(17,2)]):
        for s,profile,k,inputs,gold,required in [
          ('chain_A','A','power',[('voltage',x),('resistance',y)],str(F(x*x,y)),('power-v1','current-v1')),
          ('chain_B','B','power',[('current',x),('resistance',y)],str(F(x*x*y)),('power-v1','voltage-v1')),
          ('current','A','current',[('voltage',x),('resistance',y)],str(F(x,y)),('current-v1',)),
          ('voltage','B','voltage',[('current',x),('resistance',y)],str(F(x*y)),('voltage-v1',)),
          ('direct','A','power',[('voltage',x),('current',y)],str(F(x*y)),('power-v1',)),
          ('missing','A','power',[('voltage',x)],'UNKNOWN',()),
          ('conflict','A','power',[('voltage',x),('voltage',x+1),('resistance',y)],'CONFLICT',()),
          ('unsupported','B','power',[('current',x),('resistance',y)],None,())]:
            e=f'{s.lower()}_{i}';ro={'power':'puterea','current':'curentul','voltage':'tensiunea'}[k]
            q=f'Care este {ro} circuitului {e}?' if i%2 else f'What is the {k} of {e}?'
            if s=='unsupported':q=f'Calculate this circuit {e} however you want.'
            out.append(dict(id=e,stratum=s,profile=profile,predicate=k,inputs=[[p,str(v)] for p,v in inputs],question=q,gold=gold,required=list(required)))
    return out

class NoModel:
    def __init__(self):self.calls=[]
    def call(self,*args):self.calls.append('unexpected');raise AssertionError('unexpected model call')

def run(exe=None,port=None,model_name='qwen3-4b'):
    # Catalog extension is process-local; original compiler.py is untouched.
    B.need(not set(CAT)&set(C.SOURCES),'catalog collision');C.SOURCES.update(CAT)
    backend=C.Backend(exe);model=B.Llama(port,model_name,timeout=45) if port else None
    n=NoModel();rows=[];admissions=[];neg=[];baseline=[]
    def reject(name,fn):
        try:fn()
        except B.Rejected as e:neg.append(dict(name=name,reason=str(e)));return
        raise AssertionError('not rejected '+name)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);base=d/'base.db';backend.add(base,C.fact('edge','anchor','anchor'));basehash=B.sha(B.file_state(base));snap={};ids={}
        for prof,sources in PROFILES.items():
            owner=Session(backend);cur=base;ids[prof]={};snap[prof]={'unlearned':base}
            for i,source in enumerate(sources):
                raw=model.call(SYSTEM,C.record(source)['text'],SCHEMA) if model else B.canon(C.SOURCES[source]['proposal'])
                qp,qid=C.quarantine(d/'q',source,raw,cur,'actual model' if model else 'synthetic fixture')
                review,h=owner.prepare(qp,qid,cur);grant=owner.authorize(review,h,h);dest=d/f'{prof}{i}.db'
                receipt=owner.admit(qp,qid,cur,dest,review,h,grant);ids[prof][source]=receipt['cell_id']
                admissions.append(dict(profile=prof,source=source,receipt=receipt,validation=review['validation'],raw=raw))
                reject('replay_'+prof+str(i),lambda:owner.admit(qp,qid,cur,d/'replay.db',review,h,grant))
                cur=dest;snap[prof]['power_only' if i==0 else 'learned']=cur
            bad={**C.SOURCES[sources[1]]['proposal'],'op':'add'};qp,qid=C.quarantine(d/'q',sources[1],B.canon(bad),base,'negative fixture')
            reject('wrong_semantics_'+prof,lambda:owner.prepare(qp,qid,base))
        for i,v in enumerate(['0','-1','1/0','2/4','NaN','inf']):
            bad=dict(kind='fact',predicate='resistance',left='',right='',op='',entity='bad',value=v)
            reject('invalid_resistance_'+str(i),lambda:C.compile_proposal(bad))
        for case in cases():
            prof=case['profile'];e=case['id']
            for arm,source in snap[prof].items():
                db=d/'case.db';db.write_bytes(B.file_state(source))
                for p,v in case['inputs']:backend.add(db,C.fact(p,e,v))
                # Unsupported text has no independent intent, so no model fallback.
                r=C.direct_first(case['question'],backend.native(db,[e]),n if case['stratum']!='unsupported' else None)
                proofs=[z['cell'] for row in r.get('rows',[]) for z in row['proof']]
                verified=r['verified'];correct=r['answer']==case['gold']
                if arm=='learned':
                    B.need(correct,'learned answer '+str((case,r)))
                    B.need(verified==bool(case['required']),'verified boundary')
                    B.need(all(ids[prof][s] in proofs for s in case['required']),'missing composed proof')
                B.need(not verified or correct,'incorrect verified '+case['id'])
                if case['stratum'] in ('chain_A','chain_B') and arm!='learned':B.need(not verified,'ablation unexpectedly solved chain')
                rows.append(dict(id=e,stratum=case['stratum'],arm=arm,answer=r['answer'],status=r['status'],verified=verified,correct=correct,proof_ids=proofs,model_calls=len(r['model_calls']),elapsed_ms=r['elapsed_ms']))
                db.unlink()
            if model and case['stratum']!='unsupported':
                docs='; '.join(f'{p} of {e} is {v}' for p,v in case['inputs'])+'; '+ ' '.join(C.record(s)['text'] for s in PROFILES[prof])
                start=len(model.calls);answer=None;reason=None
                try:answer=B.answer_text(model.call('Return JSON {"answer":"..."}. Exact rational number, UNKNOWN for missing input, CONFLICT for inconsistent input. Do not invent facts.',case['question']+'\n'+docs,B.ANSWER_SCHEMA))
                except B.Rejected as exc:reason=str(exc)
                baseline.append(dict(id=e,answer=answer,correct=answer==case['gold'],verified=False,reason=reason,calls=model.calls[start:]))
        B.need(B.sha(B.file_state(base))==basehash and n.calls==[],'base/model mutation')
    return dict(host=platform.platform(),engine='native Rust' if exe else 'frozen Python oracle',model='actual model' if model else 'synthetic proposals, NOT LLM',cases=cases(),rows=rows,admissions=admissions,negative=neg,query_model_calls=sum(x['model_calls'] for x in rows),model_calls=model.calls if model else [],full_context=baseline,scope='implementer-visible, not blind or independent')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--exe');p.add_argument('--port',type=int);p.add_argument('--model',default='qwen3-4b');a=p.parse_args();print(json.dumps(run(a.exe,a.port,a.model),ensure_ascii=False,sort_keys=True))
