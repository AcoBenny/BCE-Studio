"""G16.7R opt-in single-owner native chat experiment; default cold gateway unchanged.
Only the prior G14.2 model/profile/Job envelope is eligible. No results cached.
No global monkeypatch: isolated copies of the original function code bind narrow
native counter/POST/stream witnesses. Original engine, admission and exit remain.
"""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import sys
import threading
import time
import types

import harness_endpoint as cold
import prefix_kv_native as native
import prefix_kv_probe as prefix
import warm_counter_probe as warm
import atlas_real_probe as pre
import atlas_detached_launcher as launch
import alpha_pilot as pilot

need = cold.need
MAX_TURNS = native.MAX_TURNS
PROFILE = ("Rapid", 256, 2)
CAP = prefix.CAP
SUCCESS = "SESSION_COMPLETION_RESIDENT"
RESIDENT = "OWNED_JOB_RESIDENT"
BINDINGS = ("model_sha256", "map_sha256", "runtime_sha256", "hardware_sha256", "volume_sha256", "resource_scope", "cap_bytes", "role", "context_tokens")


def verify_sources():
    cold.verify_sources()
    pre.verify_source()
    for module, digest in EXTRA_PINS.items():
        path = cold.ROOT / "docs/nexus-x10/genesis" / (module + ".py")
        with path.open("rb") as f:
            need(hashlib.file_digest(f, "sha256").hexdigest() == digest, "HOLD_WARM_SOURCE_REVISION")
        loaded = sys.modules.get(module)
        if loaded is not None:
            need(Path(loaded.__file__).resolve() == path.resolve(), "HOLD_WARM_SOURCE_PATH")


class Ledger(native.Ledger3):
    """The exact three-axis G14.2 ledger, with caller-bound chat turns, no fixed text."""
    def accept_chat(self, observed, row, cache):
        need(self.state == "DISPATCHED" and self.turn < MAX_TURNS, "HOLD_UNAUTHORIZED_COMPLETION")
        p,c,d = (row[k] for k in ("prompt_n", "cache_n", "predicted_n"))
        prompt,generated = row["prompt_tokens"],row["generated_tokens"]
        bound = prefix.lcp(self.prior,prompt) if self.prior is not None else 0
        need(type(cache) is bool and row["cache_prompt"] is cache and (self.turn > 0 or not cache)
             and type(row["slot"]) is int and row["slot"] == 0 and row["common_prefix_bound"] == bound
             and all(type(v) is int and v >= 0 for v in (p,c,d)) and 0 < p+c <= 236 and 0 < d <= 4
             and prefix.token_ids(prompt) and prefix.token_ids(generated)
             and len(prompt) == p+c and len(generated) == d and c <= bound and (cache or c == 0), "HOLD_NONEXACT_THREE_AXIS_DELTA")
        expected = tuple(v+n for v,n in zip(self.total,(p,c,d)))
        need(all(v <= warm.LIMIT for v in expected) and observed == expected, "HOLD_POST_COUNTER_DELTA")
        self.rows.append(dict(turn=self.turn+1,before=self.total,delta=(p,c,d),after=observed))
        self.total=observed; self.turn+=1; self.prior=prompt+generated; self.state="READY"


class Overlay:
    def __init__(self, base, **bindings):
        self.base=base; self.__dict__.update(bindings)
    def __getattr__(self, name):
        return getattr(self.base,name)


def bind_function(fn, **bindings):
    """Same pinned code object/defaults, independent globals; never edit original module."""
    result=types.FunctionType(fn.__code__,dict(fn.__globals__,**bindings),fn.__name__,fn.__defaults__,fn.__closure__)
    result.__kwdefaults__=fn.__kwdefaults__
    return result


