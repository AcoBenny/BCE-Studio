"""Deterministic fixture; no real LLM credit. Native when executable passed."""
import collections, json, os, platform, sys, tempfile
from pathlib import Path
from fractions import Fraction
import compiler as C
from compiler import B,canon,sha,Rejected
ROOT=Path(__file__).resolve().parent
COUNTS=collections.Counter()
def ck(name,a,b=True):
    if a!=b:raise AssertionError((name,a,b))
    COUNTS[name]+=1
def reject(name,fn):
    try:fn()
    except (Rejected,ValueError,OSError,KeyError,TypeError) as e:COUNTS[name]+=1;return str(e)
    raise AssertionError('not rejected '+name)
CURRENT=C.rule(['current','?c','?i'],[['voltage','?c','?u'],['resistance','?c','?r']],[['calc','div','I','?u','?r','?i']])
def seed(backend,db):
    for cell in [C.fact('voltage','c1','30'),C.fact('resistance','c1','5'),CURRENT,C.fact('resistance','c0','4'),C.fact('edge','a','b'),C.rule(['reach','?x','?y'],[['edge','?x','?y']],[])]:backend.add(db,cell)

class FakeModel:
    def __init__(self):self.calls=[]
    def call(self,*args):self.calls.append({'usage':None});raise AssertionError('direct-first must not use model')

