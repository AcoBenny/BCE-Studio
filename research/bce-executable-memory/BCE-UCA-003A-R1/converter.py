"""UCA-003A-R1: bounded observational conversion; no neural dependency at replay."""
import argparse, hashlib, json, random, re, time, sys
from pathlib import Path

MODEL='EleutherAI/pythia-70m-deduped'
REV='e93a9faa9c77e5d09219f6c868bfc7a1bd65593c'
WEIGHT='3da388330e4549156d76b58d6d268c63cd005e9336b4f4d2d378421e7b7a33fd'
OPS={'copy':('first','zero'),'sequence':('first','second','last','plus1','minus1','plus2','minus2','linear','zero'),'lookup':('first','second','select','reverse','zero'),'compose':('first','second','select','reverse','indirect','indirect_reverse','zero')}
FACTS=dict(zip('France Germany Italy Spain Japan Russia Ireland Norway Sweden Finland Portugal China Austria Greece Denmark Poland Belgium Hungary'.split(),'Paris Berlin Rome Madrid Tokyo Moscow Dublin Oslo Stockholm Helsinki Lisbon Beijing Vienna Athens Copenhagen Warsaw Brussels Budapest'.lower().split()))
PHASES=('fit','validation','test')

def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True)
def sha(x): return hashlib.sha256(canonical(x).encode()).hexdigest()
def calc(op,x):
    if op=='first': return x[0]
    if op=='zero': return 0
    a,b,c=x[:3]
    if op=='second': return b
    if op=='last': return c
    if op=='linear': return 2*c-b
    if op in ('plus1','minus1','plus2','minus2'): return c+{'plus1':1,'minus1':-1,'plus2':2,'minus2':-2}[op]
    if op=='select': return (a,b)[c]
    if op=='reverse': return (b,a)[c]
    if op=='indirect': return (a,b)[x[3+c]]
    if op=='indirect_reverse': return (b,a)[x[3+c]]
    raise ValueError(op)
TARGET={'copy':'first','sequence':'linear','lookup':'select','compose':'indirect'}

def prompt(task,x,p):
    if task=='copy': return (f'Number: {x[0]}\nNumber:',f'The number is {x[0]}. The number is',f'Repeat the number {x[0]}. Answer:')[p]
    a,b,c=x[:3]
    if task=='sequence': return (f'{a}, {b}, {c},',f'Continue: {a}, {b}, {c},',f'Next term after {a}, {b}, {c}:')[p]
    q='AB'[c]
    if task=='lookup': return (f'A: {a}\nB: {b}\n{q}:',f'A={a}; B={b}. Value of {q}:',f'Given A={a} and B={b}, what number is assigned to {q}? Answer:')[p]
    u,v=('XY'[i] for i in x[3:])
    return (f'A maps to {u}; B maps to {v}. X={a}; Y={b}. Follow two mappings from {q}. Final number:',f'A -> {u}; B -> {v}; X -> {a}; Y -> {b}. Resolve {q} through the intermediate letter to its number. Answer:',f'Links: A:{u}, B:{v}. Values: X:{a}, Y:{b}. Starting at {q}, what is the final numeric value (not the letter)? Answer:')[p]

def fixtures():
    rng=random.Random(31004); rows=[]
    for task in OPS:
        if task=='copy': xs=[(i,) for i in range(64)]
        elif task=='sequence': xs=[(a,a+d,a+2*d) for a in range(64) for d in (-4,-3,-2,-1,1,2,3,4) if all(0<=a+i*d<64 for i in range(4))]
        else:
            xs=[]
            while len(xs)<60:
                a,b=rng.sample(range(64),2); x=(a,b,rng.randrange(2))
                if task=='compose': x+= (rng.randrange(2),rng.randrange(2))
                if x not in xs: xs.append(x)
        rng.shuffle(xs)
        for i,x in enumerate(xs[:60]):
            p=0 if i<24 else 1 if i<42 else 2
            rows.append(dict(id=f'{task}-{i}',task=task,phase=PHASES[p],template=p,x=list(x),prompt=prompt(task,x,p),oracle=str(calc(TARGET[task],x))))
    templates=('The capital of {} is',"{}'s capital is",'The capital city of {} is','What is the capital of {}? Answer:', 'The city serving as the capital of {} is')
    for i,(country,city) in enumerate(FACTS.items()):
        for j in (range(5) if i<12 else (3,4)):
            rows.append(dict(id=f'fact-{i}-{j}',task='fact',phase='fit' if j<2 else 'validation' if j==2 else 'test',template=j,country=country,prompt=templates[j].format(country),oracle=city,seen=i<12))
    return rows

def parse(text,task,ended=False):
    # Only first complete answer; never search for an oracle label inside prose.
    if task!='fact' and re.match(r'^\s*\d+\.\d',text): return None
    m=re.match(r'^\s*([^\n.!?;]+)(?:[\n.!?;]|$)',text)
    if not m or (m.end()==len(text) and text[-1:] not in '\n.!?;' and not ended): return None
    s=m.group(1).strip().lower()
    if task!='fact': return str(int(s)) if re.fullmatch(r'\d{1,2}',s) and int(s)<64 else None
    s=re.sub(r'^(?:the city of |the )','',s)
    return s if re.fullmatch(r'[a-z]+(?: [a-z]+){0,2}',s) else None