class Witness(native.NativeWitness):
    def __init__(self):
        super().__init__(pilot)
        self.ledger=Ledger(); self.template=None; self.requested=None; self.binding=None
        # G14.2 Tap wraps the unmodified native stream parser. Only this call path
        # sees the overlay; HTTP server, timer and original controller are untouched.
        self.request.original_post=bind_function(pilot.cancellable_post,chat=Overlay(pilot.chat,stream_completion=self.request.stream))
        self.engine=bind_function(pilot._engine,real=Overlay(pilot.real,get=self.get,counters=self.counters),
                                  cancellable_post=self.post,SuspendedProcess=launch.detached_class(pilot.SuspendedProcess))

    def prepare_chat(self, request, cache):
        need(self.ledger.state=="READY" and self.ledger.turn<MAX_TURNS and self.pending is None,"HOLD_UNSETTLED_TURN")
        need((request.role,request.context_tokens,request.threads)==PROFILE and request.gpu is False
             and request.stream is True and request.messages is not None and 1<=request.output_tokens<=4,"HOLD_WARM_PROFILE")
        self.thread=threading.get_ident() # controller serializes turns; owner rechecked by native handle/PID/creation time
        self.owner()
        self.requested=request; self.template=None
        self.request.prepare(None,cache)
        need(type(cache) is bool and (self.ledger.turn>0 or not cache),"HOLD_COLD_CACHE")

    def post(self, port,key,path,body,cancel,job,**kw):
        need((port,key)==self.endpoint and self.ledger.state=="GUARDED","HOLD_UNAUTHORIZED_POST")
        r=self.request
        if self.job is None:
            need(path=="/apply-template","HOLD_MISSING_NATIVE_TEMPLATE")
            self.job=job; row=self.reader.snapshot(job); self.pid=row.get("owned_pid")
            need(launch.single_live_row(row),"HOLD_FIRST_JOB_OWNER")
            member=row["members"][0]; self.identity=(member["creation_filetime"],member["image_path_sha256"])
        need(job is self.job,"HOLD_JOB_CHANGED"); self.owner()
        if path=="/apply-template":
            need(self.template is None and r.tokens is None and body=={"messages":self.requested.messages},"HOLD_NATIVE_TEMPLATE_BINDING")
            reply=r.original_post(port,key,path,body,cancel,job,**kw)
            self.owner(); self.template=reply.get("prompt")
            need(type(self.template) is str and 0<len(self.template.encode("utf-8"))<=32768,"HOLD_NATIVE_TEMPLATE")
            return reply
        if path=="/tokenize":
            need(self.template is not None and r.tokens is None and body=={"content":self.template,"add_special":True,"parse_special":True},"HOLD_EXACT_TOKENIZER_REQUEST")
            reply=r.original_post(port,key,path,body,cancel,job,**kw); self.owner()
            ids=reply.get("tokens")
            need(prefix.token_ids(ids) and 0<len(ids)<=256-self.requested.output_tokens-16 and len(ids)<=236,"HOLD_EXACT_TOKENIZER_REPLY")
            r.tokens=ids.copy(); return reply
        if path=="/completion":
            need(r.tokens is not None and r.started is None and body=={"prompt":r.tokens,"n_predict":self.requested.output_tokens,
                 "temperature":0,"seed":1,"stream":True,"cache_prompt":False},"HOLD_ORIGINAL_COMPLETION_CONTRACT")
            self.ledger.before_post(self.read("PRE_POST_"+str(self.ledger.turn+1)))
            need(self.ledger.total[0]+len(r.tokens)<=warm.LIMIT
                 and self.ledger.total[1]+(len(r.tokens) if r.cache else 0)<=warm.LIMIT
                 and self.ledger.total[2]+self.requested.output_tokens<=warm.LIMIT,"HOLD_COUNTER_CAPACITY")
            r.started=time.perf_counter_ns(); self.attempted_posts+=1
            result=r.original_post(port,key,path,dict(body,cache_prompt=r.cache,id_slot=0,return_tokens=True),cancel,job,**kw)
            self.owner(); return result
        raise ValueError("HOLD_UNEXPECTED_PROBE_POST")

    def accept(self, receipt):
        self.owner()
        r=self.request; t=r.tap; turn=self.ledger.turn+1
        need(receipt.get("status")==SUCCESS and receipt.get("release")==RESIDENT
             and type(receipt.get("real_dispatches")) is int and receipt["real_dispatches"]==1
             and receipt.get("neural_inference")=="COMPLETION_OBSERVED" and receipt.get("turn")==turn
             and receipt.get("model_sha256")==pre.MODEL_SHA and receipt.get("map_sha256")==pre.MAP_SHA
             and receipt.get("runtime_sha256")==pre.D.SERVER and receipt.get("cap_bytes")==CAP*1024**2
             and receipt.get("role")==PROFILE[0] and receipt.get("context_tokens")==PROFILE[1]
             and receipt.get("chat_template")=="RUNTIME_APPLIED_NOT_PHYSICALLY_QUALIFIED"
             and receipt.get("process_witness")=="PROCESS_IMAGE_FILE_MATCH"
             and receipt.get("load_kind")==("COLD" if turn==1 else "WARM")
             and all(pilot.h.digest(receipt.get(k)) for k in ("hardware_sha256","volume_sha256")),"HOLD_WARM_RECEIPT_IDENTITY")
        identity=tuple(receipt.get(k) for k in BINDINGS)
        need(self.binding is None or identity==self.binding,"HOLD_SESSION_IDENTITY_CHANGED")
        row=prefix.project(t.events if t else [],r.started,r.tokens,r.cache,self.ledger.prior,receipt,
                           invalid=t is None or t.invalid or t.pending is not None)
        need(row["predicted_n"]<=self.requested.output_tokens,"HOLD_OUTPUT_BOUND")
        # Retain exact prior token IDs only in the bounded ledger; no prompt/output export.
        mem=receipt["memory"]
        need(all(type(mem.get(k)) is int and mem[k]>0 for k in ("working_set_bytes","peak_working_set_bytes"))
             and mem["peak_working_set_bytes"]>=mem["working_set_bytes"]
             and all(type(receipt.get(k)) is int and receipt[k]>=0 for k in ("load_ms","turn_ms","wall_us")),"HOLD_NATIVE_MEASUREMENT")
        self.ledger.accept_chat(self.read("POST_COMPLETION_"+str(turn)),row,r.cache)
        self.binding=identity
        result=dict(turn=turn,cache_prompt=r.cache,cached_tokens=row["cache_n"],processed_tokens=row["prompt_n"],
                    predicted_tokens=row["predicted_n"],native_ttft_ns=row["client_first_token_ns"],
                    private_bytes=row["memory"]["private_bytes"],peak_job_commit_bytes=row["memory"]["peak_job_commit_bytes"],
                    working_set_bytes=mem["working_set_bytes"],peak_working_set_bytes=mem["peak_working_set_bytes"],
                    job_limit_bytes=mem["job_limit_bytes"],load_ms=receipt["load_ms"],turn_ms=receipt["turn_ms"],native_wall_us=receipt["wall_us"],
                    counter_total=self.ledger.total,identity=identity,
                    prompt_id_digest=token_digest(row["prompt_tokens"]),generated_id_digest=token_digest(row["generated_tokens"]),
                    response_digest=row["output_sha256"],finish_reason=row["finish_reason"])
        self.template=None;self.requested=None;r.prepare(None,None)
        return result


