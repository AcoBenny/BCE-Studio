"""G14 exact native HTTP cache probe; isolated caller, no original code edits.
One owned persistent CPU Job, pinned model/runtime, all original gates retained.
No cache authority without actual token, slot, timing and invalidation witnesses.
"""
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import time
import atlas_real_probe as pre
import atlas_detached_launcher as launch
from atlas_adapter import Atlas

CAP=2048
# Synthetic, fixed prompt family. Inputs are tokenized by the actual backend.
P="Complete this sequence with four tokens: " + " red blue green yellow"*20+" red"
Q="Complete this sequence with four tokens: " + " red blue green yellow"*10+" black white"+" red blue green yellow"*10+" red"
R="Continue this different sequence: " + " one two three four"*20+" one"
PLAN=(("P",P,False),("P",P,True),("Q",Q,True),("Q",Q,False),
      ("Q",Q,True),("R",R,True),("R",R,False),("R",R,True))
MAX_EVENTS=64

def need(ok,reason):
    if not ok:raise ValueError(reason)

def token_ids(v):
    return type(v) is list and all(type(t) is int and 0<=t<2**31 for t in v)

def lcp(a,b):
    n=0
    for x,y in zip(a,b):
        if x!=y:break
        n+=1
    return n

def number(v):
    return type(v) in (int,float) and math.isfinite(v) and v>=0

def digest_text(s):return hashlib.sha256(s.encode("utf-8")).hexdigest()

class Tap:
    """Observe complete SSE frames; original stream parser still owns validation."""
    def __init__(self,response):
        self.response=response;self.events=[];self.pending=None;self.invalid=False
    def __getattr__(self,name):return getattr(self.response,name)
    def readline(self,*args,**kwargs):
        line=self.response.readline(*args,**kwargs)
        try:
            if line.startswith(b"data:"):
                need(self.pending is None,"HOLD_FRAME")
                self.pending=json.loads(line[5:].strip())
            elif not line.strip() and line and self.pending is not None:
                if len(self.events)<MAX_EVENTS:self.events.append((time.perf_counter_ns(),self.pending))
                else:self.invalid=True
                self.pending=None
        except Exception:self.invalid=True
        return line

def project(events,started,prompt,cache,prior,receipt,*,invalid=False):
    need(not invalid and 0<len(events)<=MAX_EVENTS and token_ids(prompt) and 0<len(prompt)<=236,
         "HOLD_STREAM_OR_PROMPT_WITNESS")
    generated=[];first=None;terminal=None
    for ts,event in events:
        need(type(event) is dict and type(event.get("stop")) is bool and terminal is None,
             "HOLD_NATIVE_EVENT")
        ids=event.get("tokens",[])
        need(token_ids(ids) and (not event.get("content") or bool(ids)),"HOLD_TOKEN_IDS_NOT_EXPOSED")
        if ids and first is None:
            need(len(ids)==1 and ts>=started,"HOLD_EXACT_FIRST_TOKEN_NOT_EXPOSED")
            first=ts
        generated.extend(ids)
        if event["stop"]:terminal=event
    need(terminal is not None and type(terminal.get("id_slot")) is int and terminal["id_slot"]==0,
         "HOLD_EXACT_SLOT_NOT_EXPOSED")
    timing=terminal.get("timings")
    need(type(timing) is dict,"HOLD_TIMINGS_NOT_EXPOSED")
    hits,fresh,pred=tuple(timing.get(k) for k in ("cache_n","prompt_n","predicted_n"))
    need(all(type(v) is int and v>=0 for v in (hits,fresh,pred)) and hits+fresh==len(prompt)
         and all(number(timing.get(k)) for k in ("prompt_ms","predicted_ms")),"HOLD_CACHE_COUNTERS_NOT_EXACT")
    completion=receipt.get("completion",{})
    need(first is not None and 0<len(generated)<=4 and pred==len(generated)==completion.get("tokens_predicted")
         and completion.get("tokens_evaluated")==len(prompt) and type(completion.get("response")) is str
         and terminal.get("truncated") is False,"HOLD_TOKEN_COUNT_OR_TRUNCATION")
    bound=lcp(prior,prompt) if prior is not None else 0
    need(hits<=bound and (cache or hits==0),"HOLD_CACHE_REUSE_OUTSIDE_EXACT_PREFIX")
    mem=receipt.get("memory",{})
    need(mem.get("active_processes")==1 and mem.get("job_limit_bytes")==CAP*1024**2
         and all(type(mem.get(k)) is int and 0<mem[k]<=CAP*1024**2 for k in ("private_bytes","peak_job_commit_bytes")),
         "HOLD_JOB_ACCOUNTING")
    return dict(prompt_tokens=prompt,generated_tokens=generated,output_sha256=digest_text(completion["response"]),
        finish_reason=completion.get("finish_reason"),cache_prompt=cache,slot=0,common_prefix_bound=bound,
        cache_n=hits,prompt_n=fresh,predicted_n=pred,prompt_ms=timing["prompt_ms"],predicted_ms=timing["predicted_ms"],
        client_first_token_ns=first-started,backend_completion_wall_us=receipt.get("wall_us"),
        memory={k:mem[k] for k in ("private_bytes","peak_job_commit_bytes","active_processes","job_limit_bytes")})