def visible(row): return {k:v for k,v in row.items() if k not in ('oracle','seen')}
def valid_observations(rows,obs):
    if len(obs)!=len(rows) or set(obs)!= {r['id'] for r in rows}: raise ValueError('missing/extra observations')
    for v in obs.values():
        if not {'free','restricted'}<=set(v) or any(v[k] is not None and not isinstance(v[k],str) for k in ('free','restricted')): raise ValueError('invalid observation')

def passes(pred,rows,obs):
    n=len(rows)
    return n>=12 and 5*sum(p==obs[r['id']]['free'] for p,r in zip(pred,rows))>=4*n and 20*sum(p==obs[r['id']]['restricted'] for p,r in zip(pred,rows))>=19*n

def select(acq,obs):
    if any(r['phase']=='test' or 'oracle' in r for r in acq): raise ValueError('selection boundary')
    valid_observations(acq,obs); programs={}; facts={}; work=0
    for task,ops in OPS.items():
        groups=[[r for r in acq if r['task']==task and r['phase']==p] for p in PHASES[:2]]
        good=[]
        for op in ops:
            work+=sum(map(len,groups))
            if all(passes([str(calc(op,r['x'])) for r in g],g,obs) for g in groups): good.append(op)
        if len(good)==1: programs[task]=good[0]
    for country in {r['country'] for r in acq if r['task']=='fact'}:
        g=[obs[r['id']] for r in acq if r.get('country')==country]; labels={v['free'] for v in g}
        if len(g)==3 and len(labels)==1 and None not in labels and all(v['free']==v['restricted'] for v in g): facts[country]=g[0]['free']
    return {'programs':programs,'facts':facts},work

def qualify(frozen,rows,obs):
    if any(r['phase']!='test' for r in rows): raise ValueError('test boundary')
    valid_observations(rows,obs); final={'version':2,'model':MODEL,'revision':REV,'weight_sha256':WEIGHT,'programs':{},'facts':{}}
    for task,op in frozen['programs'].items():
        g=[r for r in rows if r['task']==task]; pred=[str(calc(op,r['x'])) for r in g]
        if passes(pred,g,obs) and all(p==r['oracle'] for p,r in zip(pred,g)): final['programs'][task]=op
    for country,city in frozen['facts'].items():
        g=[r for r in rows if r.get('country')==country]
        if len(g)==2 and all(r['seen'] and city==r['oracle']==obs[r['id']]['free']==obs[r['id']]['restricted'] for r in g): final['facts'][country]=city
    return final

def evaluate(a,task,x=None,country=None,*,allow_fixture=False):
    if a.get('evidence_kind')!='pretrained_observation' and not (allow_fixture and a.get('evidence_kind')=='synthetic_fixture'): return None
    if a.get('version')!=2 or a.get('revision')!=REV or a.get('weight_sha256')!=WEIGHT or a.get('model')!=MODEL: return None
    if task=='fact': return a['facts'].get(country) if isinstance(country,str) else None
    op=a['programs'].get(task)
    if op not in OPS.get(task,()) or not isinstance(x,(list,tuple)): return None
    if len(x)!={'copy':1,'sequence':3,'lookup':3,'compose':5}[task] or any(type(v)!=int or not 0<=v<64 for v in x): return None
    if task in ('lookup','compose') and x[2] not in (0,1): return None
    if task=='compose' and any(v not in (0,1) for v in x[3:]): return None
    if task in ('lookup','compose') and x[0]==x[1]: return None
    if task=='sequence' and not (x[1]-x[0]==x[2]-x[1] and 1<=abs(x[1]-x[0])<=4): return None
    y=calc(op,x); return str(y) if 0<=y<64 else None

def run(teacher,out,*,evidence_kind='synthetic_fixture'):
    if evidence_kind not in ('synthetic_fixture','pretrained_observation'): raise ValueError('evidence kind')
    rows=fixtures(); out.mkdir(parents=True,exist_ok=False)
    acq=[r for r in rows if r['phase']!='test']; test=[r for r in rows if r['phase']=='test']
    def save(name,obj): (out/name).write_text(canonical(obj),encoding='utf-8')
    save('fixtures.json',rows); t=time.perf_counter()
    def collect(g): return {r['id']:teacher(visible(r)) for r in g}
    ao=collect(acq); frozen,work=select([visible(r) for r in acq],ao)
    # Separate independent factual truth gate; never substitute oracle values.
    frozen['facts']={k:v for k,v in frozen['facts'].items() if FACTS.get(k)==v}
    save('acquisition.json',ao); save('frozen.json',frozen); freeze=sha(frozen)
    to=collect(test); final=qualify(frozen,test,to); final['evidence_kind']=evidence_kind; save('heldout.json',to); save('accepted.json',final)
    answers=[evaluate(final,r['task'],r.get('x'),r.get('country'),allow_fixture=evidence_kind=='synthetic_fixture') for r in test]
    metrics={}
    for task in (*OPS,'fact'):
        for p in PHASES:
            g=[r for r in rows if r['task']==task and r['phase']==p]; o=to if p=='test' else ao
            metrics[f'{task}/{p}']={'n':len(g),'free':sum(o[r['id']]['free']==r['oracle'] for r in g),'restricted':sum(o[r['id']]['restricted']==r['oracle'] for r in g)}
    receipt=dict(evidence_kind=evidence_kind,fixture_sha=sha(rows),frozen_sha=freeze,accepted_sha=sha(final),accepted_bytes=(out/'accepted.json').stat().st_size,programs=len(final['programs']),facts=len(final['facts']),heldout=len(test),covered=sum(v is not None for v in answers),correct=sum(v==r['oracle'] for v,r in zip(answers,test)),candidate_row_scores=work,metrics=metrics,seconds=time.perf_counter()-t)
    if evidence_kind=='pretrained_observation': receipt['model_manifest']=teacher.manifest
    try:
        import resource
        receipt['process_peak_rss_raw']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        receipt['rss_unit']='bytes' if sys.platform=='darwin' else 'KiB'
    except ImportError: receipt['process_peak_rss_raw']=None
    save('receipt.json',receipt); return receipt

