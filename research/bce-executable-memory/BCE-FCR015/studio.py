"""BCE Studio Alpha source UI. Offline, structured cognitive queries."""
import os, sys, json, threading, queue, hashlib, gc
from pathlib import Path
from types import SimpleNamespace
import c25_scope
C25_SCOPE=False
ROOT=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
if getattr(sys,'frozen',False):
    manifest=json.loads((ROOT/'studio-manifest.json').read_text())
    for name,digest in manifest.items():
        target=(ROOT/name).resolve()
        if not target.is_relative_to(ROOT):raise RuntimeError('Distribution path escape: '+name)
        with target.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
        if actual!=digest:
            raise RuntimeError('Distribution checksum mismatch: '+name)
    C25_SCOPE=c25_scope.load(ROOT,manifest)
BASE=ROOT.parent if ROOT.name=='BCE-FCR015' else ROOT
sys.path.insert(0,str(BASE/'BCE-FCR014'))
import pilot
p=pilot.p
p.identity=pilot.recover_identity
p.mutation=pilot.atomic_mutation
p.open_core=lambda path,mode,budget: pilot.OPEN_CORE(path,mode,budget) if path.name.endswith('.fcr013-stage') else pilot.open_existing(path,mode,budget)
if os.name=='nt':
    def flush(path):
        with open(path,'r+b') as f: os.fsync(f.fileno())
    p.fsync=flush
HOME=Path(os.environ.get('LOCALAPPDATA') or Path.home())/'BCE-Studio'
def compile_fixture(path,expected):
    sys.path.insert(0,str(BASE/'BCE-FCR003'))
    import compiler
    source=Path(path)
    if source.stat().st_size>4*1024*1024:raise ValueError('Source exceeds 4 MiB')
    return compiler.extract(json.loads(source.read_text(encoding='utf-8')),expected)

# C3 uses its own typed sidecar, never changes the FCR013 graph schema.
_C3_GOVERNOR=None
_C3_PROFILE=None
def c3_store():
    import adaptive_memory
    global _C3_GOVERNOR,_C3_PROFILE
    HOME.mkdir(parents=True,exist_ok=True)
    if _C3_GOVERNOR is None or _C3_PROFILE!=HOME.resolve():
        _C3_GOVERNOR=adaptive_memory.Governor();_C3_PROFILE=HOME.resolve()
    return adaptive_memory.Store(HOME/'cognitive-memory.db',_C3_GOVERNOR)

def execute_goal(packet,memory):
    import carrier_spark
    requests=carrier_spark.memory_requests(memory)
    if requests:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'queries.json'
            path.write_text(json.dumps(requests),encoding='utf-8')
            evidence=operate('ask-many',packet=str(path))['results']
        return carrier_spark.solve_memory(packet,memory,evidence)
    return carrier_spark.solve(packet)

def operate(op,**kw):
    global _C3_GOVERNOR,_C3_PROFILE
    if C25_SCOPE:c25_scope.check_operation(op,kw)
    if op.startswith('product-'):
        import studio_product as sp
        base=kw.get('profile_root') if 'profile_root' in kw else HOME/'c20-profiles'
        profile=sp.Profile(base,kw.get('profile','default'))
        args={k:v for k,v in kw.items() if k not in ('profile_root','profile')}
        return sp.dispatch(op[8:],profile,**args)
    if op.startswith('hybrid-'):
        import hybrid_engine as he
        if 'db' in kw:db=kw['db']
        else:
            HOME.mkdir(parents=True,exist_ok=True);db=HOME/'c19-registry.sqlite'
        with he.Registry(db) as r:
            args={k:v for k,v in kw.items() if k!='db'}
            methods={'hybrid-activate':r.activate,'hybrid-finite':r.finite,'hybrid-text':r.text,'hybrid-rollback':r.rollback,'hybrid-invalidate':r.invalidate,'hybrid-status':r.status}
            return methods[op](**args)
    if op in ('profile-export','profile-restore'):
        import profile_backup
        if op=='profile-export':return profile_backup.export_profile(HOME,kw['archive'],p)
        result=profile_backup.restore_profile(HOME,kw['archive'],p)
        _C3_GOVERNOR=None;_C3_PROFILE=None
        return result
    if op in ('brain-build','brain-verify'):
        import brain_container
        if op=='brain-build':
            return brain_container.build(kw['source'],kw['target'],cancel=kw.get('cancel'))
        return brain_container.verify(kw['target'],expected=kw.get('expected'))
    if op=='cognitive-progressive-compile':
        import progressive_compiler as pc
        return pc.compile_file(kw['path'],kw['expected'],kw['target'])
    if op=='cognitive-progressive-run':
        import progressive_compiler as pc
        return pc.run(kw['artifact'],kw['expected'],{'group':kw['group'],'x':kw['x']})
    if op=='brain-generate':
        if kw.get('adaptive'):
            import adaptive_decoder
            return adaptive_decoder.generate(kw['path'],kw['expected'],kw['text'],kw['max_new_tokens'],budget=kw.get('budget',adaptive_decoder.DEFAULT_BUDGET),cancel=kw.get('cancel'),on_token=kw.get('on_token'))
        import neural_generation
        return neural_generation.generate(kw['path'],kw['expected'],kw['text'],kw['max_new_tokens'],cancel=kw.get('cancel'),on_token=kw.get('on_token'))
    if op=='decoder-probe':
        import llama_decoder
        return llama_decoder.probe(kw['path'],kw['expected'],kw['text'])
    if op=='inspect-gguf':
        import gguf_inspector
        return gguf_inspector.inspect_model(kw['path'],full_hash=kw.get('full_hash',True))
    if op=='bundled-context':
        import contextual_product
        return contextual_product.execute(ROOT,kw['route'],[{'text':kw['text']}])
    if op=='context-compile':
        import contextual_compiler
        return contextual_compiler.compile_archive(kw['folder'],kw['target'])
    if op=='context-adaptive':
        import adaptive_contextual, contextual_operator
        packet=contextual_operator.read(kw['path'])
        return adaptive_contextual.run(kw['artifact'],[packet] if isinstance(packet,dict) else packet,kw['expected'],budget=kw.get('budget',adaptive_contextual.DEFAULT_BUDGET),batch=kw.get('batch',8))
    if op=='context-replay':
        import contextual_operator
        return contextual_operator.run(kw['artifact'],contextual_operator.read(kw['path']),kw['expected'])
    if op=='wordpiece-replay':
        import wordpiece_operator
        return wordpiece_operator.run(kw['artifact'],wordpiece_operator.c7.read(kw['path']),kw['expected'])
    if op=='open-review-replay':
        import open_review_operator
        return open_review_operator.run(kw['artifact'],open_review_operator.read(kw['path']),kw['expected'])
    if op=='review-replay':
        import review_operator
        return review_operator.run(kw['artifact'],review_operator.read(kw['path']),kw['expected'])
    if op=='nli-replay':
        import nli_operator
        return nli_operator.run(kw['artifact'],nli_operator.read(kw['path']),kw['expected'])
    if op in ('semantic-compile','semantic-input','semantic-replay'):
        import semantic_bridge as sb
        if op=='semantic-compile':
            import contrast_compiler as cc
            selected,_,_=cc.train(cc.load_archive(kw['path']))
            artifact=selected['artifact']
            with Path(kw['target']).open('xb') as out:out.write(sb.canonical(artifact))
            return dict(status='QUARANTINED',validation=selected['validation'],bytes=selected['bytes'],
                        artifact_sha256=hashlib.sha256(sb.canonical(artifact)).hexdigest(),admitted_neural_cells=0)
        artifact=sb.validate(sb.read(kw['artifact']))
        if op=='semantic-input':
            import contrast_compiler as cc
            groups=cc.load_archive(kw['path'])
            selected=[r for r in groups if r['subject']==kw['subject'] and r['template']==kw['template']]
            if len(selected)!=1:raise ValueError('archived group not found')
            packet=cc.packet(artifact,selected[0])
            with Path(kw['target']).open('xb') as out:out.write(sb.canonical(packet))
            return dict(status='QUARANTINED',subject=kw['subject'],template=kw['template'],layer=artifact['layer'])
        if hashlib.sha256(sb.canonical(artifact)).hexdigest()!=kw['expected'].lower():raise ValueError('artifact checksum')
        return sb.execute(artifact,sb.read(kw['path']))
    if op=='goal':
        import carrier_spark
        packet=carrier_spark.read_packet(kw['path'])
        memory=packet.pop('memory',[])
        if any(k in packet for k in ('refs','cache_mode','ram_budget')):
            mode=packet.pop('cache_mode','direct');budget=packet.pop('ram_budget',32768)
            store=c3_store()
            try:result=store.execute(packet,lambda p:execute_goal(p,memory),mode,budget,cacheable=not memory)
            finally:store.close()
        else:result=execute_goal(packet,memory)
        with Path(kw['target']).open('x',encoding='utf-8') as out:json.dump(result,out,indent=2)
        return result
    if op in ('c3-change','c3-stats'):
        import carrier_spark
        store=c3_store()
        try:
            if op=='c3-stats':return store.stats()
            cmd=carrier_spark.read_packet(kw['path'])
            action=cmd.pop('action')
            if action=='register' and set(cmd)=={'name','revision','fragment','depends'}:return store.register(**cmd)
            if action=='consolidate' and set(cmd)=={'name','revision','refs'}:return store.consolidate(**cmd)
            if action=='mask' and set(cmd)=={'name','revision','active'}:return store.mask(**cmd)
            raise ValueError('C3 command fields')
        finally:store.close()
    if op=='compose':
        import cognitive_ops
        source=Path(kw['path'])
        if source.stat().st_size>1048576:raise ValueError('packet size')
        result=cognitive_ops.learn(json.loads(source.read_text(encoding='utf-8')))
        with Path(kw['target']).open('x',encoding='utf-8') as out:json.dump(result,out,indent=2)
        return result
    if op=='replay':
        import unified_converter
        source=Path(kw['path'])
        if source.stat().st_size>4*1024*1024:raise ValueError('artifact size')
        result=json.loads(source.read_text(encoding='utf-8'))
        return dict(status='experimental_operator_replay',output=unified_converter.replay(result['artifact'],kw['vector']))
    if op=='neural':
        import unified_converter
        result=unified_converter.convert(kw['path'],kw['expected'])
        target=Path(kw['target'])
        with target.open('x',encoding='utf-8') as out:json.dump(result,out,indent=2)
        return {k:v for k,v in result.items() if k!='artifact'}
    if op=='compile':return compile_fixture(kw['path'],kw['expected'])
    HOME.mkdir(parents=True,exist_ok=True)
    return p.run(SimpleNamespace(db=str(HOME/'memory.db'),mode='unified',budget=8192,op=op,**kw))