def token_digest(ids):
    return hashlib.sha256(json.dumps(ids,separators=(",",":")).encode()).hexdigest()


def dispose(engine):
    """Only generator's original owned exit can attest unloading."""
    try:
        engine.send(None)
    except StopIteration as end:
        return (end.value or {}).get("release","HOLD_RELEASE_UNCONFIRMED")
    except Exception:
        pass
    finally:
        engine.close()
    return "HOLD_RELEASE_UNCONFIRMED"


class Controller(cold.Controller):
    IDLE_SECONDS=30 # stricter than original 90, no resident process held indefinitely
    def __init__(self,*args,cache_enabled=False,**kw):
        self.witness=None; self.warm_evidence=None; self.retired=False; self.cache_enabled=cache_enabled
        super().__init__(*args,**kw)

    def _release_session(self):
        if self.engine is not None or self.witness is not None:
            self.retired=True
        result=super()._release_session()
        self.witness=None; self.warm_evidence=None
        return result

    def _persistent_turn(self, config, request, cancel, emit, phase, activity):
        engine=self.engine; self.engine=None
        self.warm_evidence=None
        release="NOT_STARTED" if engine is None else "HOLD_RELEASE_UNCONFIRMED"
        entered=False; resident=engine is not None
        try:
            need(not self.retired and config["models"][request.role].stat().st_size==pre.MODEL_BYTES,"HOLD_WARM_MODEL_SCOPE")
            if engine is None:
                need(self.witness is None,"HOLD_SESSION_RESTART")
                self.witness=Witness()
            w=self.witness
            w.prepare_chat(request,self.cache_enabled and w.ledger.turn>0)
            if engine is None:
                engine=w.engine(config["archive"],config["models"][request.role],config["work"],persistent=True,
                                authorize=True,cap_mib=CAP,expected_model=pre.MODEL_SHA,request=request,cancel=cancel,
                                policy_dir=config["policy"],emit=emit,phase=phase,activity=activity)
                entered=True;result=next(engine)
            else:
                entered=True;resident=False;result=engine.send((request,cancel,emit,phase,activity))
            resident=True
            evidence=w.accept(result)
            pilot.check_cancel(cancel)
            with self.lock:
                self.engine=engine; self.binding=(request.role,request.threads,result["context_tokens"],request.gpu,config["archive"])
                self.warm_evidence=dict(evidence,task=self.task["id"])
            return result
        except StopIteration as end:
            self.retired=True;self.witness=None;self.binding=None
            return end.value or dict(status="HOLD_PILOT",release="HOLD_RELEASE_UNCONFIRMED",real_dispatches=None)
        except Exception as exc:
            self.retired=True; self.witness=None; self.binding=None
            if engine is not None:
                try:
                    release=dispose(engine) if resident else "HOLD_RELEASE_UNCONFIRMED"
                    if not resident:engine.close()
                except Exception:release="HOLD_RELEASE_UNCONFIRMED"
            return dict(status="HOLD_PILOT",reason=cold.reason(str(exc)),release=release,real_dispatches=None if entered or resident else 0)