def local_teacher(path):
    start=time.perf_counter()
    import torch
    from transformers import AutoTokenizer,GPTNeoXForCausalLM
    if path.name!=REV: raise ValueError('use pinned snapshot directory')
    with (path/'model.safetensors').open('rb') as f:
        h=hashlib.sha256()
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    if h.hexdigest()!=WEIGHT: raise ValueError('weight hash mismatch')
    torch.set_num_threads(4)
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
    m=GPTNeoXForCausalLM.from_pretrained(path,local_files_only=True,use_safetensors=True,torch_dtype=torch.float32).eval()
    def observe(r):
        prefix=tok.encode(r['prompt'],add_special_tokens=False); ids=torch.tensor([prefix])
        labels=[v.title() for v in FACTS.values()] if r['task']=='fact' else [str(i) for i in range(64)]
        with torch.inference_mode():
            gen=m.generate(ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=16,pad_token_id=tok.eos_token_id)
            tail=gen[0,len(prefix):].tolist(); ended=tok.eos_token_id in tail
            free=parse(tok.decode(tail,skip_special_tokens=True),r['task'],ended)
            candidates=[tok.encode(r['prompt']+' '+v+'\n',add_special_tokens=False) for v in labels]
            if any(z[:len(prefix)]!=prefix or len(z)<=len(prefix) for z in candidates) or len({tuple(z) for z in candidates})!=len(labels): return {'free':free,'restricted':None,'raw':tok.decode(tail,skip_special_tokens=True),'generated_ids':tail,'status':'TOKENIZATION_HOLD'}
            scores=[]
            for k in range(0,len(candidates),8):
                group=candidates[k:k+8]; width=max(map(len,group)); batch=torch.full((len(group),width),tok.eos_token_id,dtype=torch.long); mask=torch.zeros_like(batch)
                for i,z in enumerate(group): batch[i,:len(z)]=torch.tensor(z); mask[i,:len(z)]=1
                logits=m(input_ids=batch,attention_mask=mask,use_cache=False).logits
                for i,z in enumerate(group):
                    lp=logits[i,len(prefix)-1:len(z)-1].log_softmax(-1)
                    scores.append(float(lp.gather(1,torch.tensor(z[len(prefix):])[:,None]).sum()))
            best=max(scores); restricted=labels[scores.index(best)].lower() if scores.count(best)==1 else None
        return {'free':free,'restricted':restricted,'raw':tok.decode(tail,skip_special_tokens=True),'generated_ids':tail,'candidate_scores':dict(zip(labels,scores)),'status':'OK'}
    manifest={}
    for name in ('config.json','model.safetensors','tokenizer.json','tokenizer_config.json','special_tokens_map.json'):
        f=path/name
        if f.is_file():
            with f.open('rb') as stream: manifest[name]={'bytes':f.stat().st_size,'sha256':hashlib.file_digest(stream,'sha256').hexdigest()}
    observe.manifest={'files':manifest,'python':sys.version,'torch':torch.__version__,'transformers':sys.modules['transformers'].__version__,'load_and_hash_seconds':time.perf_counter()-start}
    return observe

if __name__=='__main__':
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='command',required=True)
    convert=sub.add_parser('convert'); convert.add_argument('--snapshot',type=Path,required=True); convert.add_argument('--out',type=Path,required=True)
    replay=sub.add_parser('replay'); replay.add_argument('--artifact',type=Path,required=True); replay.add_argument('--query',required=True); a=p.parse_args()
    if a.command=='convert': print(canonical(run(local_teacher(a.snapshot),a.out,evidence_kind='pretrained_observation')))
    else:
        q=json.loads(a.query); artifact=json.loads(a.artifact.read_text(encoding='utf-8')); y=evaluate(artifact,q['task'],q.get('x'),q.get('country'))
        print(canonical({'status':'UNKNOWN' if y is None else 'OK_EMPIRICAL_SCOPE','answer':y}))