def smoke():
    import tempfile
    global HOME
    with tempfile.TemporaryDirectory() as tmp:
        HOME=Path(tmp)/'profile'; packet=Path(tmp)/'packet.json'; backup=Path(tmp)/'backup.zip'
        packet.write_text(json.dumps(dict(nodes=['alpha','beta'],edges=[['alpha','beta']],facts=[dict(node='beta',source='fixture',fact='known',revision=0,sign=1)])))
        operate('import',packet=str(packet))
        args=dict(seed=['alpha'],fact='known',word=None,limit=p.MAX_NODES)
        assert operate('ask',**args)['status']=='supported'
        assert operate('ask',**dict(args,fact='absent'))['status']=='unknown'
        operate('consolidate',seed=['alpha'],fact='known')
        operate('export',archive=str(backup))
        (HOME/'memory.db').unlink()
        operate('restore',archive=str(backup))
        assert operate('ask',**args)['status']=='supported'
        main(test=True, backup=backup, fixture=Path(tmp)/'sint.json')
    return 0

def neural_smoke(source,expected):
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/'operator.json'
        result=operate('neural',path=source,expected=expected,target=str(target))
        assert result['admitted_cells']==0 and result['selected'] in result['arms']
        output=operate('replay',path=str(target),vector=[1.0]*64)
        assert len(output['output'])==32
        try:operate('neural',path=source,expected='0'*64,target=str(Path(tmp)/'bad.json'))
        except ValueError:pass
        else:raise AssertionError('bad digest accepted')
        print('MB2_NEURAL: bounded conversion/export/replay and wrong digest PASS',json.dumps(result))
    return 0