def run(exe=None):
    backend=C.Backend(exe);notes=[]
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);db=td/'source.db';seed(backend,db);base=sha(B.file_state(db));qdir=td/'quarantine';owner=C.OwnerSession(backend)
        n=backend.native(db,['c0','c1','a','b']);m=FakeModel();r=C.direct_first('What is the current of c1?',n,m);ck('direct_first',r['answer'],'6');ck('direct_model_calls',m.calls,[]);ck('direct_route',r['route'],'direct');ck('direct_unknown',C.direct_first('What is the power of c1?',n,m)['answer'],'UNKNOWN');ck('direct_unknown_no_model',m.calls,[])
        ck('missing_competence',n.query([['power','c1','?v']])['rows'][0]['status'],'UNKNOWN')
        p,qid=C.quarantine(qdir,'power-v1',canon(C.SOURCES['power-v1']['proposal']),db,'synthetic fixture');ck('quarantine_digest',sha(p.read_bytes()),qid);ck('quarantine_no_write',sha(B.file_state(db)),base)
        review,h=owner.prepare(p,qid,db);ck('heldout_review',len(review['validation']['checks']),9);ck('no_write_review',sha(B.file_state(db)),base)
        for name,proposal in [('wrong_op',{**C.SOURCES['power-v1']['proposal'],'op':'div'}),('wrong_concept',{**C.SOURCES['power-v1']['proposal'],'left':'edge'}),('forged_source',{**C.SOURCES['power-v1']['proposal'],'source':'power-v1'}),('wrong_value',{**C.SOURCES['power-v1']['proposal'],'value':'180'}),('wrong_fact',C.SOURCES['voltage-c0']['proposal']),('bad_shape',[]),('duplicate_json','{"kind":"fact","kind":"rule"}'),('macro',{**C.SOURCES['power-v1']['proposal'],'kind':'macro'})]:
            raw=proposal if type(proposal) is str else canon(proposal);bad,bid=C.quarantine(qdir,'power-v1',raw,db,'negative fixture');notes.append({'case':name,'reason':reject('quarantine_reject',lambda:owner.prepare(bad,bid,db))})
        reject('unknown_source',lambda:C.quarantine(qdir,'invented','{}',db));reject('bad_approval_digest',lambda:owner.authorize(review,h,'0'*64));dest=td/'learned.db';reject('missing_grant',lambda:owner.admit(p,qid,db,dest,review,h,'fake'));ck('no_dest_without_grant',dest.exists(),False)
        # Valid typed rule restricted to the training circuit cannot generalize. The independent held-out oracle must catch it.
        wrong=C.rule(['power','c1','?o'],[['voltage','c1','?l'],['current','c1','?r']],[['calc','mul','P','?l','?r','?o']]);notes.append({'case':'training_only_rule','reason':reject('counterexample_reject',lambda:C.exercise(backend,db,wrong))})
        old=p.read_bytes();p.write_bytes(old+b' ');reject('tampered_quarantine',lambda:owner.prepare(p,qid,db));p.write_bytes(old)
        stale=td/'stale.db';stale.write_bytes(B.file_state(db));backend.add(stale,C.fact('voltage','other','4'));reject('stale_base',lambda:owner.prepare(p,qid,stale))
        token=owner.authorize(review,h,h) # owner authorization limited to this synthetic test fixture
        receipt=owner.admit(p,qid,db,dest,review,h,token);ck('admitted',receipt['status'],'ADMITTED_FIXTURE');ck('exact_cell',receipt['cell_id'],review['validation']['cell_id']);ck('source_unchanged',sha(B.file_state(db)),base);ck('output_hash',sha(B.file_state(dest)),receipt['output_sha256']);reject('replayed_grant',lambda:owner.admit(p,qid,db,td/'replay.db',review,h,token));ck('replay_no_effect',(td/'replay.db').exists(),False)
        token=owner.authorize(review,h,h);reject('existing_destination',lambda:owner.admit(p,qid,db,dest,review,h,token));ck('existing_output_unchanged',sha(B.file_state(dest)),receipt['output_sha256'])
        ck('reopen_learned',C.direct_first('What is the power of c1?',backend.native(dest,['c1']),m)['answer'],'180')
        # Transfer to inputs introduced AFTER admission. Test against the same source without the skill.
        for i,(u,r) in enumerate([(12,5),(100,7),(0,9),(-3,4),(25,2),(11,3)]):
            e=f'new{i}';body=[C.fact('voltage',e,str(u)),C.fact('resistance',e,str(r))];control=td/f'control{i}.db';control.write_bytes(B.file_state(db))
            for b in body:backend.add(dest,b);backend.add(control,b)
            q=f'What is the power of {e}?';got=C.direct_first(q,backend.native(dest,[e]),m);ck('transfer_answer',got['answer'],str(Fraction(u*u,r)));ck('transfer_verified',got['verified']);ck('transfer_compiled_cell',any(x['cell']==receipt['cell_id'] for x in got['rows'][0]['proof']));ck('unlearned_control',C.direct_first(q,backend.native(control,[e]),m)['answer'],'UNKNOWN')
        ck('transfer_zero_model_calls',m.calls,[])
        fp,fid=C.quarantine(qdir,'voltage-c0',canon(C.SOURCES['voltage-c0']['proposal']),dest,'synthetic fixture');fr,fh=owner.prepare(fp,fid,dest);out=td/'factlearned.db';fgrant=owner.authorize(fr,fh,fh);frec=owner.admit(fp,fid,dest,out,fr,fh,fgrant);ck('fact_admitted',frec['status'],'ADMITTED_FIXTURE');ck('new_fact_reasoning',C.direct_first('What is the power of c0?',backend.native(out,['c0']),m)['answer'],'144');ck('old_source_no_fact',C.direct_first('What is the power of c0?',backend.native(dest,['c0']),m)['answer'],'UNKNOWN')
        ck('original_unchanged_final',sha(B.file_state(db)),base)
        ck('quarantine_entries',len(list(qdir.glob('*.json'))),10)
        result={'host':platform.platform(),'engine':'native Rust' if exe else 'immutable Python oracle only','model':'synthetic fixture, NOT LLM','checks':dict(COUNTS),'total':sum(COUNTS.values()),'negative':notes,'admission_receipt':receipt,'fact_receipt':frec}
        print('BCE_COMPILER_RESULTS',canon(result),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None)
