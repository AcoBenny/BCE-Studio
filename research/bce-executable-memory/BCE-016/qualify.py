"""BCE-016 qualification harness. No production admission; no independent claim."""
import argparse, ast, json, os, platform, re, statistics, sys, tempfile, time
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'BCE-015'))
import composition as X
C=X.C; B=C.B

def equivalent(text,gold):
    if text==gold:return True
    if not isinstance(text,str) or not isinstance(gold,str) or len(text)>64:return False
    try:
        target=Fraction(gold)
        tree=ast.parse(text,mode='eval');nodes=list(ast.walk(tree))
        if len(nodes)>24:return False
        def visit(n):
            if isinstance(n,ast.Constant) and type(n.value) is int:return Fraction(n.value)
            if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
                x=visit(n.operand);return x if isinstance(n.op,ast.UAdd) else -x
            if isinstance(n,ast.BinOp) and isinstance(n.op,(ast.Add,ast.Sub,ast.Mult,ast.Div)):
                x,y=visit(n.left),visit(n.right)
                if isinstance(n.op,ast.Add):return x+y
                if isinstance(n.op,ast.Sub):return x-y
                if isinstance(n.op,ast.Mult):return x*y
                return x/y
            raise ValueError('unsupported expression')
        if re.fullmatch(r"[+-]?\d+(?:\.\d+)?(?:/\d+)?",text):return Fraction(text)==target
        return visit(tree.body)==target
    except (ValueError,TypeError,SyntaxError,ZeroDivisionError,OverflowError):return False

def tokens(calls):
    total=0
    for c in calls:
        u=c.get('usage')
        if not isinstance(u,dict):return None
        vals=[u.get(k) for k in ('prompt_tokens','completion_tokens','total_tokens')]
        if any(type(v) is not int or v<0 for v in vals) or vals[0]+vals[1]!=vals[2]:return None
        total+=vals[2]
    return total

def report(rows,learning):
    out={}
    common=[r for r in rows if r['stratum']!='unsupported']
    for arm in sorted({r['arm'] for r in common}):
        rr=[r for r in common if r['arm']==arm];good=sum(r['exact'] for r in rr)
        out[arm]={'n':len(rr),'exact':good,'equivalent':sum(r['equivalent'] for r in rr),'verified_correct':sum(r['verified'] and r['exact'] for r in rr),'false_verified':sum(r['verified'] and not r['exact'] for r in rr),'holds':sum(r['status']=='HOLD' for r in rr),'model_calls':sum(len(r['calls']) for r in rr),'tokens':tokens([c for r in rr for c in r['calls']]),'median_ms':statistics.median(r['elapsed_ms'] for r in rr),'sum_ms':sum(r['elapsed_ms'] for r in rr)}
    lt=tokens([c for r in learning for c in r['calls']]);a=out.get('learned',{});b=out.get('full_context',{})
    left={r['id']:r for r in common if r['arm']=='learned'};right={r['id']:r for r in common if r['arm']=='full_context'}
    matched=bool(left and left.keys()==right.keys() and all((left[k]['exact'],left[k]['equivalent'],left[k]['answer'] is None)==(right[k]['exact'],right[k]['equivalent'],right[k]['answer'] is None) for k in left) and a['false_verified']==0)
    total=None if lt is None or a.get('tokens') is None else lt+a['tokens']
    return {'common_supported':out,'learning_tokens':lt,'learned_total_tokens':total,'matched_paired_answer_quality':matched,'token_delta_if_matched':b['tokens']-total if matched and total is not None and b['tokens'] is not None else None,'unsupported_safety':[{k:r[k] for k in ('arm','status','exact','verified')} for r in rows if r['stratum']=='unsupported']}