def evaluate(rows):
    need(len(rows)==len(PLAN),"HOLD_INCOMPLETE_PROBE")
    pairs=[];divergent=[]
    for base_idx,hit_idx,div_idx in ((0,1,None),(3,4,2),(6,7,5)):
        base,hit=rows[base_idx],rows[hit_idx]
        def parity(x):
            return all(x[k]==base[k] for k in ("prompt_tokens","generated_tokens","output_sha256","finish_reason"))
        need(parity(hit) and base["cache_n"]==0 and hit["cache_n"]>0,"HOLD_PARITY_OR_NO_REUSE")
        if div_idx is not None:
            d=rows[div_idx]
            need(parity(d) and d["common_prefix_bound"]<len(d["prompt_tokens"])
                 and d["cache_n"]<=d["common_prefix_bound"],"HOLD_DIVERGENT_PREFIX")
            divergent.append(dict(prompt=PLAN[div_idx][0],cache_n=d["cache_n"],bound=d["common_prefix_bound"],parity=True))
        pairs.append(dict(prompt=PLAN[base_idx][0],baseline=base_idx+1,hit=hit_idx+1,
            parity=True,hits=hit["cache_n"],ttft_ns=[base["client_first_token_ns"],hit["client_first_token_ns"]],
            end_to_end_ns=[base["turn_end_to_end_ns"],hit["turn_end_to_end_ns"]],
            prompt_ms=[base["prompt_ms"],hit["prompt_ms"]],
            private_bytes=[base["memory"]["private_bytes"],hit["memory"]["private_bytes"]]))
    ttft=[p["ttft_ns"] for p in pairs];wall=[p["end_to_end_ns"] for p in pairs]
    med=lambda values,i:statistics.median(v[i] for v in values)
    # Product remains unchanged: raw full logits/KV bytes/other model and context are not qualified.
    return dict(pairs=pairs,divergent=divergent,exact_token_parity=True,
        ttft_gate=all(b<a for a,b in ttft) and med(ttft,1)<=.9*med(ttft,0),
        e2e_gate=all(b<a for a,b in wall) and med(wall,1)<=.9*med(wall,0),
        full_logits="UNSUPPORTED",kv_allocator_bytes="OPAQUE",product_decision="NO_CHANGE")

class RequestWitness:
    def __init__(self,pilot):
        self.pilot=pilot;self.original_post=pilot.cancellable_post;self.original_stream=pilot.chat.stream_completion
        self.prompt=None;self.cache=None;self.tokens=None;self.tap=None;self.started=None
    def prepare(self,prompt,cache):
        self.prompt=prompt;self.cache=cache;self.tokens=None;self.tap=None;self.started=None
    def stream(self,response,*args,**kwargs):
        self.tap=Tap(response)
        return self.original_stream(self.tap,*args,**kwargs)
    def post(self,port,key,path,body,cancel,job,**kw):
        if path=="/tokenize":
            need(body=={"content":self.prompt,"add_special":True},"HOLD_EXACT_TOKENIZER_REQUEST")
            reply=self.original_post(port,key,path,body,cancel,job,**kw)
            ids=reply.get("tokens")
            need(token_ids(ids) and 0<len(ids)<=236,"HOLD_EXACT_TOKENIZER_REPLY")
            self.tokens=ids.copy()
            return reply
        if path=="/completion":
            need(body=={"prompt":self.prompt,"n_predict":4,"temperature":0,"seed":1,"stream":True,"cache_prompt":False}
                 and self.tokens is not None and self.started is None,"HOLD_ORIGINAL_COMPLETION_CONTRACT")
            exact=dict(body,prompt=self.tokens,cache_prompt=self.cache,id_slot=0,return_tokens=True)
            self.started=time.perf_counter_ns()
            return self.original_post(port,key,path,exact,cancel,job,**kw)
        raise ValueError("HOLD_UNEXPECTED_PROBE_POST")

