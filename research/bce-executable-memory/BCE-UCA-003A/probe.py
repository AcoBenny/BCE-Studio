"""Frozen UCA-003A pretrained pilot. No fine-tuning, no oracle in program selection."""
import hashlib, json, os, random, resource, sys, time
from pathlib import Path
import torch
from huggingface_hub import snapshot_download
from transformers import AutoTokenizer, GPTNeoXForCausalLM, __version__ as tfver

ROOT=Path(__file__).resolve().parent
MODEL="EleutherAI/pythia-70m-deduped"
REV="e93a9faa9c77e5d09219f6c868bfc7a1bd65593c"
WEIGHT_SHA="3da388330e4549156d76b58d6d268c63cd005e9336b4f4d2d378421e7b7a33fd"
FILES=["config.json","model.safetensors","tokenizer.json","tokenizer_config.json","special_tokens_map.json","README.md"]
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def digest(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
 return h.hexdigest()
def emit(tag,x):print(tag+" "+canon(x),flush=True)
# Fixed public factual reference, used only for evaluation/verification.
CAPS=[("France","Paris"),("Germany","Berlin"),("Italy","Rome"),("Spain","Madrid"),("Japan","Tokyo"),("Russia","Moscow"),("Ireland","Dublin"),("Norway","Oslo"),("Sweden","Stockholm"),("Finland","Helsinki"),("Portugal","Lisbon"),("China","Beijing")]
FT=["The capital of {} is","{}'s capital is","The capital city of {} is","{}'s capital city is","The city that is the capital of {} is"]
OPS={
 "sequence":["first","second","last","plus1","minus1","plus2","minus2","linear","zero"],
 "copy":["first","second","zero"],
 "lookup":["first","second","select","reverse","zero"],
 "compose":["first","second","select","reverse","indirect","indirect_reverse","zero"],
}
def predict(op,x):
 a,b,c=x[:3]
 return {"first":lambda:a,"second":lambda:b,"last":lambda:c,"plus1":lambda:c+1,"minus1":lambda:c-1,
         "plus2":lambda:c+2,"minus2":lambda:c-2,"linear":lambda:2*c-b,"zero":lambda:0,
         "select":lambda:(a,b)[c],"reverse":lambda:(b,a)[c],
         "indirect":lambda:(a,b)[x[3+c]],"indirect_reverse":lambda:(b,a)[x[3+c]]}[op]()
def fixtures():
 rng=random.Random(31003)
 result=[]
 triples=[(a,a+d,a+2*d) for a in range(20) for d in (-3,-2,-1,1,2,3) if all(0<=a+i*d<20 for i in range(4))]
 rng.shuffle(triples)
 for task in OPS:
  if task=="sequence":xs=triples[:60]
  else:
   xs=[]
   while len(xs)<60:
    x=(rng.randrange(20),rng.randrange(20),rng.randrange(2),rng.randrange(2),rng.randrange(2))
    if x[0]!=x[1] and x not in xs:xs.append(x)
  for i,x in enumerate(xs):
   phase="fit" if i<24 else "validation" if i<42 else "test"
   a,b,c=x[:3];prefix=""
   if task=="sequence":
    prompt=f"{a}, {b}, {c},";y=2*c-b
    if phase=="test" and i%2:prompt="Complete the sequence: "+prompt
   elif task=="copy":
    prompt=f"Number: {a}\nNumber:";y=a
    if phase=="test" and i%2:prompt=f"The number is {a}. The number is"
   elif task=="lookup":
    q="AB"[c];prompt=f"A: {a}\nB: {b}\n{q}:";y=(a,b)[c]
    if phase=="test" and i%2:prompt=f"A = {a}; B = {b}; {q} ="
   else:
    # A,B select intermediate X,Y; X,Y map to numeric values.
    p,r=x[3:5];q="AB"[c];prompt=f"A -> {'XY'[p]}\nB -> {'XY'[r]}\nX -> {a}\nY -> {b}\n{q} ->";y=(a,b)[x[3+c]]
    if phase=="test" and i%2:prompt=f"A maps to {'XY'[p]}; B maps to {'XY'[r]}; X = {a}; Y = {b}; {q} ="
   result.append({"id":f"{task}-{i}","task":task,"phase":phase,"x":list(x),"prompt":prompt,"oracle":str(y)})
 for i,(country,city) in enumerate(CAPS):
  for j,t in enumerate(FT):
   result.append({"id":f"fact-{i}-{j}","task":"fact","phase":"fit" if j<2 else "validation" if j==2 else "test",
   "country":country,"prompt":t.format(country),"oracle":city})
 return result
def batches(rows,n=8):
 for i in range(0,len(rows),n):yield rows[i:i+n]
def infer(m,tok,rows,labelsets,ablate=None):
 out=[];hook=None
 if ablate is not None:
  def zero_attention(module,args,output):
   if isinstance(output,tuple):return (torch.zeros_like(output[0]),)+output[1:]
   raise TypeError("unexpected attention output")
  hook=m.gpt_neox.layers[ablate].attention.register_forward_hook(zero_attention)
 try:
  with torch.inference_mode():
   for batch in batches(rows):
    ids=[tok.encode(r["prompt"],add_special_tokens=False) for r in batch]
    width=max(map(len,ids));x=torch.full((len(batch),width),tok.eos_token_id,dtype=torch.long);mask=torch.zeros_like(x)
    for i,v in enumerate(ids):x[i,:len(v)]=torch.tensor(v);mask[i,:len(v)]=1
    z=m(input_ids=x,attention_mask=mask,use_cache=False).logits[torch.arange(len(batch)),torch.tensor([len(v)-1 for v in ids])]
    for i,r in enumerate(batch):
     labs=labelsets["fact" if r["task"]=="fact" else "numeric"]
     valid={lab:ix for lab,ix in labs.items() if tok.encode(r["prompt"]+" "+lab,add_special_tokens=False)==ids[i]+[ix]}
     if r["oracle"] not in valid:
      out.append(dict(r,status="TOKENIZATION_HOLD"));continue
     labels=list(valid);scores=z[i,[valid[l] for l in labels]]
     val,ind=torch.topk(z[i],5)
     greedy_id=int(ind[0]);greedy=next((k for k,v in valid.items() if v==greedy_id),None)
     best=int(scores.argmax())
     out.append(dict(r,status="OK",greedy=greedy,greedy_id=greedy_id,greedy_text=tok.decode([greedy_id]),
        constrained=labels[best],candidate_logit_margin=float(scores[best]-torch.topk(scores,2).values[1]),
        top5=[(int(j),float(s)) for j,s in zip(ind,val)],candidate_logits={k:float(v) for k,v in zip(labels,scores)}))
 finally:
  if hook:hook.remove()
 return out
def metric(rows):
 valid=[r for r in rows if r["status"]=="OK"]
 return {"total":len(rows),"valid":len(valid),"greedy_oracle":sum(r["greedy"]==r["oracle"] for r in valid),
  "constrained_oracle":sum(r["constrained"]==r["oracle"] for r in valid)}
def choose(rows,task):
 # No oracle accessed here. Fixed candidate grammar and unique agreement rule.
 a=[r for r in rows if r["task"]==task and r["phase"]=="fit" and r["status"]=="OK"]
 b=[r for r in rows if r["task"]==task and r["phase"]=="validation" and r["status"]=="OK"]
 scores={}
 for op in OPS[task]:
  counts=[]
  for group in (a,b):
   pred=[str(predict(op,r["x"])) for r in group]
   counts.append({"n":len(group),"greedy":sum(p==r["greedy"] for p,r in zip(pred,group)),
                  "constrained":sum(p==r["constrained"] for p,r in zip(pred,group))})
  scores[op]=counts
 accepted=[op for op,cs in scores.items() if all(c["n"]>=12 and c["greedy"]>=.8*c["n"] and c["constrained"]>=.95*c["n"] for c in cs)]
 return (accepted[0] if len(accepted)==1 else None),scores
def main():
 torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.manual_seed(31003)
 rows=fixtures();freeze=hashlib.sha256(canon(rows).encode()).hexdigest()
 (ROOT/"fixtures.json").write_text(canon(rows))
 emit("UCA003A_FREEZE",{"fixture_sha256":freeze,"count":len(rows),"model":MODEL,"revision":REV,"weight_sha":WEIGHT_SHA})
 start=time.perf_counter()
 path=Path(snapshot_download(MODEL,revision=REV,allow_patterns=FILES,max_workers=2))
 manifest={name:{"size":(path/name).stat().st_size,"sha256":digest(path/name)} for name in FILES if (path/name).is_file()}
 assert path.name==REV and manifest["model.safetensors"]["sha256"]==WEIGHT_SHA
 assert all(n in manifest for n in FILES[:-1])
 emit("UCA003A_MODEL",{"path_revision":path.name,"files":manifest,"download_hash_seconds":time.perf_counter()-start})
 t0=time.perf_counter()
 tok=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
 m=GPTNeoXForCausalLM.from_pretrained(path,local_files_only=True,use_safetensors=True,torch_dtype=torch.float32,attn_implementation="eager").eval()
 load=time.perf_counter()-t0
 labelsets={}
 for name,labs in [("numeric",[str(i) for i in range(20)]),("fact",[c for _,c in CAPS])]:
  labelsets[name]={}
  for label in labs:
   ids=tok.encode(" "+label,add_special_tokens=False)
   if len(ids)==1:labelsets[name][label]=ids[0]
  assert len(set(labelsets[name].values()))==len(labelsets[name])
 emit("UCA003A_RUNTIME",{"torch":torch.__version__,"transformers":tfver,"python":sys.version,"parameters":sum(p.numel() for p in m.parameters()),"layers":len(m.gpt_neox.layers),"load_seconds":load,"labels":labelsets,"peak_after_load_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
 acquire=[r for r in rows if r["phase"]!="test"];test=[r for r in rows if r["phase"]=="test"]
 t0=time.perf_counter();observations=infer(m,tok,acquire,labelsets);acquire_time=time.perf_counter()-t0
 selections={};details={}
 for task in OPS:
  op,scores=choose(observations,task);selections[task]=op;details[task]=scores
 # Recover associations only from observed unconstrained tokens, three consistent prompts.
 fact_candidates={}
 for country,_ in CAPS:
  g=[r for r in observations if r.get("country")==country]
  labels={r.get("greedy") for r in g}
  if len(g)==3 and all(r["status"]=="OK" and r["greedy"]==r["constrained"] for r in g) and len(labels)==1 and None not in labels:
   fact_candidates[country]=next(iter(labels))
 # Independently validate candidates against known oracle, before seeing heldout.
 facts={k:v for k,v in fact_candidates.items() if dict(CAPS)[k]==v}
 frozen={"version":1,"model":MODEL,"revision":REV,"weight_sha256":WEIGHT_SHA,"programs":selections,"facts":facts}
 (ROOT/"frozen.json").write_text(canon(frozen))
 emit("UCA003A_SELECTION",{"artifact":frozen,"candidate_scores":details,"fact_candidates":fact_candidates,"sha256":digest(ROOT/"frozen.json")})
 t0=time.perf_counter();tested=infer(m,tok,test,labelsets);test_time=time.perf_counter()-t0
 summary={}
 final=dict(frozen);final["programs"]={}
 for task in OPS:
  op=selections[task];g=[r for r in tested if r["task"]==task];v=[r for r in g if r["status"]=="OK"]
  s={"acquisition":{p:metric([r for r in observations if r["task"]==task and r["phase"]==p]) for p in ("fit","validation")},"test":metric(g),"candidate":op}
  if op:
   s["candidate_oracle"]=sum(str(predict(op,r["x"]))==r["oracle"] for r in v)
   s["candidate_greedy_fidelity"]=sum(str(predict(op,r["x"]))==r["greedy"] for r in v)
   s["candidate_constrained_fidelity"]=sum(str(predict(op,r["x"]))==r["constrained"] for r in v)
   # Heldout gate: no reselection and no exclusion of invalid token cases.
   if len(v)==len(g) and s["candidate_oracle"]==len(g) and s["candidate_greedy_fidelity"]>=.8*len(g) and s["candidate_constrained_fidelity"]>=.95*len(g):
    final["programs"][task]=op
  s["qualified"]=task in final["programs"];summary[task]=s
 fg=[r for r in tested if r["task"]=="fact"];fcoverage=[r for r in fg if r["country"] in facts]
 summary["fact"]={"acquisition":metric([r for r in observations if r["task"]=="fact"]),"test":metric(fg),"accepted_facts":len(facts),"possible_facts":len(CAPS),"covered_test":len(fcoverage),
 "covered_oracle":sum(facts[r["country"]]==r["oracle"] for r in fcoverage),
 "covered_greedy_fidelity":sum(facts[r["country"]]==r.get("greedy") for r in fcoverage),
 "covered_constrained_fidelity":sum(facts[r["country"]]==r.get("constrained") for r in fcoverage)}
 # A factual table can be independently correct without faithfully reproducing all prompt variants.
 # Publish as knowledge extraction only; mark fidelity and unobserved subjects explicitly.
 final["facts"]=facts
 (ROOT/"accepted.json").write_text(canon(final))
 # Fixed 4 heldout prompts per task; ablating residual attention output, not circuit recovery.
 diagnostic=[r for task in list(OPS)+["fact"] for r in test if r["task"]==task][:0]
 diagnostic=sum([[r for r in test if r["task"]==task][:4] for task in list(OPS)+["fact"]],[])
 diag=[]
 clean={r["id"]:r for r in tested}
 for layer in (0,len(m.gpt_neox.layers)-1):
  z=infer(m,tok,diagnostic,labelsets,ablate=layer)
  diag.append({"layer":layer,"count":len(z),"greedy_id_changed":sum(r.get("greedy_id")!=clean[r["id"]].get("greedy_id") for r in z if r["status"]=="OK"),"constrained_changed":sum(r.get("constrained")!=clean[r["id"]].get("constrained") for r in z if r["status"]=="OK"),"oracle":metric(z)})
 for row in observations+tested:emit("UCA003A_OBSERVATION",row)
 emit("UCA003A_SUMMARY",{"status":"SCOPED_EXTRACTION" if final["programs"] or facts else "HOLD_NO_TRANSFERABLE_CAPABILITY","summary":summary,"accepted":final,"accepted_sha256":digest(ROOT/"accepted.json"),"accepted_bytes":(ROOT/"accepted.json").stat().st_size,
 "acquire_seconds":acquire_time,"test_seconds":test_time,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"interventions":diag,"full_vocab_greedy_vs_constrained_separate":True,"no_finetune":True})
if __name__=="__main__":main()
