"""C8 prospective disjoint WordPiece composition; C6/C7 observations reused."""
import importlib.util,json,math,os,resource,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ENGINE))
import wordpiece_operator as op
c7=op.c7
spec=importlib.util.spec_from_file_location('c6_qualification',HERE.parent/'c6'/'qualify.py')
prev=importlib.util.module_from_spec(spec);spec.loader.exec_module(prev)
C7_HASH='ee5b5663cf97be2ffc898bcb84310ea10a2184a8d2466a4ab1c6fbbfe48f6f76'
C6_HASH='56d9dd5c311ee37023f393d503dfb149ebb8164f965b5e5cc2bc2b07983c1a5b'
VAL={'positive':'spellbinding mesmerizing exhilarating unmissable impeccable entrancing resplendent enriching'.split(),
     'negative':'unwatchable excruciating cringeworthy underwhelming lackluster deplorable unfunny overlong'.split()}
# Frozen explicit disjoint target words; no screening on them before artifact freeze.
TEST={'positive':'enrapturing unforgettable electrifying transcendent heartening soulful sumptuous rewarding mindblowing showstopping enthralling unparalleled'.split(),
      'negative':'unforgivable unendurable disheartening repulsive grating pointless unremarkable detestable mindnumbing unappealing execrable dispiriting'.split()}
SCREEN={'positive':['The film was thrilling.','The cast was sensationally effective.','A great movie!','The direction was excellent.','The plot was deeply engrossing.','I absolutely loved the final scene.'],
        'negative':['An agonizing movie!','The screenplay was convoluted.','The acting was atrociously poor.','The picture was disastrous.','The plot was a catastrophe.','The movie was regrettable.']}
def protocol():
    d={k:[] for k in ('screen','val','test','val_ood','test_ood')}
    d['screen']=[dict(text=t,label=y) for y,ts in SCREEN.items() for t in ts]
    for s,group in [('val',VAL),('test',TEST)]:
        for y,ws in group.items():
            for i,w in enumerate(ws):
                text=['What a {} film!','The acting seemed {}.','The story, overall, was {}.','A {} movie!'][i%4].format(w)
                assert c7.words(text)==[w]
                d[s].append(dict(text=text,word=w,label=y))
    d['val_ood']=[dict(text=x,label=None) for x in ['The cast was not impeccable.','The film was lovely and dreadful.','The book was splendid.','A film.','The film was rectangular.','The movie was qzxqzxqzx.']]
    d['test_ood']=[dict(text=x,label=None) for x in ['The plot was never thrilling.','The story was awful and brilliant.','The weather was excellent.','The film was possibly excellent.','The film was a polygon.','The film was zzzzzxqqqq.','The movie was excellent but dull.','Was the movie gripping?']]
    return d
def metric(rows,pred):return prev.metrics(rows,pred)
def validgate(m,ood):
    return m['total']>0 and m['wrong']==0 and m['covered']/m['total']>=.90 and ood==0
def pred(a,r):
    fs=c7.words(r['text']);v={op.classify(a,w)[0] for w in (fs or [])}
    return next(iter(v)) if len(v)==1 and None not in v else None
def save(n,x):(HERE/n).write_bytes(op.canonical(x))
def controls():
    rev,weights=c7.c6.SOURCES[c7.MODEL]
    a=dict(schema='BCE-WORDPIECE-1',model=c7.MODEL,revision=rev,weights=weights,fit_sha256='0'*64,table={'excellent':'positive','awful':'negative'},mode='mean',threshold=24,pieces={'un':-60,'##kind':-40,'kind':60,'##ly':40,'kindly':50,'a':0})
    assert op.segment('unkind',a['pieces'])==['un','##kind']
    assert op.segment('kindly',a['pieces'])==['kindly']
    assert op.segment('xyz',a['pieces']) is None
    r=op.execute(a,dict(text='The film was unkind.'))
    assert r['classification']=='negative' and r['truth'] is None and r==json.loads(json.dumps(r))
    assert op.execute(a,dict(text='The film was excellent and awful.'))['classification'] is None
    assert op.execute(a,dict(text='The film was not excellent.'))['classification'] is None
    assert op.classify(dict(a,mode='consensus',pieces=dict(a['pieces'],**{'##kind':60})),'unkind')[0] is None
    for bad in [dict(a,threshold=0),dict(a,pieces={'bad':128}),dict(a,pieces={'####bad':1})]:
        try:op.validate(bad)
        except ValueError:pass
        else:raise AssertionError('malformed artifact')
    return 'PASS'
