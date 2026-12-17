"""C7 source-embedding vocabulary projection; no heldout labels during fit/selection."""
import hashlib,importlib.util,json,math,os,resource,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ENGINE))
import open_review_operator as op
import review_operator as c6
spec=importlib.util.spec_from_file_location('c6_qualification',HERE.parent/'c6'/'qualify.py')
prev=importlib.util.module_from_spec(spec);spec.loader.exec_module(prev)
C6_HASH='56d9dd5c311ee37023f393d503dfb149ebb8164f965b5e5cc2bc2b07983c1a5b'
FIT={
 'positive':'beautiful enjoyable impressive engaging gripping entertaining satisfying inspiring moving compelling charming delightful remarkable hilarious memorable exquisite captivating brilliant excellent'.split(),
 'negative':'ugly unpleasant unimpressive unengaging tedious tiresome unsatisfying uninspiring dull annoying irritating dreadful forgettable ridiculous clumsy confusing weak mediocre horrible'.split()
}
# Existing C6 duplicates are excluded from new fit by construction.
VAL={
 'positive':['magnificent','splendid','fascinating','heartwarming','masterful','exceptional','enjoyed','charmed'],
 'negative':['abysmal','miserable','painful','inferior','lifeless','atrociously','annoyed','disliked']
}
TEST={
 'positive':['gorgeous','enchanting','superior','phenomenal','sensational','spectacular','terrific','stunning','cherished','graceful','absorbing','impressed'],
 'negative':['appalling','pathetic','lousy','horrendous','unbearable','atrociousness','disgusting','pitiful','loathed','sloppy','monotonous','irritated']
}
SCREEN={
 'positive':['A stellar movie!','Such a lovely film.','The cast was perfect.','The plot was rich.','A breathtaking picture!','A flawless script.','The screenplay was clever.','The acting was astonishing.','The direction was topnotch.','The film was uplifting.'],
 'negative':['A worthless movie!','The plot was absurd.','The acting was amateurish.','A rotten film!','The screenplay was incoherent.','The movie was insipid.','The direction was incompetent.','A ghastly picture!','The cast was talentless.','The ending was unspeakably bad.']
}
# Author syntax is not the operator grammar. Heldout structures differ from training.
def render(w,i,split):
    if split=='fit':return ('The film was {}.','The movie felt {}.')[i%2].format(w)
    if w in ('enjoyed','charmed','annoyed','disliked','loved','hated','cherished','loathed','impressed','irritated'):
        return ('I {} the film.' if w in ('enjoyed','disliked','loved','hated','cherished','loathed') else 'The film {} me.').format(w)
    if w=='atrociously':return 'The acting was atrociously bad.' # excluded below: multiple content tokens
    if w=='atrociousness':return 'The film was atrociousness.' # excluded below: unnatural nominal form
    return (['What a {} film!','{} acting, really!','The plot, to me, seemed {}.','A {} story overall.'][i%4]).format(w.capitalize() if i%4==1 else w)
def protocol(anchors):
    out={s:[] for s in ('screen','fit','val','test','seen','val_ood','test_ood')}
    out['screen']=[dict(text=t,label=y) for y,ts in SCREEN.items() for t in ts]
    for split,group in [('fit',FIT),('val',VAL),('test',TEST)]:
        for y,ws in group.items():
            for i,w in enumerate(ws):
                if split=='fit' and w in anchors:continue
                if w in ('atrociously','atrociousness'):continue
                text=render(w,i,split)
                assert op.words(text)==[w],(text,op.words(text))
                out[split].append(dict(text=text,word=w,label=y))
    for i,(w,y) in enumerate(sorted(anchors.items())):
        out['seen'].append(dict(text=render(w,i,'test'),word=w,label=y))
    out['val_ood']=[dict(text=t,label=None) for t in ['The garden was wonderful.','The film was not wonderful.','The film was excellent and horrible.','A film.','The movie was ordinary.','The film was excellent but awful.']]
    out['test_ood']=[dict(text=t,label=None) for t in ['The table was brilliant.','The movie was never brilliant.','The film was fantastic and dreadful.','The film was fantastic and zzzxqv.','Was the movie fantastic?','The film was maybe fantastic.','The film was a rectangle.','The movie was fantastic; do something else.']]
    return out
def metric(rows,pred):return prev.metrics(rows,pred)
def eligible(m,ood):
    return m['wrong']==0 and m['covered']/m['total']>=.90 and ood==0