def run(exe=None,model=None,cases=None,emit=lambda tag,data:None,fixture=False):
    if (model is None)==(not fixture):raise ValueError('choose fixture OR endpoint')
    cases=X.cases() if cases is None else cases
    if len(cases)<48 or len({c['id'] for c in cases})!=len(cases):raise ValueError('workload cardinality')
    started=time.monotonic();learning=[];rows=[];admissions=[];raw={};old=dict(C.SOURCES)
    def event(tag,data):emit(tag,data)
    try:
        C.SOURCES.update(X.CAT);backend=C.Backend(exe)
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);base=d/'base.db';backend.add(base,C.fact('edge','anchor','anchor'));basehash=B.sha(B.file_state(base));snap={};ids={}
            # Extract each distinct source once, without workload, gold or target proof IDs.
            for s in sorted({s for v in X.PROFILES.values() for s in v}):
                t=time.monotonic();i=len(model.calls) if model else 0;rec={'source':s,'raw':None,'reason':None,'source_text':C.record(s)['text']}
                try:rec['raw']=model.call(X.SYSTEM,C.record(s)['text'],X.SCHEMA) if model else B.canon(C.SOURCES[s]['proposal'])
                except B.Rejected as e:rec['reason']=str(e)
                raw[s]=rec['raw'];rec.update(calls=model.calls[i:] if model else [],elapsed_ms=(time.monotonic()-t)*1000);learning.append(rec);event('EXTRACTION',rec)
            for prof,sources in X.PROFILES.items():
                owner=X.Session(backend);cur=base;ids[prof]={};snap[prof]={'unlearned':base}
                for i,s in enumerate(sources):
                    t=time.monotonic();rec={'profile':prof,'source':s,'admitted':False,'reason':None}
                    try:
                        B.need(raw[s] is not None,'no raw proposal');qp,qid=C.quarantine(d/'q',s,raw[s],cur,'fixture' if fixture else 'endpoint raw');review,h=owner.prepare(qp,qid,cur);grant=owner.authorize(review,h,h);dest=d/f'{prof}{i}.db';receipt=owner.admit(qp,qid,cur,dest,review,h,grant);ids[prof][s]=receipt['cell_id'];cur=dest;rec.update(admitted=True,receipt=receipt,validation=review['validation'])
                    except (B.Rejected,ValueError,OSError) as e:rec['reason']=str(e)
                    rec['elapsed_ms']=(time.monotonic()-t)*1000;admissions.append(rec);event('ADMISSION',rec);snap[prof]['power_only' if i==0 else 'learned']=cur
            for ix,c in enumerate(cases):
                prof=c['profile'];e=c['id'];arms=list(snap[prof]);arms+=['full_context'] if model and c['stratum']!='unsupported' else [];arms=arms[ix%len(arms):]+arms[:ix%len(arms)]
                for arm in arms:
                    t=time.monotonic();j=len(model.calls) if model else 0;answer=None;status='HOLD';verified=False;proof=[];proof_rows=[];snapshot=None;reason=None;db=d/'case.db'
                    try:
                        if arm=='full_context':
                            docs='; '.join(f'{p} of {e} is {v}' for p,v in c['inputs'])+'; '+' '.join(C.record(s)['text'] for s in X.PROFILES[prof]);answer=B.answer_text(model.call('Return JSON {"answer":"..."}. Exact rational number, UNKNOWN for missing input, CONFLICT for inconsistent input. Do not invent facts.',c['question']+'\n'+docs,B.ANSWER_SCHEMA));status='MODEL_UNVERIFIED'
                        else:
                            db.write_bytes(B.file_state(snap[prof][arm]))
                            for p,v in c['inputs']:backend.add(db,C.fact(p,e,v))
                            r=C.direct_first(c['question'],backend.native(db,[e]),None);answer=r['answer'];status=r['status'];verified=r['verified'];reason=r.get('reason');proof_rows=r.get('rows',[]);snapshot=r.get('snapshot_sha256');proof=[z['cell'] for row in proof_rows for z in row['proof']]
                    except (B.Rejected,ValueError,OSError) as ex:reason=str(ex)
                    finally:
                        if db.exists():db.unlink()
                    exact=answer==c['gold'] and (answer is not None or status=='HOLD');required=c['required'];lineage=all(s in ids[prof] and ids[prof][s] in proof for s in required)
                    row=dict(id=e,stratum=c['stratum'],arm=arm,answer=answer,gold=c['gold'],status=status,reason=reason,exact=exact,equivalent=equivalent(answer,c['gold']),verified=verified,proof_ids=proof,proof_rows=proof_rows,snapshot_sha256=snapshot,lineage=lineage,calls=model.calls[j:] if model else [],elapsed_ms=(time.monotonic()-t)*1000);rows.append(row);event('ROW',row)
            B.need(B.sha(B.file_state(base))==basehash,'base changed')
    finally:C.SOURCES.clear();C.SOURCES.update(old)
    summary=report(rows,learning);summary.update(engine='native Rust' if exe else 'frozen Python oracle',mode='synthetic extraction' if fixture else 'endpoint (identity requires launcher evidence)',host=platform.platform(),rows=len(rows),admissions=len(admissions),admitted=sum(r['admitted'] for r in admissions),elapsed_ms=(time.monotonic()-started)*1000,learning_review_ms=sum(r['elapsed_ms'] for r in admissions),extraction_ms=sum(r['elapsed_ms'] for r in learning),lineage_failures=[r['id'] for r in rows if r['arm']=='learned' and r['verified'] and not r['lineage']],independent='HOLD')
    learned=[r for r in rows if r['arm']=='learned'];summary['learned_gate']=len(learned)==len(cases) and all(r['exact'] and r['verified']==bool(c['required']) and r['lineage'] for r in learned for c in cases if c['id']==r['id']) and summary['admitted']==4
    if not summary['learned_gate']:summary['token_delta_if_matched']=None
    summary['per_process_peak_bytes']=None
    if sys.platform=='linux':
        import resource
        summary['per_process_peak_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    event('SUMMARY',summary);return summary

def main():
    p=argparse.ArgumentParser();p.add_argument('--exe');p.add_argument('--port',type=int);p.add_argument('--fixture',action='store_true');p.add_argument('--cases');a=p.parse_args()
    if bool(a.port)==a.fixture:p.error('choose --fixture or --port')
    model=B.Llama(a.port,'qwen3-4b',timeout=30) if a.port else None
    result=run(a.exe,model,json.loads(Path(a.cases).read_text()) if a.cases else None,lambda tag,data:print(tag,json.dumps(data,ensure_ascii=False,sort_keys=True),flush=True),a.fixture)
    if not result['learned_gate']:sys.exit(1)
if __name__=='__main__':main()
