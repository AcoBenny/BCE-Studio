"""Real-model transfer pilot; no credit for fixture proposals. Trusted synthetic source.
Pre-authorized fixture grant ONLY; no general automatic learning authority.
"""
import argparse, json, os, platform, statistics, sys, tempfile, time
from fractions import Fraction
from pathlib import Path
import compiler as C
from compiler import B,canon,sha
from test_compiler import seed
# Prior pilot's peak process measurement, imported under explicit module name.
import importlib.util
spec=importlib.util.spec_from_file_location('frozen_pilot',Path(__file__).resolve().parent.parent/'BCE-012'/'pilot.py')
# Avoid test_bridge module resolution ambiguity: previous module is frozen and uses test_bridge.
prev=importlib.util.module_from_spec(spec);spec.loader.exec_module(prev)

def usage(calls):
    return sum(c['usage']['total_tokens'] for c in calls) if all(c['usage'] is not None for c in calls) else None

def normalized(x):
    if type(x) is str:
        if x=='UNKNOWN':return x
        try:return str(Fraction(x))
        except (ValueError,ZeroDivisionError):pass
    return x

def main():
    p=argparse.ArgumentParser();p.add_argument('exe');p.add_argument('--port',required=True,type=int);p.add_argument('--model',default='qwen3-4b');p.add_argument('--model-pid',type=int);a=p.parse_args()
    model=B.Llama(a.port,a.model,timeout=45);backend=C.Backend(a.exe);rows=[];learn=[]
    print('BCE_TRANSFER_START',canon({'host':platform.platform(),'model':a.model,'scope':'trusted synthetic source, independently specified semantics, pre-authorized disposable fixture only','cases':8,'arms':['unlearned_bce','learned_bce','llm_full_context']}),flush=True)
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);db=d/'base.db';seed(backend,db);basehash=sha(B.file_state(db));qdir=d/'q';owner=C.OwnerSession(backend);current=db
        for source in ('power-v1','voltage-c0'):
            t=time.monotonic();i=len(model.calls);rec={'source':source,'admitted':False,'raw':None}
            try:
                rec['raw']=model.call(C.SYSTEM,C.record(source)['text'],C.SCHEMA)
                qp,qid=C.quarantine(qdir,source,rec['raw'],current,'actual Qwen3 proposal');rec['quarantine_sha256']=qid;review,h=owner.prepare(qp,qid,current);rec['validation']=review['validation'];rec['review_sha256']=h
                grant=owner.authorize(review,h,h) # user explicitly authorizes this synthetic experimental admission, not production admission.
                dest=d/(source+'.db');rec['receipt']=owner.admit(qp,qid,current,dest,review,h,grant);rec['admitted']=True;current=dest
            except (B.Rejected,ValueError,OSError,KeyError,TypeError) as e:rec['reason']=str(e)
            rec['calls']=model.calls[i:];rec['tokens']=usage(rec['calls']);rec['elapsed_ms']=(time.monotonic()-t)*1000;learn.append(rec);print('BCE_TRANSFER_LEARN',canon(rec),flush=True)
        # Distinct later examples. No gold in any prompt. Include fractions, negatives, zero and missing premise.
        cases=[('test0',12,5),('test1',100,7),('test2',0,9),('test3',-3,4),('test4',25,2),('test5',11,3),('test6',17,None),('c0',24,4)]
        learned=current
        # All arms get the same new trusted facts; c0 source fact is only present in the learned DB if its extraction was admitted.
        # For c0, full-context arm gets the source fact; control does not receive it, separating fact acquisition from rule acquisition.
        for ix,(ent,u,r) in enumerate(cases):
            gold=str(Fraction(u*u,r)) if r is not None else 'UNKNOWN';q=f'What is the power of {ent}?';control=d/f'control{ix}.db';target=d/f'transfer{ix}.db';control.write_bytes(B.file_state(db));target.write_bytes(B.file_state(learned))
            if ent!='c0':
                for store in (control,target):
                    backend.add(store,C.fact('voltage',ent,str(u)))
                    if r is not None:backend.add(store,C.fact('resistance',ent,str(r)))
            arms=['unlearned_bce','learned_bce','llm_full_context'];arms=arms[ix%3:]+arms[:ix%3]
            for arm in arms:
                t=time.monotonic();i=len(model.calls);answer=None;reason=None;verified=False;status='HOLD';proof_ids=[]
                try:
                    if arm=='llm_full_context':
                        docs=f'Circuit {ent}: voltage {u} volts. '+(f'Resistance {r} ohms. ' if r is not None else 'Resistance not supplied. ')+'Current is voltage divided by resistance. Power is voltage multiplied by current.'
                        answer=B.answer_text(model.call('Return only JSON {"answer":"..."}. Compute exact rational number (e.g. 7/3) without units, or UNKNOWN if a required fact is missing. Do not invent missing facts.',q+'\n'+docs,B.ANSWER_SCHEMA));status='MODEL_UNVERIFIED'
                    else:
                        # "learned" arm is the actual admitted output ONLY, never injected fixture fallback.
                        result=C.direct_first(q,backend.native(target if arm=='learned_bce' else control,[ent]),model);answer=result['answer'];verified=result['verified'];status=result['status'];reason=result.get('reason');proof_ids=[x['cell'] for row in result.get('rows',[]) for x in row['proof']]
                except (B.Rejected,ValueError,OSError,KeyError,TypeError) as e:reason=str(e)
                calls=model.calls[i:];row={'case':ix,'question':q,'gold':gold,'arm':arm,'answer':answer,'normalized':normalized(answer),'correct':normalized(answer)==gold,'verified':verified,'status':status,'reason':reason,'proof_ids':proof_ids,'calls':calls,'tokens':usage(calls),'elapsed_ms':(time.monotonic()-t)*1000};rows.append(row);print('BCE_TRANSFER_ROW',canon(row),flush=True)
        assert sha(B.file_state(db))==basehash
    summary={}
    for arm in ('unlearned_bce','learned_bce','llm_full_context'):
        rr=[r for r in rows if r['arm']==arm];summary[arm]={'attempted':len(rr),'correct':sum(r['correct'] for r in rr),'verified':sum(r['verified'] for r in rr),'incorrect_verified':sum(r['verified'] and not r['correct'] for r in rr),'tokens':sum(r['tokens'] for r in rr) if all(r['tokens'] is not None for r in rr) else None,'median_ms':statistics.median(r['elapsed_ms'] for r in rr)}
    print('BCE_TRANSFER_SUMMARY',canon({'complete':len(rows)==24,'admitted_sources':[r['source'] for r in learn if r['admitted']],'learning_tokens':sum(r['tokens'] for r in learn) if all(r['tokens'] is not None for r in learn) else None,'learning_elapsed_ms':sum(r['elapsed_ms'] for r in learn),'summary':summary,'model_peak_process_bytes':prev.peak(a.model_pid),'bridge_peak_process_bytes':prev.peak(os.getpid()),'vram_bytes':None,'note':'Synthetic bounded domain; admission requires independently authored source contract; no unrestricted learning or proof of general intelligence.'}),flush=True)
if __name__=='__main__':main()