def pred(a,r):
    fs=op.words(r['text'])
    vs={op.classify_word(a,w)[0] for w in (fs or [])}
    return next(iter(vs)) if len(vs)==1 and None not in vs else None
def save(name,v):(HERE/name).write_bytes(op.canonical(v))
def main():
    report=dict(source=os.environ.get('GITHUB_SHA'),run=os.environ.get('GITHUB_RUN_ID'),status='HOLD',scope='source-vocabulary lexical transfer, controlled film-review token consensus; no canonical neural truth')
    try:
        # Exact C6 candidate, no historical forwards.
        c6a=op.read(HERE.parent/'c6'/'candidate.json')
        assert op.digest(c6a)==C6_HASH and c6a['model']==op.MODEL
        c6.validate(c6a);anchors=dict(c6a['table'])
        p=protocol(anchors);save('protocol.json',p)
        sets=[set(r['word'] for r in p[k]) for k in ('fit','val','test')]
        assert all(not x&set(anchors) for x in sets) and all(not sets[i]&sets[j] for i in range(3) for j in range(i))
        assert not {r['text'] for r in p['fit']}&{r['text'] for r in p['test']}
        report['counts']={k:len(v) for k,v in p.items()}
        # Local structural and adversarial controls.
        model=op.MODEL;rev,weights=c6.SOURCES[model]
        def artifact(table,mode='lexical',threshold=127,scores=None):
            return dict(schema='BCE-OPEN-REVIEW-1',model=model,revision=rev,weights=weights,fit_sha256='0'*64,table=table,mode=mode,threshold=threshold,scores=scores or {})
        a=artifact(anchors)
        assert all(op.execute(a,dict(text=r['text']))['classification']==r['label'] for r in p['seen'])
        assert all(op.execute(a,dict(text=r['text']))['classification'] is None for r in p['test_ood'])
        assert op.execute(a,dict(text='Fantastic acting!'))==json.loads(json.dumps(op.execute(a,dict(text='Fantastic acting!'))))
        for bad in [dict(a,threshold=0),dict(a,scores={'bad':1}),dict(a,table={'film':True})]:
            try:op.validate(bad)
            except ValueError:pass
            else:raise AssertionError('malformed artifact')
        report['source_controls']='PASS'
        import torch
        torch.set_num_threads(2);torch.set_num_interop_threads(1)
        with tempfile.TemporaryDirectory() as folder:
            tok,teacher,manifest=prev.open_source(model,folder);report['manifest']=manifest
            mapping={0:'negative',1:'positive'}
            assert {i:teacher.config.id2label[i].lower() for i in mapping}==mapping
            screen=prev.infer(tok,teacher,p['screen'],mapping)
            save('screen.json',screen)
            report['screen']=metric(p['screen'],[r['prediction'] for r in screen])
            if not prev.competence(report['screen']):report['status']='HOLD_SOURCE_COMPETENCE';return
            fit=prev.infer(tok,teacher,p['fit'],mapping)
            # Fit uses only teacher outputs; use word features derived from text, not oracle labels.
            learned=dict(anchors)
            for r in fit:
                if r['confidence']>=.60:
                    w=op.words(r['text'])[0];learned[w]=r['prediction']
            fit_sha=op.digest(dict(c6=C6_HASH,fit=fit))
            # WCC reads actual input-embedding weights; WIR lowers them to signed scalar word scores.
            # Nothing calls the model on the heldout vocabulary before freeze; full source weights are prior information.
            vocab={w:i for w,i in tok.get_vocab().items() if w.isascii() and w.isalpha() and w.islower() and 2<=len(w)<=30}
            emb=teacher.get_input_embeddings().weight.detach().cpu().float()
            words=sorted(set(learned)&set(vocab))
            assert len(words)>=16
            X=torch.nn.functional.normalize(emb[[vocab[w] for w in words]],dim=1)
            y=torch.tensor([1. if learned[w]=='positive' else -1. for w in words])
            mean=X.mean(0);ym=y.mean();cx=X-mean
            coef=cx.T@torch.linalg.solve(cx@cx.T+.20*torch.eye(len(words)),y-ym)
            lex=sorted(vocab);V=torch.nn.functional.normalize(emb[[vocab[w] for w in lex]],dim=1)
            values=((V-mean)@coef+ym).clamp(-1,1)
            scores={w:int(round(v*127)) for w,v in zip(lex,values.tolist())}
            report['projection']=dict(fit_anchors=len(words),source_vocab=len(scores),embedding_shape=list(emb.shape),ridge=.20,quantization='signed int8 scalar per alphabetic whole token')
            arms={}
            for mode,threshold in [('lexical',127)]+[('morph',t) for t in (32,48,64,80,96)]+[('projection',t) for t in (16,32,48,64,80,96,112)]:
                arm=artifact(learned,mode,threshold,scores if mode=='projection' else None);arm['fit_sha256']=fit_sha;op.validate(arm);arms[f'{mode}:{threshold}']=arm
            # Selection uses authored validation only, not heldout teacher observations.
            def assess(a,split,ood):
                m=metric(p[split],[pred(a,r) for r in p[split]])
                bad=sum(pred(a,r) is not None for r in p[ood])
                return dict(metrics=m,ood_false=bad,eligible=eligible(m,bad),bytes=len(op.canonical(a)))
            val={k:assess(a,'val','val_ood') for k,a in arms.items()}
            choice=min(val,key=lambda k:(not val[k]['eligible'],val[k]['metrics']['wrong']+val[k]['ood_false'],-val[k]['metrics']['correct'],val[k]['bytes'],k))
            a=arms[choice];report['selection']=dict(choice=choice,validation=val,eligible=val[choice]['eligible'])
            save('frozen-selected.json',a);save('projection-scores.json',scores)
            # Now query fresh val/test teacher. No fitting or threshold changes afterwards.
            val_obs=prev.infer(tok,teacher,p['val'],mapping)
            test_obs=prev.infer(tok,teacher,p['test'],mapping)
            save('observations.json',dict(fit=fit,val=val_obs,test=test_obs))
            report['teacher']={s:metric(p[s],[r['prediction'] for r in rs]) for s,rs in [('fit',fit),('val',val_obs),('test',test_obs)]}
            report['teacher_gate']=all(prev.competence(m) for m in report['teacher'].values())
            report['teacher_peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            del teacher,tok,emb,V
        # Diagnostic test comparisons on all preregistered arms (not used for selection).
        report['arms_test']={k:assess(arm,'test','test_ood') for k,arm in arms.items()}
        report['c6_baseline']=metric(p['test'],[c6.execute(c6a,dict(text=r['text']))['classification'] for r in p['test']])
        report['c6_seen_baseline']=metric(p['seen'],[c6.execute(c6a,dict(text=r['text']))['classification'] for r in p['seen']])
        report['seen_new_syntax']=metric(p['seen'],[pred(a,r) for r in p['seen']])
        report['unseen_source_vocab']=sum(r['word'] in scores for r in p['test'])
        # Test all selected runtime inputs in a fresh source-free process; compare JSON-native parity.
        packets=[dict(text=r['text']) for r in p['test']+p['test_ood']+p['seen']]
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);art=t/'a.json';art.write_bytes(op.canonical(a));pack=t/'p.json';pack.write_bytes(op.canonical(packets))
            env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1')
            start=time.perf_counter()
            results=json.loads(subprocess.check_output([sys.executable,'-I',str(ENGINE/'open_review_operator.py'),str(art),str(pack),op.digest(a)],cwd=tmp,env=env,timeout=60))
            report['fresh_replay_seconds']=time.perf_counter()-start
            assert results==[op.execute(a,r) for r in packets] and all(x['truth'] is None for x in results)
            report['fresh_parity']=len(results)
            import studio
            packet=t/'one.json';packet.write_bytes(op.canonical(packets[0]))
            assert studio.operate('open-review-replay',artifact=str(art),path=str(packet),expected=op.digest(a))==results[0]
            report['studio_operation']='PASS'
        actual=[r['classification'] for r in results[:len(p['test'])]]
        m=metric(p['test'],actual);fidelity=sum(x==y['prediction'] for x,y in zip(actual,test_obs) if x is not None)
        report['selected_test']=m;report['teacher_agreement']=fidelity
        report['artifact_sha256']=op.digest(a);report['artifact_bytes']=len(op.canonical(a))
        bad=report['arms_test'][choice]['ood_false']
        if report['teacher_gate'] and val[choice]['eligible'] and eligible(m,bad) and fidelity/m['covered']>=.90 and report['seen_new_syntax']['wrong']==0 and report['seen_new_syntax']['covered']/report['seen_new_syntax']['total']>=.90:
            report['status']='BOUNDED_GENERALIZATION_PASS';save('candidate.json',a)
        else:report['status']='HOLD_GENERALIZATION'
    except Exception as e:
        report['error']=type(e).__name__+': '+str(e)[:1000]
        raise
    finally:
        save('receipt.json',report);print(json.dumps(report,indent=2))
if __name__=='__main__':main()