class Server(cold.Server):
    """One fixed owner session per process lifetime, not a multi-tenant pool."""
    success_status=SUCCESS
    def __init__(self,controller,token,session,port=0):
        need(type(session) is str and cold.HEX.fullmatch(session),"HOLD_SESSION_ID")
        self.session=session;self.turns=0;self.retired=False;self.last_observed=None
        super().__init__(controller,token,port)
        self.RequestHandlerClass=Handler

    def configured(self):
        return [r for r in super().configured() if r==PROFILE[0]]

    def capabilities(self):
        result=super().capabilities()
        result.update(schema="BCE-GENESIS-G16.7R-1",scope="EXPERIMENTAL_SINGLE_OWNER_WARM_CONTRACT_NOT_QUALIFIED",
                      persistent="EXPERIMENTAL_OPT_IN",prefix_kv="EXPERIMENTAL_NATIVE_WITNESS" if self.controller.cache_enabled else False,
                      roles=[r for r in result["roles"] if r==PROFILE[0]],context_profiles=[PROFILE[1]],max_output=4,
                      threads=PROFILE[2],max_session_turns=MAX_TURNS,idle_seconds=self.controller.IDLE_SECONDS,
                      actual_economics="NOT_QUALIFIED",session_header="X-BCE-Session-ID",resident_release="EXPLICIT_CLOSE_OR_IDLE_EXPIRY")
        return result

    def start(self,body,request_id):
        with self.gate,self.controller.lock:
            need(not self.retired and not self.controller.retired and self.turns<MAX_TURNS,"HOLD_SESSION_RETIRED")
            need((body["role"],body["context_tokens"],body["threads"])==PROFILE and body["max_tokens"]<=4,"HOLD_WARM_PROFILE")
            need(self.turns==0 or self.controller.engine is not None,"HOLD_SESSION_EXPIRED")
            return super().start(dict(body,persistent=True,stream=True),request_id)

    def retire(self):
        self.retired=True
        # Original close joins the worker and owns release. No external process kill.
        status=self.controller.close()
        release=(status.get("task") or {}).get("release")
        if status.get("resident") or status.get("active") or status.get("status")=="HOLD_RELEASE_UNCONFIRMED" or release not in (None,"NOT_STARTED","OWNED_JOB_EXIT","OWNED_PROCESS_EXIT_UNASSIGNED"):
            self.blocked=True
        return release

    def abort(self,lease):
        with self.gate:
            ok=super().abort(lease)
            # Even a disconnect after terminal sealing invalidates the session.
            if self.active is lease:
                if lease.sealed:self.last_observed=None
                self.retire()
            return ok

    def done(self,lease):
        with self.gate:
            if self.active is lease and (not lease.sealed or self.turns>=MAX_TURNS):self.retire()
            super().done(lease)

    def seal(self,lease,receipt):
        with self.gate,self.controller.lock:
            need(self.active is lease and not lease.cancelled and not self.retired,"HOLD_CANCELLED")
            need(not self.controller.busy() and not self.controller.quarantined and self.controller.engine is not None,"HOLD_RESIDENCY_UNCONFIRMED")
            e=self.controller.warm_evidence
            need(type(e) is dict and e.get("task")==lease.task and e.get("turn")==self.turns+1
                 and receipt.get("turn")==e["turn"] and receipt.get("status")==SUCCESS and receipt.get("release")==RESIDENT
                 and e["identity"]==self.controller.witness.binding
                 and all(receipt.get(k)==e["identity"][BINDINGS.index(k)] for k in
                         ("model_sha256","map_sha256","runtime_sha256","resource_scope","role","context_tokens")),"HOLD_WARM_WITNESS")
            # Reuse the cold content/usage validator only via an explicit resident-aware
            # variant below; do not manufacture a release receipt.
            out=resident_usage(receipt,lease,e)
            self.last_observed={k:v for k,v in e.items() if k not in ("task","identity")}
            self.last_observed["identity_digest"]=hashlib.sha256(json.dumps(e["identity"],separators=(",",":")).encode()).hexdigest()
            self.turns+=1;lease.sealed=True
            return out

    def session_status(self):
        with self.gate,self.controller.lock:
            state=self.controller.status()
            # Only completed, sealed turn; no in-flight or prompt output data.
            observed=self.last_observed if self.active is None else None
            return dict(turns=self.turns,resident=state.get("resident") is True,
                        retired=self.retired or self.controller.retired,release=(state.get("task") or {}).get("release","NOT_STARTED"),
                        observed=observed,qualification="NOT_QUALIFIED")

    def close_session(self):
        with self.gate:
            need(self.active is None,"HOLD_CONTROLLER_OCCUPIED")
            release=self.retire()
            return dict(status="HOLD_RELEASE_UNCONFIRMED" if self.blocked else "SESSION_RETIRED",release=release or "NOT_STARTED")