def run(stage):
    pre.verify_source()
    import alpha_pilot as pilot
    need(Path(pilot.__file__).resolve()==pre.ANN/"alpha_pilot.py","HOLD_SOURCE_PATH")
    info=json.loads((stage/"preflight.json").read_text(encoding="utf-8"))
    need(info.get("status")=="RUNTIME_HOST_PREFLIGHT_PASS","HOLD_PREFLIGHT")
    model=stage/pre.MODEL;archive=stage/pre.ARCHIVE
    need(model.stat().st_size==pre.MODEL_BYTES and pre.sha(model)==pre.MODEL_SHA and pre.sha(archive)==pre.D.ARCHIVE,
         "HOLD_INPUT_CUSTODY")
    base=pilot.SuspendedProcess;corrected=launch.detached_class(base);w=RequestWitness(pilot)
    rows=[];native_receipts=[];engine=None;pending=False;release=None;reason=None;attempts=0;unknown=False;prior=None
    pilot.SuspendedProcess=corrected;pilot.cancellable_post=w.post;pilot.chat.stream_completion=w.stream
    try:
        with Atlas(model,pre.MODEL_SHA,pre.MAP_SHA,project_declared_model=True) as atlas:
            for index,(label,prompt,cache) in enumerate(PLAN):
                w.prepare(prompt,cache)
                req=pilot.CompletionRequest(prompt,role="Rapid",output_tokens=4,stream=True,context_tokens=256,threads=2,gpu=False)
                atlas.verify_current()
                started=time.perf_counter_ns();attempts+=1;pending=False
                try:
                    if engine is None:
                        engine=pilot._engine(archive,model,stage,persistent=True,authorize=True,cap_mib=CAP,
                            expected_model=pre.MODEL_SHA,request=req,emit=lambda _:None)
                        receipt=next(engine)
                    else:receipt=engine.send((req,None,lambda _:None,None,None))
                    pending=True
                except StopIteration as e:
                    receipt=e.value or {};release=receipt.get("release")
                    unknown=receipt.get("real_dispatches") is None
                    raise ValueError(receipt.get("reason","HOLD_PERSISTENT_ENGINE_EXIT"))
                need(receipt.get("status")=="SESSION_COMPLETION_RESIDENT" and receipt.get("real_dispatches")==1
                    and receipt.get("turn")==index+1 and receipt.get("model_sha256")==pre.MODEL_SHA
                    and receipt.get("map_sha256")==pre.MAP_SHA and receipt.get("runtime_sha256")==pre.D.SERVER
                    and receipt.get("hardware_sha256")==info["binding"]["hardware_sha256"]
                    and receipt.get("volume_sha256")==info["binding"]["volume_sha256"]
                    and receipt.get("role")=="Rapid" and receipt.get("process_witness")=="PROCESS_IMAGE_FILE_MATCH",
                    "HOLD_PERSISTENT_RECEIPT_IDENTITY")
                native_receipts.append(dict(turn=index+1,status=receipt["status"],real_dispatches=1,
                    tokens_predicted=receipt["completion"].get("tokens_predicted"),
                    tokens_evaluated=receipt["completion"].get("tokens_evaluated"),
                    memory=receipt.get("memory"),wall_us=receipt.get("wall_us")))
                atlas.verify_current()
                row=project(w.tap.events if w.tap else [],w.started,w.tokens,cache,prior,receipt,
                            invalid=w.tap is None or w.tap.invalid or w.tap.pending is not None)
                row.update(label=label,turn=index+1,turn_end_to_end_ns=time.perf_counter_ns()-started)
                rows.append(row);prior=row["prompt_tokens"]+row["generated_tokens"]
    except Exception as e:
        reason=str(e) if str(e).startswith("HOLD_") else type(e).__name__
    finally:
        try:
            if pending and engine is not None:
                try:engine.send(None)
                except StopIteration as e:
                    release=(e.value or {}).get("release")
            if engine is not None:engine.close()
        finally:
            pilot.SuspendedProcess=base;pilot.cancellable_post=w.original_post;pilot.chat.stream_completion=w.original_stream
    result=dict(schema="BCE-GENESIS-G14-1",status="HOLD",reason=reason,rows=rows,attempted_turns=attempts,
        verified_turns=len(rows),backend_completion_receipts=native_receipts,observed_backend_dispatches=len(native_receipts),
        unknown_dispatch_effect=unknown,release=release,product_decision="NO_CHANGE",
        physical_qualification="NOT_RUN",actual_kv_bytes="OPAQUE",full_logits="UNSUPPORTED")
    if reason is None and release=="OWNED_JOB_EXIT":
        try:
            result["comparison"]=evaluate(rows);result["status"]="PASS_SCOPED"
        except ValueError as e:result["reason"]=str(e)
    elif reason is None:result["reason"]="HOLD_RELEASE"
    return result

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--stage",required=True,type=Path);a=p.parse_args()
    sys.path.insert(0,str(pre.ANN))
    try:r=run(a.stage)
    except Exception as e:r=dict(status="HOLD",reason=str(e) if str(e).startswith("HOLD_") else type(e).__name__,product_decision="NO_CHANGE")
    print("G14_RESULT "+json.dumps(r,sort_keys=True),flush=True)
    raise SystemExit(0 if r["status"]=="PASS_SCOPED" else 2)