def main(test=False, backup=None, fixture=None, context_test=False, product_test=False, startup_probe=False):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root=tk.Tk();root.title('BCE Studio | Alpha');root.geometry('900x620');root.minsize(680,460)
    root.configure(bg='#000000')
    style=ttk.Style(root);style.theme_use('clam')
    style.configure('.',background='#101c30',foreground='#e4efff',fieldbackground='#0a1220',font=('Segoe UI',11))
    style.configure('TFrame',background='#000000');style.configure('TNotebook',background='#05070c');style.configure('TNotebook.Tab',padding=(14,8));style.map('TNotebook.Tab',background=[('selected','#244b83')]);style.configure('TButton',padding=8);style.map('TButton',background=[('active','#244b83')])
    style.configure('Primary.TButton',background='#244b83',foreground='#ffffff',padding=9);style.map('Primary.TButton',background=[('disabled','#172338'),('active','#3569a9')])
    shell=ttk.Frame(root,padding=16);shell.pack(fill='both',expand=True)
    ttk.Label(shell,text='BCE STUDIO  /  LOCAL COGNITION',font=('Segoe UI',18,'bold')).pack(anchor='w')
    status=tk.StringVar(value='Offline • Structured knowledge • Ready')
    ttk.Label(shell,textvariable=status).pack(anchor='w',pady=(4,12))
    from studio_view_state import NAV
    from studio_workflow import BeginnerStudio
    nav=ttk.Notebook(shell);nav.pack(fill='both',expand=True)
    # Beginner pages scroll independently; the original tabs and diagnostic output remain in Advanced.
    def scroll_page():
        page=ttk.Frame(nav);canvas=tk.Canvas(page,bg='#000000',highlightthickness=0)
        bar=ttk.Scrollbar(page,orient='vertical',command=canvas.yview);canvas.configure(yscrollcommand=bar.set)
        bar.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True)
        inner=ttk.Frame(canvas,padding=12);win=canvas.create_window(0,0,anchor='nw',window=inner)
        inner.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>',lambda e:canvas.itemconfigure(win,width=e.width))
        # Keyboard focus reveals controls within the scrollable page.
        def reveal(e):
            w=e.widget
            if not str(w).startswith(str(inner)+'.'):return
            total=max(1,inner.winfo_height());y=w.winfo_rooty()-inner.winfo_rooty()
            origin=canvas.canvasy(0);height=canvas.winfo_height()
            if y<origin:canvas.yview_moveto(y/total)
            elif y+w.winfo_height()>origin+height:canvas.yview_moveto(max(0,(y+w.winfo_height()-height)/total))
        root.bind('<FocusIn>',reveal,add='+')
        return page,inner
    home_page,home=scroll_page();models_page,models=scroll_page();settings_page,settings=scroll_page()
    advanced=ttk.Frame(nav,padding=4)
    for page,name in zip((home_page,models_page,settings_page,advanced),NAV):nav.add(page,text=name)
    advanced_selector=ttk.Combobox(advanced,state='readonly');advanced_selector.pack(fill='x',pady=(0,4))
    tabs=ttk.Notebook(advanced);tabs.pack(fill='both',expand=True)
    brain=ttk.Frame(tabs,padding=12);memory=ttk.Frame(tabs,padding=12)
    tabs.add(brain,text='Main Brain');tabs.add(memory,text='Second Brain')
    compiler_tab=ttk.Frame(tabs,padding=12);tabs.add(compiler_tab,text='Compiler')
    seed=tk.StringVar();fact=tk.StringVar();node=tk.StringVar()
    for label,var in [('Seed node(s), comma separated',seed),('Fact / predicate',fact)]:
        ttk.Label(brain,text=label).pack(anchor='w');ttk.Entry(brain,textvariable=var).pack(fill='x',pady=(0,8))
    actions=ttk.Frame(brain);actions.pack(fill='x')
    output=tk.Text(advanced,height=14,bg='#080e19',fg='#d8eaff',insertbackground='white',wrap='word',font=('Consolas',10),state='disabled')
    output.pack(fill='both',expand=True,pady=(10,0))
    beginner=None;buttons=[];results=queue.Queue();busy=False;pending_done=None;pending_op=None;last_product=None;pending_current=None;pending_observe=None;pending_event=None
    worker_thread=None;worker_gc_enabled=False
    def show(value):
        output.configure(state='normal');output.delete('1.0','end');output.insert('end',json.dumps(value,indent=2,ensure_ascii=False));output.configure(state='disabled')
    def poll():
        nonlocal busy,pending_done,pending_op,last_product,pending_current,pending_observe,pending_event,worker_thread,worker_gc_enabled
        try: ok,value=results.get_nowait()
        except queue.Empty: root.after(60,poll);return
        current=pending_current is None or pending_current()
        if ok=='PROGRESS':
            if not current:root.after(0,poll);return
            status.set('Converting • '+str(value['done'])+' / '+str(value['total'])+' bytes')
            if pending_event:pending_event(ok,value)
            root.after(0,poll);return
        if ok=='TOKEN':
            if not current:root.after(0,poll);return
            output.configure(state='normal');output.insert('end',value['piece']);output.see('end');output.configure(state='disabled')
            if pending_event:pending_event(ok,value)
            root.after(0,poll);return
        # Terminal results are enqueued before the worker exits. Join before
        # allowing GC or another operation; Tk cycles must die on the UI thread.
        if worker_thread is not None:
            worker_thread.join();worker_thread=None
        if worker_gc_enabled:
            try:gc.collect()
            finally:gc.enable();worker_gc_enabled=False
        busy=False
        for b in buttons:b.configure(state='normal')
        status.set('Offline • '+('Completed' if ok else 'Operation refused / failed'))
        if not current:
            last_product=None;show({'status':'STALE_OPERATION'});pending_done=None;pending_op=None;pending_current=None;pending_observe=None;pending_event=None
            if beginner is not None:beginner.render()
            return
        if pending_op in ('product-inspect','product-confirm-rights','product-revoke-rights','product-prepare','product-convert','product-archive','product-validate','product-load','product-recover','product-run'):
            last_product=value
            if isinstance(value,dict):status.set('Offline • '+str(value.get('status',value.get('route','REFUSED' if not ok else 'Completed'))))
        if isinstance(value,dict) and value.get('observation_state') in ('PENDING','VERIFIED','REFUSED'):
            state=value['observation_state']
            status.set({'PENDING':'Offline • Provisional observation — not confirmed',
                        'VERIFIED':'Offline • Exact observation confirmed — not semantic truth',
                        'REFUSED':'Offline • Deterministic refusal — not an answer'}[state])
        elif isinstance(value,dict) and value.get('persisted') is False:
            status.set('Offline • Private run — not stored or confirmed')
        elif isinstance(value,dict) and value.get('route')=='CONFLICT':
            status.set('Offline • Conflict — answer withheld')
        show(value)
        callback=pending_done;observe=pending_observe;pending_done=None;pending_op=None;pending_current=None;pending_observe=None;pending_event=None
        if observe:observe(value)
        if ok and callback:callback(value)
        if beginner is not None:beginner.render()
    def submit(op,done=None,current=None,observe=None,event=None,**kw):
        nonlocal busy,pending_done,pending_op,pending_current,pending_observe,pending_event,worker_thread,worker_gc_enabled
        if busy:return
        busy=True;pending_done=done;pending_op=op;pending_current=current;pending_observe=observe;pending_event=event;status.set('Working • '+op)
        if op in ('brain-generate','product-run'):
            output.configure(state='normal');output.delete('1.0','end');output.configure(state='disabled')
            kw['on_token']=lambda event:results.put(('TOKEN',event))
        if op=='hybrid-text':
            output.configure(state='normal');output.delete('1.0','end');output.configure(state='disabled')
        if op in ('product-convert','product-prepare'):
            import time
            last_update=[-1.0]
            def progress(n,total):
                now=time.monotonic()
                if n==total or now-last_update[0]>=.1:
                    results.put(('PROGRESS',{'done':n,'total':total}));last_update[0]=now
                return False
            kw['progress']=progress
        for b in buttons:b.configure(state='disabled')
        if beginner is not None:beginner.render()
        def worker():
            try:
                value=operate(op,**kw)
                refused=isinstance(value,dict) and (value.get('status') in ('GENERATION_REFUSED','CANCELLED') or value.get('route') in ('CONFLICT','UNKNOWN','CANCELLED') or (isinstance(value.get('result'),dict) and value['result'].get('status')=='GENERATION_REFUSED'))
                results.put((not refused,value))
            except Exception as e:results.put((False,{'error':type(e).__name__,'detail':str(e),'receipt':getattr(e,'receipt',None)}))
        # Automatic cyclic GC can otherwise run on the allocating worker and
        # finalize unreachable Tk widgets/variables from a prior render/window.
        # Suspend only for this one worker's lifetime, then collect on the UI.
        worker_gc_enabled=gc.isenabled()
        if worker_gc_enabled:gc.disable()
        try:
            worker_thread=threading.Thread(target=worker,daemon=False)
            worker_thread.start()
        except Exception as e:
            worker_thread=None
            if worker_gc_enabled:gc.enable();worker_gc_enabled=False
            results.put((False,{'error':type(e).__name__,'detail':str(e),'receipt':None}))
        root.after(60,poll)
    def button(parent,label,fn):
        b=ttk.Button(parent,text=label,command=fn);b.pack(side='left',padx=(0,6),pady=4);buttons.append(b);return b
    def scope(op):
        seeds=[x.strip() for x in seed.get().split(',') if x.strip()]
        if not seeds or not fact.get().strip():messagebox.showerror('Required','Enter seed and fact');return
        args=dict(seed=seeds,fact=fact.get().strip())
        if op=='ask':args.update(word=None,limit=p.MAX_NODES)
        submit(op,**args)
    button(actions,'Ask / Evidence',lambda:scope('ask'))
    button(actions,'Consolidate learning',lambda:scope('consolidate'))
    button(actions,'Hypotheses',lambda:scope('hypotheses'))
    ttk.Label(memory,text='Persistent structured knowledge • '+str(HOME)).pack(anchor='w')
    row=ttk.Frame(memory);row.pack(fill='x')
    def choose(op):
        if op=='export':path=filedialog.asksaveasfilename(defaultextension='.zip',filetypes=[('Snapshot','*.zip')])
        else:path=filedialog.askopenfilename(filetypes=[('Knowledge JSON','*.json')] if op=='import' else [('Snapshot','*.zip')])
        if not path:return
        if op=='restore' and not messagebox.askyesno('Restore','Restore selected snapshot? Existing database replacement is subject to engine safeguards.'):return
        submit(op,**({'packet':path} if op=='import' else {'archive':path}))
    for label,op in [('Import JSON','import'),('Export graph backup','export'),('Restore graph backup','restore')]:button(row,label,lambda op=op:choose(op))
    button(row,'Memory stats',lambda:submit('stats'))
    ttk.Label(memory,text='Node history').pack(anchor='w');ttk.Entry(memory,textvariable=node).pack(fill='x')
    hist=ttk.Frame(memory);hist.pack(fill='x');button(hist,'Show history',lambda:submit('history',node=node.get().strip()))
    ttk.Label(compiler_tab,text='SINT-1 / bounded neural operator • not full LLM conversion').pack(anchor='w')
    digest=tk.StringVar();ttk.Label(compiler_tab,text='Expected canonical source SHA-256').pack(anchor='w');ttk.Entry(compiler_tab,textvariable=digest).pack(fill='x')
    def compile_choose():
        path=filedialog.askopenfilename(filetypes=[('SINT-1 JSON','*.json')])
        if path:submit('compile',path=path,expected=digest.get().strip())
    def neural_choose():
        path=filedialog.askopenfilename(filetypes=[('SafeTensors','*.safetensors')])
        if not path:return
        target=filedialog.asksaveasfilename(defaultextension='.json')
        if target:submit('neural',path=path,expected=digest.get().strip(),target=target)
    button(compiler_tab,'Convert tensor (experimental)',neural_choose)
    def replay_choose():
        path=filedialog.askopenfilename(filetypes=[('Operator JSON','*.json')])
        if path:submit('replay',path=path,vector=[1.0]*64)
    button(compiler_tab,'Replay operator (unit vector)',replay_choose)
    def compose_choose():
        path=filedialog.askopenfilename(filetypes=[('Finite operator packet','*.json')])
        if not path:return
        target=filedialog.asksaveasfilename(defaultextension='.json')
        if target:submit('compose',path=path,target=target)
    button(compiler_tab,'Compose finite operators',compose_choose)
    goal_tab=ttk.Frame(tabs,padding=12);tabs.add(goal_tab,text='Cognitive goal')
    ttk.Label(goal_tab,text='Carrier Ripple + SPARK · bounded typed evidence packet').pack(anchor='w')
    def goal_choose():
        path=filedialog.askopenfilename(filetypes=[('Cognitive goal JSON','*.json')])
        if not path:return
        target=filedialog.asksaveasfilename(defaultextension='.json')
        if target:submit('goal',path=path,target=target)
    # Separate tab keeps the existing compiler smoke callback ordering.
    goal_button=ttk.Button(goal_tab,text='Execute goal and export evidence',command=goal_choose)
    goal_button.pack(anchor='w',pady=8);buttons.append(goal_button)
    ttk.Label(goal_tab,text='Persistent typed memory').pack(anchor='w',pady=(12,0))
    c3_row=ttk.Frame(goal_tab);c3_row.pack(fill='x')
    def c3_choose():
        path=filedialog.askopenfilename(filetypes=[('Knowledge revision JSON','*.json')])
        if path:submit('c3-change',path=path)
    button(c3_row,'Apply knowledge revision',c3_choose)
    button(c3_row,'Adaptive memory stats',lambda:submit('c3-stats'))
    full_backup=ttk.Frame(goal_tab);full_backup.pack(fill='x')
    def profile_choose(op):
        if op=='profile-export':
            path=filedialog.asksaveasfilename(defaultextension='.zip',filetypes=[('Studio profile','*.zip')])
        else:
            if HOME.exists():
                messagebox.showinfo('Restore protected','Close Studio and preserve your existing profile folder before restoring. Restore requires a new profile.')
                return
            path=filedialog.askopenfilename(filetypes=[('Studio profile','*.zip')])
        if path:submit(op,archive=path)
    button(full_backup,'Export graph/C3 profile',lambda:profile_choose('profile-export'))
    button(full_backup,'Restore graph/C3 profile',lambda:profile_choose('profile-restore'))
    semantic_tab=ttk.Frame(tabs,padding=12);tabs.add(semantic_tab,text='Semantic diagnostic')
    ttk.Label(semantic_tab,text='Archived activation hypothesis only · no admitted truth').pack(anchor='w')
    semantic_digest=tk.StringVar()
    ttk.Label(semantic_tab,text='Expected semantic artifact SHA-256').pack(anchor='w')
    ttk.Entry(semantic_tab,textvariable=semantic_digest).pack(fill='x')
    def sem_compile():
        path=filedialog.askopenfilename(filetypes=[('MCC008 evidence ZIP','*.zip')])
        if not path:return
        target=filedialog.asksaveasfilename(defaultextension='.json')
        if target:submit('semantic-compile',path=path,target=target)
    def sem_input():
        from tkinter import simpledialog
        path=filedialog.askopenfilename(filetypes=[('MCC008 evidence ZIP','*.zip')])
        if not path:return
        artifact=filedialog.askopenfilename(filetypes=[('Semantic artifact','*.json')])
        if not artifact:return
        subject=simpledialog.askstring('Archived subject','Subject identifier (e.g. elephant)')
        if not subject:return
        template=simpledialog.askstring('Template','shared or shifted',initialvalue='shared')
        if template not in ('shared','shifted'):return
        target=filedialog.asksaveasfilename(defaultextension='.json')
        if target:submit('semantic-input',path=path,artifact=artifact,subject=subject,template=template,target=target)
    def sem_replay():
        artifact=filedialog.askopenfilename(filetypes=[('Semantic artifact','*.json')])
        if not artifact:return
        path=filedialog.askopenfilename(filetypes=[('Activation packet','*.json')])
        if path:submit('semantic-replay',artifact=artifact,path=path,expected=semantic_digest.get().strip())
    sem_row=ttk.Frame(semantic_tab);sem_row.pack(fill='x')
    button(sem_row,'Compile archive',sem_compile)
    button(sem_row,'Extract input',sem_input)
    button(sem_row,'Replay hypothesis',sem_replay)
    def nli_replay():
        artifact=filedialog.askopenfilename(filetypes=[('C5 NLI artifact','*.json')])
        if not artifact:return
        path=filedialog.askopenfilename(filetypes=[('Text pair JSON','*.json')])
        if path:submit('nli-replay',artifact=artifact,path=path,expected=semantic_digest.get().strip())
    button(semantic_tab,'Replay quarantined text relation',nli_replay)
    def review_replay():
        artifact=filedialog.askopenfilename(filetypes=[('C6 review operator','*.json')])
        if not artifact:return
        path=filedialog.askopenfilename(filetypes=[('Review text JSON','*.json')])
        if path:submit('review-replay',artifact=artifact,path=path,expected=semantic_digest.get().strip())
    button(semantic_tab,'Replay review polarity hypothesis',review_replay)
    def open_review_replay():
        artifact=filedialog.askopenfilename(filetypes=[('C7 semantic operator','*.json')])
        if not artifact:return
        path=filedialog.askopenfilename(filetypes=[('Review text JSON','*.json')])
        if path:submit('open-review-replay',artifact=artifact,path=path,expected=semantic_digest.get().strip())
    button(semantic_tab,'Replay generalized review hypothesis',open_review_replay)
    def wordpiece_replay():
        artifact=filedialog.askopenfilename(filetypes=[('C8 WordPiece operator','*.json')])
        if not artifact:return
        path=filedialog.askopenfilename(filetypes=[('Review text JSON','*.json')])
        if path:submit('wordpiece-replay',artifact=artifact,path=path,expected=semantic_digest.get().strip())
    button(semantic_tab,'Replay subword hypothesis',wordpiece_replay)
    def context_replay():
        artifact=filedialog.askopenfilename(filetypes=[('C9 contextual operator','*.zip')])
        if path:=artifact:
            packet=filedialog.askopenfilename(filetypes=[('Context text JSON','*.json')])
            if packet:submit('context-replay',artifact=path,path=packet,expected=semantic_digest.get().strip())
    def context_compile():
        folder=filedialog.askdirectory(title='Verified DistilBERT source folder')
        if not folder:return
        target=filedialog.asksaveasfilename(defaultextension='.zip')
        if target:submit('context-compile',folder=folder,target=target)
    button(semantic_tab,'Compile contextual neural operator',context_compile)
    button(semantic_tab,'Replay contextual neural operator',context_replay)
    def context_adaptive():
        artifact=filedialog.askopenfilename(filetypes=[('C9 contextual operator','*.zip')])
        if not artifact:return
        packet=filedialog.askopenfilename(filetypes=[('Context text or batch JSON','*.json')])
        if packet:submit('context-adaptive',artifact=artifact,path=packet,expected=semantic_digest.get().strip())
    button(semantic_tab,'Adaptive contextual replay (C10)',context_adaptive)
    inspect_tab=ttk.Frame(tabs,padding=12);tabs.add(inspect_tab,text='Inspect Model')
    ttk.Label(inspect_tab,text='GGUF model inventory • read-only • no conversion or inference').pack(anchor='w')
    inspect_hash=tk.BooleanVar(value=True)
    ttk.Checkbutton(inspect_tab,text='Verify full file SHA-256 (may take time for large models)',variable=inspect_hash).pack(anchor='w',pady=4)
    def inspect_choose():
        source=filedialog.askopenfilename(title='Inspect local GGUF model',filetypes=[('GGUF model','*.gguf')])
        if source:submit('inspect-gguf',path=source,full_hash=inspect_hash.get())
    button(inspect_tab,'Inspect Model',inspect_choose)
    ttk.Label(inspect_tab,text='Header-only mode omits source custody. Full report appears below.').pack(anchor='w',pady=4)
    container_tab=ttk.Frame(tabs,padding=12);tabs.add(container_tab,text='BCE Brain')
    ttk.Label(container_tab,text='Build / resume structural container • no inference').pack(anchor='w')
    pause_brain=threading.Event()
    def brain_choose():
        source=filedialog.askopenfilename(title='Local source',filetypes=[('Model files','*.gguf *.safetensors')])
        if not source:return
        target=filedialog.asksaveasfilename(title='New or interrupted BCE Brain',defaultextension='.bcebrain',filetypes=[('BCE Brain','*.bcebrain')])
        if not target:return
        pause_brain.clear()
        submit('brain-build',source=source,target=target,cancel=lambda _:pause_brain.is_set())
    def brain_verify_choose():
        target=filedialog.askopenfilename(filetypes=[('BCE Brain','*.bcebrain')])
        if target:submit('brain-verify',target=target)
    brain_actions=ttk.Frame(container_tab);brain_actions.pack(fill='x')
    button(brain_actions,'Build / Resume',brain_choose)
    button(brain_actions,'Verify Brain',brain_verify_choose)
    ttk.Button(container_tab,text='Pause at checkpoint',command=pause_brain.set).pack(anchor='w')
    ttk.Label(container_tab,text='Resume by selecting the same source and destination. Original stays intact.').pack(anchor='w',pady=4)
    decoder_tab=ttk.Frame(tabs,padding=12);tabs.add(decoder_tab,text='Neural Decoder')
    ttk.Label(decoder_tab,text='Experimental Llama decoder • bounded ASCII • no real-model qualification').pack(anchor='w')
    decoder_sha=tk.StringVar();decoder_text=tk.StringVar()
    ttk.Label(decoder_tab,text='Expected BCE Brain SHA-256').pack(anchor='w')
    ttk.Entry(decoder_tab,textvariable=decoder_sha).pack(fill='x')
    ttk.Label(decoder_tab,text='Prompt (ASCII, supported vocabulary only)').pack(anchor='w')
    ttk.Entry(decoder_tab,textvariable=decoder_text).pack(fill='x',pady=4)
    def decoder_choose():
        source=filedialog.askopenfilename(filetypes=[('BCE Brain','*.bcebrain')])
        if source:submit('decoder-probe',path=source,expected=decoder_sha.get(),text=decoder_text.get())
    button(decoder_tab,'Probe next-token logits',decoder_choose)
    load_tab=ttk.Frame(tabs,padding=12);tabs.add(load_tab,text='Load Brain')
    ttk.Label(load_tab,text='Generate offline • experimental, greedy, ASCII only').pack(anchor='w')
    load_sha=tk.StringVar();load_prompt=tk.StringVar();load_limit=tk.StringVar(value='32')
    for label,var in [('Expected Brain SHA-256',load_sha),('Prompt',load_prompt),('Maximum new tokens (1–512)',load_limit)]:
        ttk.Label(load_tab,text=label).pack(anchor='w');ttk.Entry(load_tab,textvariable=var).pack(fill='x')
    load_budget=tk.StringVar(value='4')
    ttk.Label(load_tab,text='Adaptive array budget (MiB, 1–128)').pack(anchor='w')
    ttk.Entry(load_tab,textvariable=load_budget).pack(fill='x')
    stop_generation=threading.Event()
    load_actions=ttk.Frame(load_tab);load_actions.pack(fill='x')
    def load_generate(adaptive=False):
        if busy:return
        try:
            count=int(load_limit.get())
            if not 1<=count<=512:raise ValueError('limit')
        except ValueError:
            messagebox.showerror('Invalid limit','Enter an integer from 1 to 512');return
        try:
            budget=int(load_budget.get()) if adaptive else 4
            if not 1<=budget<=128:raise ValueError('budget')
        except ValueError:
            messagebox.showerror('Invalid budget','Enter an integer from 1 to 128 MiB');return
        source=filedialog.askopenfilename(filetypes=[('BCE Brain','*.bcebrain')])
        if source:
            stop_generation.clear()
            extra=dict(adaptive=True,budget=budget*1024**2) if adaptive else {}
            submit('brain-generate',path=source,expected=load_sha.get(),text=load_prompt.get(),max_new_tokens=count,cancel=stop_generation.is_set,**extra)
    button(load_actions,'Generate C16',load_generate)
    button(load_actions,'Generate C17 adaptive',lambda:load_generate(True))
    ttk.Button(load_actions,text='Cancel generation',command=stop_generation.set).pack(side='left',padx=4)
    cognition_tab=ttk.Frame(tabs,padding=12);tabs.add(cognition_tab,text='Cognitive Compiler')
    ttk.Label(cognition_tab,text='Experimental finite ReLU compiler • no semantic truth admission').pack(anchor='w')
    cognitive_sha=tk.StringVar();cognitive_group=tk.StringVar(value='0');cognitive_x=tk.StringVar(value='25')
    ttk.Label(cognition_tab,text='Expected source / program SHA-256').pack(anchor='w')
    ttk.Entry(cognition_tab,textvariable=cognitive_sha).pack(fill='x')
    for label,var in [('Group ID',cognitive_group),('Integer input',cognitive_x)]:
        ttk.Label(cognition_tab,text=label).pack(anchor='w');ttk.Entry(cognition_tab,textvariable=var).pack(fill='x')
    def progressive_build():
        if busy:return
        source=filedialog.askopenfilename(filetypes=[('Finite source JSON','*.json')])
        if not source:return
        target=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('Cognitive program','*.json')])
        if target:submit('cognitive-progressive-compile',path=source,expected=cognitive_sha.get(),target=target)
    def progressive_run():
        if busy:return
        try:g=int(cognitive_group.get());x=int(cognitive_x.get())
        except ValueError:messagebox.showerror('Invalid input','Enter integer group and input');return
        source=filedialog.askopenfilename(filetypes=[('Cognitive program','*.json')])
        if source:submit('cognitive-progressive-run',artifact=source,expected=cognitive_sha.get(),group=g,x=x)
    cognitive_actions=ttk.Frame(cognition_tab);cognitive_actions.pack(fill='x')
    button(cognitive_actions,'Compile finite capability',progressive_build)
    button(cognitive_actions,'Execute candidate',progressive_run)
    hybrid_tab=ttk.Frame(tabs,padding=12);tabs.add(hybrid_tab,text='Hybrid')
    ttk.Label(hybrid_tab,text='C19 experimental · hypotheses only · exact requests, no semantic promotion').pack(anchor='w')
    hkind=tk.StringVar(value='text');hsha=tk.StringVar();hprogram=tk.StringVar();hprompt=tk.StringVar(value='ab')
    hlimit=tk.StringVar(value='3');hgroup=tk.StringVar(value='0');hx=tk.StringVar(value='25');hrev=tk.StringVar()
    ttk.Combobox(hybrid_tab,textvariable=hkind,values=('text','finite'),state='readonly').pack(fill='x')
    for label,var in [('Source SHA-256',hsha),('Optional qualified C18 program SHA-256',hprogram),('Text prompt',hprompt),('Token limit',hlimit),('Finite group',hgroup),('Finite input',hx),('Revision ID',hrev)]:
        row=ttk.Frame(hybrid_tab);row.pack(fill='x')
        ttk.Label(row,text=label,width=39).pack(side='left');ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True)
    def hsource():return filedialog.askopenfilename(filetypes=[('Brain or finite JSON','*.bcebrain *.json')])
    def hactivate():
        path=hsource()
        if not path:return
        args=dict(kind=hkind.get(),path=path,expected=hsha.get())
        if hkind.get()=='finite' and hprogram.get():
            prog=filedialog.askopenfilename(filetypes=[('C18 program','*.json')])
            if not prog:return
            args.update(program=prog,program_sha=hprogram.get())
        submit('hybrid-activate',**args)
    def hrun(source=False,audit=False):
        path=hsource() if source else None
        if source and not path:return
        try:
            args=dict(expected=hsha.get(),path=path,audit=audit)
            if hkind.get()=='finite':
                args.update(group=int(hgroup.get()),x=int(hx.get()));op='hybrid-finite'
            else:
                args.update(prompt=hprompt.get(),limit=int(hlimit.get()),persist=messagebox.askyesno('Private history','Save prompt, tokens and output locally for exact reuse? No runs privately without storing them.',default='no'));op='hybrid-text'
        except ValueError:messagebox.showerror('Invalid input','Enter integer values');return
        submit(op,**args)
    def hrevision(op):
        try:rev=int(hrev.get())
        except ValueError:messagebox.showerror('Invalid revision','Enter an integer revision ID');return
        if op=='hybrid-invalidate' and not messagebox.askyesno('Invalidate revision','Permanently quarantine this revision?'):return
        submit(op,kind=hkind.get(),revision=rev)
    ha=ttk.Frame(hybrid_tab);ha.pack(fill='x')
    button(ha,'Activate',hactivate)
    button(ha,'Run with source',lambda:hrun(True))
    button(ha,'Source-free',hrun)
    button(ha,'Audit',lambda:hrun(True,True))
    hb=ttk.Frame(hybrid_tab);hb.pack(fill='x')
    button(hb,'Registry',lambda:submit('hybrid-status'))
    button(hb,'Rollback',lambda:hrevision('hybrid-rollback'))
    button(hb,'Invalidate',lambda:hrevision('hybrid-invalidate'))
    # C20 front door; legacy expert tabs and C9/C10 remain intact.
    flow_tab=ttk.Frame(tabs,padding=6);tabs.insert(0,flow_tab,text='Convert & Run')
    flow_pages=ttk.Notebook(flow_tab);flow_pages.pack(fill='both',expand=True)
    workflow=ttk.Frame(flow_pages,padding=4);profiles=ttk.Frame(flow_pages,padding=4)
    flow_pages.add(workflow,text='Workflow');flow_pages.add(profiles,text='Profiles & registry')
    flow_profile=tk.StringVar(value='default');flow_source=tk.StringVar();flow_brain=tk.StringVar()
    flow_source_sha=tk.StringVar();flow_sha=tk.StringVar();flow_prompt=tk.StringVar();flow_limit=tk.StringVar(value='32')
    flow_route=tk.StringVar(value='C17');flow_stop=threading.Event()
    flow_budget=tk.StringVar(value='4');flow_disk=tk.StringVar(value='64');flow_ram=tk.StringVar(value='512');flow_revision=tk.StringVar()
    def frow(parent,label,var,width=19):
        line=ttk.Frame(parent);line.pack(fill='x')
        ttk.Label(line,text=label,width=width).pack(side='left')
        ttk.Entry(line,textvariable=var).pack(side='left',fill='x',expand=True)
        return line
    frow(workflow,'Profile name',flow_profile)
    sr=frow(workflow,'Source GGUF',flow_source)
    def choose_flow_source():
        chosen=filedialog.askopenfilename(filetypes=[('GGUF','*.gguf')])
        if chosen:
            flow_source.set(chosen);flow_source_sha.set('')
    button(sr,'Browse',choose_flow_source)
    br=frow(workflow,'BCE Brain',flow_brain)
    button(br,'Open',lambda:flow_brain.set(filedialog.askopenfilename(filetypes=[('BCE Brain','*.bcebrain')]) or flow_brain.get()))
    button(br,'Save as',lambda:flow_brain.set(filedialog.asksaveasfilename(defaultextension='.bcebrain',filetypes=[('BCE Brain','*.bcebrain')]) or flow_brain.get()))
    frow(workflow,'Source SHA-256',flow_source_sha);frow(workflow,'Brain SHA-256',flow_sha)
    frow(workflow,'Prompt (ASCII)',flow_prompt)
    line=frow(workflow,'Token limit',flow_limit)
    ttk.Combobox(line,textvariable=flow_route,values=('C17','C19') if not getattr(sys,'frozen',False) else ('C17',),state='readonly',width=7).pack(side='left')
    flow_epoch=[0]
    def flow_changed(*unused):flow_epoch[0]+=1
    for var in (flow_profile,flow_source,flow_brain,flow_source_sha,flow_sha,flow_prompt,flow_limit,flow_route):var.trace_add('write',flow_changed)
    def fs(op,done=None,**args):
        epoch=flow_epoch[0]
        snapshot=(flow_profile.get(),flow_source.get(),flow_brain.get(),flow_source_sha.get(),flow_sha.get(),flow_prompt.get(),flow_limit.get(),flow_route.get())
        def current():return flow_epoch[0]==epoch and snapshot==(flow_profile.get(),flow_source.get(),flow_brain.get(),flow_source_sha.get(),flow_sha.get(),flow_prompt.get(),flow_limit.get(),flow_route.get())
        def pin(value):
            if op in ('prepare','convert') and isinstance(value,dict):
                r=value.get('receipt') or {}
                if not flow_source_sha.get() and isinstance(r.get('source_sha256'),str) and len(r['source_sha256'])==64:flow_source_sha.set(r['source_sha256'])
        if op in ('inspect','prepare','convert','archive','validate','load','recover','run','activate') and isinstance(last_product,dict):
            r=last_product.get('receipt') or {}
            if r.get('profile_local')==flow_profile.get() and r.get('operation_id'):args['parent_operation_id']=r['operation_id']
        submit('product-'+op,done=done,current=current,observe=pin,profile=flow_profile.get(),**args)
    def inspected(result):flow_source_sha.set(result['sha256'])
    def prepared(result):
        flow_sha.set(result['sha256'])
        if 'inspection' in result:flow_source_sha.set(result['inspection']['sha256'])
    def fright():
        import studio_rights as rights
        r=last_product if isinstance(last_product,dict) else {}
        if r.get('sha256')!=flow_source_sha.get() or r.get('rights_status')!='RIGHTS_CONFIRMATION_REQUIRED' or (r.get('receipt') or {}).get('profile_local')!=flow_profile.get():
            messagebox.showinfo('Drepturi locale','Inspectează mai întâi modelul și profilul exact.');return
        if messagebox.askyesno('Confirmă drepturile locale',str(r.get('rights_summary'))+'\n'+str(r.get('rights_evidence_url'))+'\nSHA sursă: '+r['sha256']+'\nSHA dovadă: '+r['rights_evidence_digest']+'\nConfirm că am consultat dovada; exclusiv conversie locală, 24h.',default='no'):
            fs('confirm-rights',source=flow_source.get(),expected=r['sha256'],evidence_digest=r['rights_evidence_digest'],attestation=rights.ATTESTATION,expected_profile=r['receipt']['profile_digest'],expected_plan=r['plan_id'],expected_inventory=r['inventory_id'])
    def frevoke():
        if messagebox.askyesno('Revocă drepturile locale','Revoci autorizația pentru model și profil?',default='no'):
            fs('revoke-rights',source=flow_source.get(),expected=flow_source_sha.get())
    def fprepare():
        flow_stop.clear()
        fs('prepare',done=prepared,source=flow_source.get(),target=flow_brain.get(),expected=flow_source_sha.get() or None,cancel=flow_stop.is_set)
    def fconvert():
        flow_stop.clear()
        fs('convert',done=prepared,source=flow_source.get(),target=flow_brain.get(),expected=flow_source_sha.get(),cancel=flow_stop.is_set)
    def frun():
        try:n=int(flow_limit.get())
        except ValueError:messagebox.showerror('Invalid limit','Enter an integer from 1 to 512');return
        flow_stop.clear()
        persist=flow_route.get()=='C19' and messagebox.askyesno('Private history','Save prompt, tokens and output locally for exact reuse? No runs privately without storing them.',default='no')
        fs('run',path=flow_brain.get(),expected=flow_sha.get(),prompt=flow_prompt.get(),limit=n,route=flow_route.get(),cancel=flow_stop.is_set,persist=persist)
    fa=ttk.Frame(workflow);fa.pack(fill='x')
    button(fa,'Inspect',lambda:fs('inspect',done=inspected,source=flow_source.get()))
    button(fa,'Confirmă drepturile locale',fright)
    button(fa,'Revocă drepturile locale',frevoke)
    test_prepare=button(fa,'Prepare / resume',fprepare)
    button(fa,'Convert pinned',fconvert)
    button(fa,'Recover published',lambda:fs('recover',done=prepared,source=flow_source.get(),target=flow_brain.get(),expected=flow_source_sha.get()))
    fb=ttk.Frame(workflow);fb.pack(fill='x')
    button(fb,'Validate',lambda:fs('validate',path=flow_brain.get(),expected=flow_sha.get()))
    test_load=button(fb,'Load Brain',lambda:fs('load',path=flow_brain.get(),expected=flow_sha.get()))
    test_run=button(fb,'Run',frun)
    ttk.Button(fb,text='Pause / Cancel',command=flow_stop.set).pack(side='left')
    def freport():
        if last_product is None or (last_product.get('receipt') or {}).get('profile_local')!=flow_profile.get():messagebox.showinfo('No report','Run an operation in this profile first.');return
        dest=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('Report JSON','*.json')])
        if dest:fs('report',target=dest,value=last_product)
    button(fb,'Export report',freport)
    ttk.Label(workflow,text='Experimental CPU decoder. Create a profile first; C19 is source-only pending native qualification.').pack(anchor='w')
    frow(profiles,'Profile name',flow_profile)
    frow(profiles,'Array budget MiB',flow_budget);frow(profiles,'SSD reserve MiB',flow_disk);frow(profiles,'Host reserve MiB',flow_ram)
    def fsettings(op):
        try:args=dict(budget_mib=int(flow_budget.get()),reserve_disk_mib=int(flow_disk.get()),reserve_ram_mib=int(flow_ram.get()))
        except ValueError:messagebox.showerror('Invalid settings','Enter integers');return
        fs(op,**args)
    def fread(c):
        for var,k in [(flow_budget,'budget_mib'),(flow_disk,'reserve_disk_mib'),(flow_ram,'reserve_ram_mib')]:var.set(str(c[k]))
    fp=ttk.Frame(profiles);fp.pack(fill='x')
    test_create=button(fp,'Create profile',lambda:fsettings('create'))
    button(fp,'Read settings',lambda:fs('settings',done=fread))
    button(fp,'Save settings',lambda:fsettings('settings'))
    flow_backup_hash=tk.StringVar()
    frow(profiles,'Backup SHA-256',flow_backup_hash)
    def fbackup(restore=False):
        name=filedialog.askopenfilename(filetypes=[('Profile ZIP','*.zip')]) if restore else filedialog.asksaveasfilename(defaultextension='.zip',filetypes=[('Profile ZIP','*.zip')])
        if not name:return
        if restore:fs('restore',archive=name,expected=flow_backup_hash.get())
        else:
            history=not C25_SCOPE and messagebox.askyesno('Private backup','Include private C19 history (prompts and outputs) in an unencrypted backup? No exports settings only.',default='no')
            fs('export',done=lambda r:flow_backup_hash.set(r['sha256']),target=name,include_history=history)
    fe=ttk.Frame(profiles);fe.pack(fill='x')
    button(fe,'Export C20',fbackup);button(fe,'Restore as new',lambda:fbackup(True))
    registry_revision_row=frow(profiles,'Registry revision',flow_revision)
    def freg(op):
        try:rev=int(flow_revision.get())
        except ValueError:messagebox.showerror('Invalid revision','Enter an integer revision');return
        if op=='invalidate' and not messagebox.askyesno('Invalidate','Quarantine this revision?'):return
        fs(op,kind='text',revision=rev)
    fg=ttk.Frame(profiles);fg.pack(fill='x')
    if not getattr(sys,'frozen',False):
        button(fg,'Activate C19 (experimental)',lambda:fs('activate',path=flow_brain.get(),expected=flow_sha.get()))
    button(fg,'Registry',lambda:fs('registry'));button(fg,'Rollback',lambda:freg('rollback'));button(fg,'Invalidate',lambda:freg('invalidate'))
    ttk.Label(profiles,text='C20 settings and C19 text evidence only. Keep Brain and legacy graph backups separately.').pack(anchor='w')
    if not test and not context_test:
        tabs.select(flow_tab);root.geometry("1040x780")
    product_tab=ttk.Frame(tabs,padding=12);tabs.add(product_tab,text='Contextual')
    ttk.Label(product_tab,text='Offline contextual classifier · English ASCII · diagnostic only').pack(anchor='w')
    context_text=tk.StringVar()
    ttk.Entry(product_tab,textvariable=context_text).pack(fill='x',pady=(8,8))
    context_actions=ttk.Frame(product_tab);context_actions.pack(fill='x')
    button(context_actions,'Run C10 adaptive',lambda:submit('bundled-context',route='C10',text=context_text.get()))
    button(context_actions,'Run C9 fallback',lambda:submit('bundled-context',route='C9',text=context_text.get()))
    ttk.Label(product_tab,text='Uses the verified bundled C9 archive; no truth admission.').pack(anchor='w')
    button(compiler_tab,'Compile fixture',compile_choose)
    if C25_SCOPE:
        # Keep the existing advanced neuronal workflow; hide excluded legacy tabs.
        for tab in tabs.tabs():
            if tab!=str(flow_tab):tabs.hide(tab)
        tabs.select(flow_tab)
        registry_revision_row.pack_forget();fg.pack_forget()
        flow_pages.tab(profiles,text='Profiles')
        expert_ids=(str(flow_tab),)
    else:expert_ids=tabs.tabs()
    expert_labels=[tabs.tab(t,'text') for t in expert_ids]
    advanced_selector.configure(values=expert_labels);advanced_selector.set(tabs.tab(tabs.select(),'text'))
    advanced_selector.bind('<<ComboboxSelected>>',lambda e:tabs.select(expert_ids[advanced_selector.current()]))
    tabs.bind('<<NotebookTabChanged>>',lambda e:advanced_selector.set(tabs.tab(tabs.select(),'text')),add='+')
    # Preserve the exact advanced callbacks and test ordering; only the outer navigation changes.
    beginner=BeginnerStudio(root,nav,home,models,settings,advanced,submit,lambda:busy,HOME/'c20-profiles')
    # Every old action is still reachable and has an explicit help entry, including disabled actions.
    from studio_help import legacy_help_key
    def descendants(w):
        for child in w.winfo_children():
            yield child
            yield from descendants(child)
    advanced_actions={}
    for w in descendants(flow_tab if C25_SCOPE else tabs):
        if C25_SCOPE and str(w).startswith(str(fg)+'.'):continue
        if isinstance(w,(ttk.Button,ttk.Checkbutton)):
            label=str(w.cget('text'));k=legacy_help_key(label)
            beginner.help.attach(w,k);advanced_actions[label]=k
    help_row=ttk.Frame(advanced);help_row.pack(fill='x',before=tabs)
    expert_help=ttk.Combobox(help_row,state='readonly',values=sorted(advanced_actions))
    expert_help.pack(side='left',fill='x',expand=True);expert_help.current(0)
    expert_help_button=ttk.Button(help_row,text='? Ajutor comandă',command=lambda:beginner.help.gate.persistent(advanced_actions[expert_help.get()],expert_help_button))
    expert_help_button.pack(side='left',padx=4)
    beginner.help.attach(expert_help_button,'advanced')
    def describe_selected(e):
        beginner.help.gate.persistent(advanced_actions[expert_help.get()],expert_help_button);return 'break'
    expert_help.bind('<F1>',describe_selected);advanced_selector.bind('<F1>',lambda e:(beginner.help.gate.persistent('technical',advanced_selector),'break')[1])
    if test or context_test or product_test:nav.select(advanced)
    else:nav.select(home_page)
    def close():
        if busy:messagebox.showinfo('Working','Wait for the current operation to finish.');return
        beginner.close();root.destroy()
    root.protocol('WM_DELETE_WINDOW',close)
    if startup_probe:
        # C25 install gate: full window initialization only, no worker or model.
        try:
            root.update()
            if busy or not root.winfo_ismapped() or nav.select()!=str(home_page):
                raise RuntimeError('C25 startup window not ready')
        finally:
            beginner.close()
            root.destroy()
        return
    if product_test:
        import time
        def wait_product(b):
            b.invoke();deadline=time.monotonic()+60
            while busy and time.monotonic()<deadline:root.update();time.sleep(.02)
            assert not busy
            value=json.loads(output.get('1.0','end'));assert 'error' not in value
            return value
        try:
            tabs.select(flow_tab);flow_pages.select(profiles);root.update()
            assert wait_product(test_create)['budget_mib']==4
            flow_pages.select(workflow);flow_source.set(str(fixture))
            flow_brain.set(str(Path(fixture).with_suffix('.bcebrain')))
            root.update()
            import studio_product as sp,studio_rights as rights
            profile=sp.Profile(HOME/'c20-profiles',flow_profile.get())
            r=sp.inspect(profile,fixture);assert r['sha256']==rights.FIXTURE_SOURCE
            sp.confirm_rights(profile,fixture,r['sha256'],r['rights_evidence_digest'],rights.ATTESTATION)
            assert wait_product(test_prepare)['validation']['status']=='DECODER_SCHEMA_PASS'
            assert len(flow_sha.get())==64
            Path(fixture).unlink()
            assert wait_product(test_load)['status']=='LOADED_EXPERIMENTAL'
            flow_prompt.set('ab');flow_limit.set('3')
            assert wait_product(test_run)['result']['selected_ids']==[9,3,5]
            print('C20 GUI lifecycle callbacks PASS')
        finally:root.destroy()
        return
    if context_test:
        import time
        tabs.select(product_tab);root.update()
        for route,b in [('C10',buttons[-3]),('C9',buttons[-2])]:
            b.invoke()
            deadline=time.monotonic()+30
            while busy and time.monotonic()<deadline:root.update();time.sleep(.02)
            assert not busy
            value=json.loads(output.get('1.0','end'))
            assert value['route']==route and value['results'][0]['status']=='UNKNOWN'
            assert value['results'][0]['truth'] is None
        root.destroy()
        print('C11 GUI route callbacks PASS')
        return
    if test:
        import time
        seed.set('alpha');fact.set('known');buttons[0].invoke()
        deadline=time.monotonic()+15
        while busy and time.monotonic()<deadline:root.update();time.sleep(.02)
        assert not busy and json.loads(output.get('1.0','end'))['status']=='supported'
        def wait_result():
            deadline=time.monotonic()+20
            while busy and time.monotonic()<deadline:root.update();time.sleep(.02)
            assert not busy
            return json.loads(output.get('1.0','end'))
        # Exercise real UI callbacks with controlled file-picker responses.
        tabs.select(memory);root.update()
        (HOME/'memory.db').unlink()
        old_open=filedialog.askopenfilename;old_yes=messagebox.askyesno
        try:
            filedialog.askopenfilename=lambda **kw:str(backup)
            messagebox.askyesno=lambda *a,**kw:True
            buttons[5].invoke();restored=wait_result()
            assert 'error' not in restored
            tabs.select(brain);buttons[0].invoke()
            assert wait_result()['status']=='supported'
            # Exact synthetic recurrent graph: transition retains state.
            q=8;a=4;m=q*a
            gates=[[int(k==i or k==q+j) for k in range(q+a)] for i in range(q) for j in range(a)]
            source=dict(schema='SINT-1',alphabet=['a','b','c','d'],outputs=['o'+str(i) for i in range(q)],initial=0,gate_weights=gates,gate_bias=[-1]*m,transition_weights=[[int(k//a==i) for k in range(m)] for i in range(q)],transition_bias=[0]*q,output_weights=[[int(i==j) for j in range(q)] for i in range(q)],output_bias=[0]*q)
            sys.path.insert(0,str(BASE/'BCE-FCR003'))
            import wir
            fixture.write_text(json.dumps(source));digest.set(wir.digest(source))
            filedialog.askopenfilename=lambda **kw:str(fixture)
            tabs.select(compiler_tab);root.update();buttons[-1].invoke()
            result=wait_result()
            assert result['source_graph']=='SINT-1' and 'table' in result['candidates']
            digest.set('0'*64);buttons[-1].invoke()
            assert 'error' in wait_result()
            for width,height in [(900,620),(680,460)]:
                root.geometry(f'{width}x{height}');root.update()
                for tab in (brain,memory,compiler_tab):
                    tabs.select(tab);root.update()
                    assert tab.winfo_ismapped() and output.winfo_height()>30
            print('MB1_FINAL: compiler positive/negative, UI restore, layout geometry PASS')
        finally:
            filedialog.askopenfilename=old_open;messagebox.askyesno=old_yes
            root.destroy()
        return
    root.mainloop()
if __name__=='__main__':
    if C25_SCOPE:c25_scope.check_cli(sys.argv[1:])
    if len(sys.argv)==3 and sys.argv[1]=='--c25-startup-probe':
        import tempfile
        if not getattr(sys,'frozen',False):
            raise RuntimeError('C25 startup probe requires frozen runtime')
        report=Path(sys.argv[2])
        with tempfile.TemporaryDirectory(prefix='bce-c25-ui-') as tmp:
            HOME=Path(tmp)/'BCE-Studio'
            main(startup_probe=True)
        with report.open('xb') as f:
            f.write(b'{"status":"C25_STARTUP_OK"}\n')
        sys.exit(0)
    if len(sys.argv)==3 and sys.argv[1] in ('--c20-smoke','--c20-qualify'):
        import studio_product as sp
        report=Path(sys.argv[2])
        if sys.argv[1]=='--c20-qualify':
            import uuid
            report.mkdir(parents=True,exist_ok=True)
            report=report/('C20-REPORT-'+uuid.uuid4().hex+'.json')
        sp.qualify(ROOT/'c20-fixture'/'tiny-mixed.bcebrain',report);print('C20 report:',report);sys.exit(0)
    if sys.argv[1:]==['--c20-ui-smoke']:
        import tempfile,studio_product as sp
        with tempfile.TemporaryDirectory(prefix='bce-c20-ui-') as tmp:
            HOME=Path(tmp)/'home';source=Path(tmp)/'tiny.gguf'
            sp.fixture_source(ROOT/'c20-fixture'/'tiny-mixed.bcebrain',source)
            main(fixture=source,product_test=True)
        sys.exit(0)
    if len(sys.argv)==5 and sys.argv[1]=='--c11-worker':
        import contextual_product
        sys.exit(contextual_product.worker(ROOT,sys.argv[2],sys.argv[3],sys.argv[4]))
    if len(sys.argv)==3 and sys.argv[1] in ('--c11-package-smoke','--c11-qualify'):
        import contextual_product
        entry=[sys.executable] if getattr(sys,'frozen',False) else [sys.executable,str(Path(__file__).resolve())]
        sys.exit(contextual_product.qualify(ROOT,entry,sys.argv[2],physical=sys.argv[1]=='--c11-qualify'))
    if sys.argv[1:]==['--c11-ui-smoke']:
        main(context_test=True);sys.exit(0)
    if sys.argv[1:]==['--smoke']:sys.exit(smoke())
    if len(sys.argv)==4 and sys.argv[1]=='--neural-smoke':sys.exit(neural_smoke(sys.argv[2],sys.argv[3]))
    main()