def resident_usage(receipt,lease,evidence):
    need(receipt.get("id")==lease.task and receipt.get("role")==lease.role
         and receipt.get("status")==SUCCESS and receipt.get("release")==RESIDENT
         and type(receipt.get("real_dispatches")) is int and receipt["real_dispatches"]==1
         and receipt.get("neural_inference")=="COMPLETION_OBSERVED" and receipt.get("context_tokens")==PROFILE[1],"HOLD_COMPLETION_CUSTODY")
    out=receipt.get("completion")
    need(type(out) is dict,"HOLD_COMPLETION_CONTRACT")
    text,p,n,stop=(out.get(k) for k in ("response","tokens_evaluated","tokens_predicted","finish_reason"))
    need(type(text) is str and text.strip() and len(text.encode("utf-8"))<=cold.MAX_TEXT
         and type(p) is int and 0<p<=236 and type(n) is int and 0<n<=lease.output
         and stop in ("stop","length") and p==evidence["processed_tokens"]+evidence["cached_tokens"]
         and n==evidence["predicted_tokens"],"HOLD_COMPLETION_CONTRACT")
    return text,stop,dict(prompt_tokens=p,completion_tokens=n,total_tokens=p+n,
                          prompt_tokens_details=dict(cached_tokens=evidence["cached_tokens"]))