def main():
    report=dict(source=os.environ.get('GITHUB_SHA'),run=os.environ.get('GITHUB_RUN_ID'),status='HOLD',scope='source WordPiece scalar composition, controlled film-review polarity, no truth')
    try:
        report['source_controls']=controls()
        old=c7.read(HERE.parent/'c7'/'frozen-selected.json');c7.validate(old)
        anchor=c7.read(HERE.parent/'c6'/'candidate.json')
        assert op.digest(old)==C7_HASH and op.digest(anchor)==C6_HASH
        obs=c7.read(HERE.parent/'c7'/'observations.json')
        oldp=c7.read(HERE.parent/'c7'/'protocol.json')
        learned=dict(anchor['table'])
        for row in obs['fit']:
            if row['confidence']>=.60:learned[c7.words(row['text'])[0]]=row['prediction']
        assert old['table']==learned and old['fit_sha256']==op.digest(dict(c6=C6_HASH,fit=obs['fit']))
        p=protocol()
        forbidden=set(learned)|{r['word'] for k in ('fit','val','test','seen') for r in oldp[k]}
        sets=[{r['word'] for r in p[k]} for k in ('val','test')]
        assert not sets[0]&sets[1] and not (sets[0]|sets[1])&forbidden
        save('protocol.json',p);report['counts']={k:len(v) for k,v in p.items()}
        import torch
        torch.set_num_threads(2);torch.set_num_interop_threads(1)
        with tempfile.TemporaryDirectory() as folder:
            tok,teacher,manifest=prev.open_source(c7.MODEL,folder);report['manifest']=manifest
            mapping={0:'negative',1:'positive'}
            assert {i:teacher.config.id2label[i].lower() for i in mapping}==mapping
            screen=prev.infer(tok,teacher,p['screen'],mapping)
            save('screen.json',screen)
            report['screen']=metric(p['screen'],[r['prediction'] for r in screen])
            if not prev.competence(report['screen']):report['status']='HOLD_SOURCE_COMPETENCE';return
            vocab={w:i for w,i in tok.get_vocab().items() if __import__('re').fullmatch(r'(?:##)?[a-z]{1,30}',w)}
            emb=teacher.get_input_embeddings().weight.detach().cpu().float()
            V=torch.nn.functional.normalize(emb,dim=1)
            fitwords=sorted(learned);fitvec=[];labels=[]
            for w in fitwords:
                pieces=op.segment(w,vocab)
                assert pieces==tok.tokenize(w) and pieces
                fitvec.append(V[[vocab[x] for x in pieces]].mean(0));labels.append(1. if learned[w]=='positive' else -1.)
            X=torch.stack(fitvec);y=torch.tensor(labels);mean=X.mean(0);ym=y.mean();cx=X-mean
            coef=cx.T@torch.linalg.solve(cx@cx.T+.20*torch.eye(len(fitvec)),y-ym)
            lex=sorted(vocab);values=((V[[vocab[w] for w in lex]]-mean)@coef+ym)
            scores={w:int(round(max(-1,min(1,v))*127)) for w,v in zip(lex,values.tolist())}
            report['projection']=dict(fit_anchors=len(fitvec),pieces=len(scores),continuations=sum(w.startswith('##') for w in scores),embedding_shape=list(emb.shape),ridge=.20,clipped=sum(abs(v)>1 for v in values.tolist()))
            rev,weights=c7.c6.SOURCES[c7.MODEL]
            def artifact(mode,t):return dict(schema='BCE-WORDPIECE-1',model=c7.MODEL,revision=rev,weights=weights,fit_sha256=old['fit_sha256'],table=learned,mode=mode,threshold=t,pieces=scores)
            arms={f'{m}:{t}':artifact(m,t) for m in op.MODES for t in (16,32,48,64,80)}
            # Segmentation of validation words checked before selecting, no test observations until freeze.
            def parts(rows):
                out=[]
                for r in rows:
                    seg=op.segment(r['word'],vocab)
                    assert seg==tok.tokenize(r['word']),(r['word'],seg,tok.tokenize(r['word']))
                    out.append(seg)
                return out
            valparts=parts(p['val'])
            def assess(a,split,ood,segments):
                rows=p[split];preds=[pred(a,r) for r in rows]
                multi=[i for i,sp in enumerate(segments) if len(sp)>1]
                m=metric(rows,preds);sub=metric([rows[i] for i in multi],[preds[i] for i in multi]) if multi else dict(total=0,correct=0,covered=0,wrong=0)
                bad=sum(pred(a,r) is not None for r in p[ood])
                return dict(metrics=m,multi=sub,ood_false=bad,eligible=validgate(m,bad) and validgate(sub,bad) and len(multi)>=(6 if split=='val' else 12),bytes=len(op.canonical(a)))
            val={k:assess(a,'val','val_ood',valparts) for k,a in arms.items()}
            choice=min(val,key=lambda k:(not val[k]['eligible'],val[k]['metrics']['wrong']+val[k]['ood_false'],-val[k]['metrics']['correct'],-val[k]['multi']['correct'],val[k]['bytes'],k))
            a=arms[choice];op.validate(a)
            report['selection']=dict(choice=choice,eligible=val[choice]['eligible'],validation=val)
            save('frozen-selected.json',a)
            testparts=parts(p['test'])
            save('segmentation.json',dict(val=valparts,test=testparts))
            vo=prev.infer(tok,teacher,p['val'],mapping);to=prev.infer(tok,teacher,p['test'],mapping)
            report['teacher']={'val':metric(p['val'],[r['prediction'] for r in vo]),'test':metric(p['test'],[r['prediction'] for r in to])}
            report['teacher_gate']=all(prev.competence(m) for m in report['teacher'].values())
            save('observations.json',dict(val=vo,test=to))
            report['teacher_peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            del teacher,tok,emb,V
        report['arms_test']={k:assess(a,'test','test_ood',testparts) for k,a in arms.items()}
        morph=dict(old,mode='morph',threshold=48,scores={})
        for name,base in [('c7_whole',old),('c7_morph',morph)]:
            preds=[c7.execute(base,dict(text=r['text']))['classification'] for r in p['test']]
            report[name]=metric(p['test'],preds)
            idx=[i for i,sp in enumerate(testparts) if len(sp)>1]
            report[name+'_multi']=metric([p['test'][i] for i in idx],[preds[i] for i in idx]) if idx else dict(total=0)
        packets=[dict(text=r['text']) for r in p['test']+p['test_ood']]
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);art=t/'a.json';art.write_bytes(op.canonical(a));pack=t/'p.json';pack.write_bytes(op.canonical(packets))
            env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1')
            start=time.perf_counter()
            results=json.loads(subprocess.check_output([sys.executable,'-I',str(ENGINE/'wordpiece_operator.py'),str(art),str(pack),op.digest(a)],cwd=tmp,env=env,timeout=60))
            report['fresh_replay_seconds']=time.perf_counter()-start
            assert results==[op.execute(a,r) for r in packets] and all(x['truth'] is None for x in results)
            report['fresh_parity']=len(results)
            import studio
            packet=t/'one.json';packet.write_bytes(op.canonical(packets[0]))
            assert studio.operate('wordpiece-replay',artifact=str(art),path=str(packet),expected=op.digest(a))==results[0]
            report['studio_operation']='PASS'
        actual=[r['classification'] for r in results[:len(p['test'])]]
        m=metric(p['test'],actual);agree=sum(x==y['prediction'] for x,y in zip(actual,to) if x is not None)
        report['selected_test']=m;report['teacher_agreement']=agree
        report['selected_multi']=report['arms_test'][choice]['multi']
        report['artifact_sha256']=op.digest(a);report['artifact_bytes']=len(op.canonical(a))
        if report['teacher_gate'] and val[choice]['eligible'] and report['arms_test'][choice]['eligible'] and agree/m['covered']>=.90:
            report['status']='BOUNDED_SUBWORD_PASS';save('candidate.json',a)
        else:report['status']='HOLD_SUBWORD_GENERALIZATION'
    except Exception as e:
        report['error']=type(e).__name__+': '+str(e)[:1000]
        raise
    finally:
        save('receipt.json',report);print(json.dumps(report,indent=2))
if __name__=='__main__':main()