class Handler(cold.Handler):
    def permitted(self):
        if not super().permitted():return False
        try:
            value=self.header("X-BCE-Session-ID")
            need(value is not None and hmac.compare_digest(value,self.server.session),"HOLD_SESSION_ID")
        except (ValueError,TypeError):
            self.error(403,"HOLD_SESSION_ID");return False
        return True

    def do_GET(self):
        if self.path!="/v1/bce/session/status":return super().do_GET()
        if not self.permitted():return
        try:
            need(self.header("Transfer-Encoding") is None and self.header("Content-Length") in (None,"0"),"HOLD_BODY")
            self.reply(200,self.server.session_status())
        except (ValueError,TypeError,OSError) as exc:self.error(409,cold.reason(str(exc)))

    def do_POST(self):
        if self.path!="/v1/bce/session/close":return super().do_POST()
        if not self.permitted():return
        try:
            need(self.body()=={},"HOLD_SESSION_CLOSE_BODY")
            result=self.server.close_session()
            self.reply(409 if self.server.blocked else 200,result)
        except (ValueError,TypeError,OSError) as exc:self.error(409,cold.reason(str(exc)))


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--settings",type=Path,required=True);p.add_argument("--workspace",type=Path,required=True)
    p.add_argument("--port",type=int,default=8766);p.add_argument("--cache",choices=("off","on"),required=True)
    p.add_argument("--experimental",action="store_true",required=True)
    args=p.parse_args(argv);token=os.environ.pop("BCE_HARNESS_TOKEN",None);session=os.environ.pop("BCE_HARNESS_SESSION",None)
    if os.name!="nt":print("HOLD_WINDOWS_NATIVE_REQUIRED",file=sys.stderr);return 2
    controller=server=None
    try:
        verify_sources()
        need(type(token) is str and cold.TOKEN.fullmatch(token) and type(session) is str and cold.HEX.fullmatch(session),"HOLD_AUTH_OR_SESSION")
        cold.safe_chain(args.settings);cold.safe_chain(args.workspace)
        need(args.settings.is_file() and args.workspace.parent.is_dir(),"HOLD_OWNER_PATH")
        args.workspace.mkdir(mode=0o700,exist_ok=False);cold.safe_chain(args.workspace)
        controller=Controller(cold.Settings(args.settings),workspace=args.workspace,cache_enabled=args.cache=="on")
        server=Server(controller,token,session,args.port)
        print("BCE EXPERIMENTAL WARM HARNESS READY "+server.origin,flush=True);server.serve_forever()
    except KeyboardInterrupt:pass
    except Exception as exc:print(cold.reason(str(exc),"HOLD_STARTUP"),file=sys.stderr);return 2
    finally:
        if controller is not None:controller.close()
        if server is not None:server.server_close()
    return 0


# Pinned experimental dependencies from exact predecessor checkout, not runtime overrides.
EXTRA_PINS = {'atlas_adapter': 'adf37016746b88202ba62df40b5456a9a674c9c0a91cb390ee020edb7056b967',
 'atlas_detached_launcher': 'bf75631b186507d11a10374a800bec3258694cab00263c2365242c57cb323b77',
 'atlas_diagnostic': '012f0ead5a3cbaa4504bc26f330d3bab2f3967a6dbd7c2bea08b3cdf53e0f1ae',
 'atlas_dynamic': 'c102c90cb3f28b01ea73555482ba0ba377c7f841b12ed327fa8e29a72376c799',
 'atlas_job_membership': 'd386891aebb60e5ef8ecbe9eca1718c057bf1ca025099a2a56d48085e0bfe33a',
 'atlas_real_probe': 'c3891c7ea855c3134117d75d762810edb81d5be8888386e932bd64e3aec2358d',
 'harness_endpoint': '8694944050248e4cf83e200a5f314b9b28ac4193be81c79fa2ddea1e1e64b203',
 'prefix_kv_native': 'afec9b94dec207490360bd9ed5265da4bb4a1811447258591dbd5e6d4f95b92b',
 'prefix_kv_probe': '46330d5ee78b780151b1af27bc39bfa351fca3213cf5da4da9d98e50ae2dbaaf',
 'warm_counter_probe': 'c6a5343ea54c7431e6c5a6a0f20dfeccf29582c378e9d790c06e67d641a979ee'}

if __name__=="__main__":raise SystemExit(main())
