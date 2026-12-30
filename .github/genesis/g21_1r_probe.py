"""One disposable hosted Windows G21.1R evidence probe; no product modifications."""
import argparse
import hashlib
import http.client as http_client
import importlib.metadata
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import threading
import time
import uuid
import zipfile

MODEL_SHA = "40f7094960b6ede829145d102ca79451b364b27d9d8694d4406e002024cff357"
MAP_SHA = "ec0ef57fe564da7b8e5d6dde3b09f3d2444b7d38dd722834145fd9c1a1abe2c6"
ZIP_SHA = "8a793045f09f4acd8f6954207dd00ae8fd966e67295e958018da98317129fd6a"
ARCHIVE_SHA = "1210d24cd62458225181108ebd71fb80ae58765ff018ebd0865d6577dce6cd91"
SERVER_SHA = "9bffa472725bde2de0cf2935dfbef978aa3a49e7f10c68093680f90bdae0dd81"
CANDIDATE_GATEWAY = "docs/nexus-x10/genesis/resource_harness_endpoint.py"
CANDIDATE_GATEWAY_SHA = "fba98858028736be4c9a4a85e9fc97c41225d72500e6d3a044dd7e993e8d5d27"
AIDER_SHA = "64f6a0c66c9f4633ad9f479bca3e64ebcba02b9da03c6b604b74a44736b2416e"
AIDER_COMMIT = "253f0368b873ba30d8ee26e463718f0c03614ddf"
RELEASE_SOURCE = "885f8aa3872c8a1f9fa8f6b7f5e6ae1a91d81c33"
PINS = {
    "aider/models.py": "3edbe26644e90c966e24503229e46dfa43183698",
    "aider/sendchat.py": "3f06cbfb9d52661e894bffe135f2830221a0b7fb",
    "aider/coders/base_coder.py": "b824e928693308b172308a48e725fa2d8b4da63c",
    "aider/coders/ask_coder.py": "33da037d4ddc6aa713d1d1701d6936fcb57aa895",
    "aider/coders/ask_prompts.py": "347466bcf3a95dbc672f0e106ece6b7701cf39a9",
    "aider/args.py": "5b3fdf07faf39e5db16625414d61c79aa44ac06e",
}
CONTEXT = 512
OUTPUT = 64
THREADS = 2
PROMPT = "Answer only with the number 4, then stop: what is 2 + 2?"
LIMIT = 1024 * 1024
SAFE_CODES = re.compile(r"HOLD_[A-Z0-9_]{1,96}")

def need(ok, code):
    if not ok:
        raise ValueError(code)

def reason(exc):
    s = str(exc)
    return s if SAFE_CODES.fullmatch(s) else "HOLD_" + type(exc).__name__.upper()

def fault(exc):
    # Report only this probe's function/line and exception class, never raw paths,
    # credentials, exception arguments or traceback contents.
    data = {"reason": reason(exc), "exception_type": type(exc).__name__}
    tb = exc.__traceback__
    while tb is not None:
        if tb.tb_frame.f_globals is globals():
            data["probe_site"] = {"function": tb.tb_frame.f_code.co_name, "line": tb.tb_lineno}
        tb = tb.tb_next
    return data

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()

def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def write(path, value):
    path = Path(path)
    path.write_bytes(canonical(value) + b"\n")

def receipt(kind, data):
    print("G211R_" + kind + " " + canonical(data).decode(), flush=True)

def wheel_verify(path):
    need(sha_file(path) == AIDER_SHA, "HOLD_AIDER_WHEEL_SHA")
    with zipfile.ZipFile(path) as z:
        for name, expected in PINS.items():
            raw = z.read(name)
            actual = hashlib.sha1(("blob %d\0" % len(raw)).encode() + raw).hexdigest()
            need(actual == expected, "HOLD_AIDER_SOURCE_WHEEL_MISMATCH")
        licenses = [n for n in z.namelist() if ".dist-info/" in n and n.lower().endswith("license.txt")]
        need(any(b"Apache License" in z.read(n) and b"Version 2.0" in z.read(n) for n in licenses), "HOLD_AIDER_LICENSE")
    receipt("WHEEL", {"sha256": AIDER_SHA, "source": AIDER_COMMIT, "selected_source_blobs": len(PINS), "license": "Apache-2.0", "publisher_attestation": "NOT_AVAILABLE"})

def loopback_only():
    # Process-local defense-in-depth; no claim of an OS sandbox.
    original_resolve = socket.getaddrinfo
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    def allowed(host):
        if host is None:
            return True
        if host == "localhost":
            return True
        try:
            return ipaddress.ip_address(host).is_loopback
        except ValueError:
            return False
    def resolve(host, *args, **kwargs):
        need(allowed(host), "HOLD_EXTERNAL_DNS")
        return original_resolve(host, *args, **kwargs)
    def connect(sock, address):
        need(isinstance(address, tuple) and allowed(address[0]), "HOLD_EXTERNAL_CONNECT")
        return original_connect(sock, address)
    def connect_ex(sock, address):
        need(isinstance(address, tuple) and allowed(address[0]), "HOLD_EXTERNAL_CONNECT")
        return original_connect_ex(sock, address)
    socket.getaddrinfo, socket.socket.connect, socket.socket.connect_ex = resolve, connect, connect_ex

def aider_client(args):
    # Actual Aider CLI + installed LiteLLM/OpenAI transport. Observe bytes, do not
    # substitute responses, change messages, strip fields or replay a request.
    loopback_only()
    import httpx
    import aider
    from aider.main import main
    need(importlib.metadata.version("aider-chat") == "0.86.2", "HOLD_AIDER_VERSION")
    root = Path(args.client_dir)
    port = args.port
    original = httpx.Client.send
    calls = 0
    class Tap(httpx.SyncByteStream):
        def __init__(self, stream, meta):
            self.stream = stream
            self.meta = meta
            self.parts = bytearray()
            self.first = None
            self.pending = bytearray()
        def __iter__(self):
            for chunk in self.stream:
                need(len(self.parts) + len(chunk) <= LIMIT, "HOLD_WIRE_BOUND")
                self.parts.extend(chunk)
                self.pending.extend(chunk)
                while b"\n" in self.pending:
                    line, _, rest = self.pending.partition(b"\n")
                    self.pending = bytearray(rest)
                    if self.first is None and line.startswith(b"data:"):
                        try:
                            row = json.loads(line[5:])
                            choices = row.get("choices", [])
                            if choices and choices[0].get("delta", {}).get("content"):
                                self.first = time.perf_counter_ns()
                        except (ValueError, AttributeError, TypeError):
                            pass
                yield chunk
            self.meta["wire_eof"] = True
        def close(self):
            try:
                self.stream.close()
            finally:
                self.meta["response_bytes"] = len(self.parts)
                self.meta["response_sha256"] = digest(self.parts)
                self.meta["wire_ms"] = (time.perf_counter_ns() - self.meta["started_ns"]) / 1e6
                self.meta["ttft_ms"] = None if self.first is None else (self.first-self.meta["started_ns"])/1e6
                (root/"response.bin").write_bytes(self.parts)
                write(root/"wire.json", self.meta)
    def observed(client, request, *a, **kw):
        nonlocal calls
        need(request.url.host == "127.0.0.1" and request.url.port == port and request.url.scheme == "http", "HOLD_EXTERNAL_HTTP")
        need(request.url.path in ("/v1/chat/completions", "/v1/models"), "HOLD_CLIENT_UNSUPPORTED_ROUTE")
        if request.method != "POST":
            need(request.method == "GET" and request.url.path == "/v1/models", "HOLD_CLIENT_UNSUPPORTED_ROUTE")
            return original(client, request, *a, **kw)
        need(request.url.path == "/v1/chat/completions" and calls == 0, "HOLD_NO_CLIENT_RETRY")
        calls += 1
        raw = request.content
        need(0 < len(raw) <= 32768, "HOLD_WIRE_BOUND")
        (root/"request.bin").write_bytes(raw)
        started = time.perf_counter_ns()
        meta = {"started_ns": started, "request_sha256": digest(raw), "request_bytes": len(raw), "wire_eof": False}
        write(root/"wire.json", meta)
        response = original(client, request, *a, **kw)
        meta.update(http_status=response.status_code, request_id=response.headers.get("X-BCE-Request-ID"), content_type=response.headers.get("Content-Type",""))
        write(root/"wire.json", meta)
        if response.is_stream_consumed:
            body = response.content
            need(len(body) <= LIMIT, "HOLD_WIRE_BOUND")
            (root/"response.bin").write_bytes(body)
            meta.update(wire_eof=True,response_bytes=len(body),response_sha256=digest(body),wire_ms=(time.perf_counter_ns()-started)/1e6,ttft_ms=None)
            write(root/"wire.json", meta)
        else:
            response.stream = Tap(response.stream, meta)
        return response
    httpx.Client.send = observed
    try:
        # Aider's public CLI options and model-settings configuration only.
        flags = ["--model","openai/Rapid","--chat-mode","ask","--model-settings-file",str(root/"settings.yml"),
                 "--model-metadata-file",str(root/"metadata.json"),"--no-git","--no-auto-commits","--map-tokens","0",
                 "--no-cache-prompts","--no-analytics","--no-check-update","--no-show-release-notes","--no-pretty",
                 "--no-fancy-input","--no-suggest-shell-commands","--no-detect-urls","--no-restore-chat-history",
                 "--chat-language","English","--timeout","210","--yes-always",
                 "--stream" if args.streaming else "--no-stream","--message",PROMPT]
        coder = main(flags, return_coder=True)
        need(hasattr(coder,"run") and getattr(coder,"edit_format",None)=="ask","HOLD_AIDER_STARTUP")
        result = coder.run(with_message=PROMPT)
        need(isinstance(result,str) and result.strip(),"HOLD_AIDER_CONSUMPTION")
        write(root/"client_result.json",{"content_sha256":digest(result.encode()),"content_bytes":len(result.encode()),"named_class":type(coder).__name__})
        return 0
    finally:
        httpx.Client.send = original

def http(port, method, path, key=None, body=None, extra=None, timeout=215):
    headers = {} if key is None else {"Authorization": "Bearer " + key}
    if extra:
        headers.update(extra)
    if body is not None:
        headers["Content-Type"]="application/json"
        body=canonical(body)
    conn=http_client.HTTPConnection("127.0.0.1",port,timeout=timeout)
    try:
        conn.request(method,path,body,headers)
        r=conn.getresponse()
        raw=r.read(LIMIT+1)
        need(len(raw)<=LIMIT,"HOLD_RESPONSE_BOUND")
        return r.status, json.loads(raw)
    finally:
        conn.close()

def owned_env(work, key=None, port=None):
    # Supply no CI/repository/provider credentials to third-party client.
    env={k:os.environ[k] for k in ("SystemRoot","WINDIR","COMSPEC","SystemDrive","PATH","PATHEXT","PROCESSOR_ARCHITECTURE","NUMBER_OF_PROCESSORS") if k in os.environ}
    for k in ("HOME","USERPROFILE","APPDATA","LOCALAPPDATA","TEMP","TMP"):
        env[k]=str(work)
    env.update(PYTHONUTF8="1",PYTHONIOENCODING="utf-8",PYTHONDONTWRITEBYTECODE="1",
               LITELLM_LOCAL_MODEL_COST_MAP="True",LITELLM_TELEMETRY="False",HF_HUB_OFFLINE="1",
               TIKTOKEN_CACHE_DIR=str(work.parent/"token-cache"),NO_PROXY="127.0.0.1,localhost",
               HTTP_PROXY="http://127.0.0.1:1",HTTPS_PROXY="http://127.0.0.1:1")
    if key is not None:
        env.update(OPENAI_API_KEY=key,OPENAI_API_BASE=f"http://127.0.0.1:{port}/v1",OPENAI_BASE_URL=f"http://127.0.0.1:{port}/v1")
    return env

class Sampler:
    """Observed process-tree samples; not full allocator or unsampled peak."""
    def __init__(self, proc):
        import psutil
        self.psutil=psutil; self.root=psutil.Process(proc.pid); self.initial=self.root.create_time()
        self.stop_event=threading.Event(); self.samples=0; self.rss=0; self.private=0; self.io_read=0; self.observed={}
        self.thread = threading.Thread(target=self.sample, daemon=True); self.thread.start()
    def sample(self):
        while not self.stop_event.is_set():
            try:
                if self.root.create_time()!=self.initial: break
                ps=[self.root]+self.root.children(recursive=True)
                rss=private=rd=0
                for p in ps:
                    try:
                        identity=(p.pid,p.create_time());m=p.memory_info()
                        self.observed[identity]=p.name().lower()
                        rss+=m.rss;private+=getattr(m,"private",0)
                        rd+=p.io_counters().read_bytes
                    except (self.psutil.NoSuchProcess,self.psutil.AccessDenied):
                        pass
                self.samples+=1;self.rss=max(self.rss,rss);self.private=max(self.private,private);self.io_read=max(self.io_read,rd)
            except (self.psutil.NoSuchProcess,self.psutil.AccessDenied):
                break
            self.stop_event.wait(.05)
    def stop(self):
        self.stop_event.set(); self.thread.join(3)
        return {"samples":self.samples,"peak_sampled_tree_rss_bytes":self.rss,"peak_sampled_tree_private_bytes":self.private,
                "max_sampled_tree_read_bytes":self.io_read,"native_server_observed":any("llama-server" in n for n in self.observed.values()),
                "scope":"observed child tree incl root, 50ms; not allocator or physical I/O"}

def parse_wire(root,streaming):
    meta=json.loads((root/"wire.json").read_bytes())
    raw=(root/"request.bin").read_bytes()
    req=json.loads(raw)
    need(digest(raw)==meta["request_sha256"],"HOLD_WIRE_REQUEST")
    safe={"request_sha256":digest(raw),"message_sha256":digest(canonical(req.get("messages"))),"fields":sorted(req),"model":req.get("model"),
          "stream":req.get("stream"),"http_status":meta.get("http_status"),"wire_ms":meta.get("wire_ms"),"ttft_ms":meta.get("ttft_ms"),
          "request_id":meta.get("request_id"),"wire_eof":meta.get("wire_eof")}
    if not (root/"response.bin").exists():
        safe["reason"]="HOLD_NO_CLIENT_RESPONSE";return req,safe
    payload=(root/"response.bin").read_bytes()
    need(digest(payload)==meta.get("response_sha256"),"HOLD_WIRE_RESPONSE")
    if meta.get("http_status")!=200:
        err=json.loads(payload).get("error",{}).get("code","HOLD_CLIENT_HTTP")
        safe["reason"]=err if isinstance(err,str) and SAFE_CODES.fullmatch(err) else "HOLD_CLIENT_HTTP"
        return req,safe
    if streaming:
        parts=[];finish=None;usage=None;done=False;err=None
        for line in payload.splitlines():
            if not line.startswith(b"data:"): continue
            value=line[5:].strip()
            if value==b"[DONE]":done=True;continue
            row=json.loads(value)
            if "error" in row:
                err=row["error"].get("code","HOLD_STREAM");continue
            if row.get("usage") is not None: usage=row["usage"]
            for ch in row.get("choices",[]):
                content=ch.get("delta",{}).get("content")
                if content:parts.append(content)
                if ch.get("finish_reason"):finish=ch["finish_reason"]
        text="".join(parts)
        safe.update(done=done,finish=finish,usage=usage,content_sha256=digest(text.encode()),content_bytes=len(text.encode()),
                    reason=err if isinstance(err,str) and SAFE_CODES.fullmatch(err) else None)
        safe["complete"]=bool(done and text.strip() and finish in ("stop","length") and usage and not err)
    else:
        row=json.loads(payload); ch=row["choices"][0]; text=ch["message"]["content"]
        safe.update(finish=ch.get("finish_reason"),usage=row.get("usage"),content_sha256=digest(text.encode()),content_bytes=len(text.encode()),
                    complete=bool(text.strip() and ch.get("finish_reason") in ("stop","length") and row.get("usage")))
    return req,safe

def get_plan(port,key,rid):
    if not isinstance(rid,str) or not re.fullmatch(r"[a-f0-9]{32}",rid):return None
    status,row=http(port,"GET","/v1/bce/plan",key,extra={"X-BCE-Request-ID":rid})
    if status!=200:return {"http_status":status}
    plan=row.get("plan") or {}
    return {"status":row.get("status"),"release":row.get("release"),"real_dispatches":row.get("real_dispatches"),"role":row.get("role"),
            "plan":{k:plan.get(k) for k in ("model_sha256","map_sha256","runtime_archive_sha256","runtime_sha256","context","threads","cap_bytes",
                                                      "observed_prompt_tokens","native_completion_attempts","native_worker_released","release","elapsed_ns","reason")}}

def run_client(root,port,key,streaming,server):
    loc=root/("stream" if streaming else "unary"); loc.mkdir()
    # JSON is a valid YAML model-settings document; no request-field adaptation.
    extra={"max_tokens":OUTPUT,"seed":1,"num_retries":0,"extra_body":{"context_tokens":CONTEXT,"threads":THREADS,"bce_device":"CPU"}}
    if streaming: extra["stream_options"]={"include_usage":True}
    write(loc/"settings.yml",[{"name":"openai/Rapid","edit_format":"ask","use_repo_map":False,"use_temperature":True,
                              "reminder":"user","extra_params":extra}])
    write(loc/"metadata.json",{"openai/Rapid":{"max_tokens":OUTPUT,"max_input_tokens":CONTEXT-OUTPUT-16,"max_output_tokens":OUTPUT,
                                               "input_cost_per_token":0,"output_cost_per_token":0,"litellm_provider":"openai","mode":"chat"}})
    with (loc/"client.log").open("wb") as log:
        proc=subprocess.Popen([sys.executable,"-I","-B",str(Path(__file__).absolute()),"--client-dir",str(loc),"--port",str(port)]
                                +(["--streaming"] if streaming else []),cwd=loc,env=owned_env(loc,key,port),stdout=log,stderr=subprocess.STDOUT)
        watch=Sampler(proc); native=Sampler(server); start=time.perf_counter_ns()
        try:
            code=proc.wait(timeout=240)
        except subprocess.TimeoutExpired:
            proc.kill();proc.wait(timeout=10);code=-1
        finally:
            client_mem=watch.stop(); native_mem=native.stop()
    base={"stream":streaming,"aider_exit":code,"aider_wall_ms":(time.perf_counter_ns()-start)/1e6,
          "client_memory":client_mem,"gateway_tree_memory":native_mem}
    if not ((loc/"wire.json").is_file() and (loc/"request.bin").is_file()):
        # No arbitrary log dumping; disclose only safe, selected failure labels.
        log=(loc/"client.log").read_bytes()[:LIMIT].decode("utf-8","replace")
        labels=[x for x in ("HOLD_EXTERNAL_DNS","HOLD_EXTERNAL_HTTP","HOLD_EXTERNAL_CONNECT","HOLD_AIDER_VERSION",
                             "ModuleNotFoundError","unrecognized arguments","HOLD_NO_CLIENT_RETRY","Traceback","ContextWindowExceededError") if x in log]
        base.update(wire_observed=False,reason="HOLD_AIDER_NO_WIRE",diagnostic_labels=labels)
        receipt("AIDER",base);return None,base
    req,safe=parse_wire(loc,streaming);base.update(safe,wire_observed=True)
    used=json.loads((loc/"client_result.json").read_bytes()) if (loc/"client_result.json").is_file() else {}
    base["aider_consumed_exact"]=bool(used.get("named_class")=="AskCoder" and used.get("content_sha256")==safe.get("content_sha256") and used.get("content_bytes")==safe.get("content_bytes"))
    plan=get_plan(port,key,base.get("request_id"));base["plan"]=plan
    receipt("AIDER",base)
    return req,base

def bundle_identity(bundle, candidate_source=None, candidate_manifest_sha=None):
    m=json.loads((bundle/"manifest.json").read_bytes())
    need(m["engine_archive_sha256"]==ARCHIVE_SHA and m["model_included"] is False,"HOLD_PACKAGE_METADATA")
    if candidate_source is None and candidate_manifest_sha is None:
        need(m["source"]==RELEASE_SOURCE,"HOLD_PACKAGE_METADATA")
    else:
        need(type(candidate_source) is str and re.fullmatch(r"[0-9a-f]{40}",candidate_source)
             and candidate_source!=RELEASE_SOURCE and type(candidate_manifest_sha) is str
             and re.fullmatch(r"[0-9a-f]{64}",candidate_manifest_sha),"HOLD_CANDIDATE_IDENTITY")
        need(m["source"]==candidate_source and sha_file(bundle/"manifest.json")==candidate_manifest_sha
             and m["files"][CANDIDATE_GATEWAY]["sha256"]==CANDIDATE_GATEWAY_SHA
             and sha_file(bundle/CANDIDATE_GATEWAY)==CANDIDATE_GATEWAY_SHA,"HOLD_CANDIDATE_MANIFEST")
    return m


CONTROL = "DIRECT_ORIGINAL_ENGINE_MATCHED_DETACHED_LAUNCHER"
JOB_CAP = 800 * 1024**2
PREDICATES = ("active_one", "exact_cap", "private_in_cap", "peak_in_cap")


def matched_run(rh):
    pilot = rh.pilot
    engine = rh.bind_function(pilot._engine,
                              SuspendedProcess=rh.launch.detached_class(pilot.SuspendedProcess))
    return rh.bind_function(pilot.run_pilot, _engine=engine)


def profiled(observer, run, *args, **kwargs):
    need(sys.getprofile() is None, "HOLD_EXISTING_PROFILER")
    try:
        sys.setprofile(observer)
        return run(*args, **kwargs)
    finally:
        sys.setprofile(None)


def membership_summary(row, launch):
    # Never serialize the raw reader, including on an incomplete snapshot.
    live = [m for m in row.get("members", []) if m.get("status") == "HANDLE_VERIFIED"
            and m.get("state") == "LIVE"]
    names = [m.get("image_basename", "").casefold() for m in live]
    return dict(stable=row.get("list_stable") is True,
                owned_match=launch.single_live_row(row),
                live_count=len(live) if row.get("status") == "NATIVE_LIST_OBSERVED" else None,
                names=[n if n in ("llama-server.exe", "conhost.exe") else "OTHER" for n in names])


def job_witness(observer, launch, cap):
    diagnostic = launch.membership.diagnostic
    gates = [r for r in observer.rows if r["event"] == "ORIGINAL_REMAINING_FIT_ENTRY"]
    samples = [r for r in observer.rows if r["event"] == "OS_JOB_SAMPLE_RETURN"]
    members = [r for r in observer.membership if r["event"] == "ORIGINAL_SAMPLE_RETURN"]
    closes = [r for r in observer.membership if r["event"] == "ORIGINAL_CLOSE_ENTRY"]
    # Cold route with no activity callback: sample at remaining_fit, then at completion.
    # The observer captured the actual call arguments independently of both snapshots.
    gate = None
    if len(gates) == 1 and type(gates[0].get("cap_bytes")) is int:
        gate = diagnostic.job_predicates(gates[0], gates[0]["cap_bytes"])
        if any(gates[0].get(k) is not gate[k] for k in PREDICATES):
            gate = None
    snapshots = [membership_summary(r, launch) for r in members]
    empty = len(closes) == 1 and launch.empty_row(closes[0])
    errors = observer.errors + sum(r.get("status") != "NATIVE_LIST_OBSERVED" for r in observer.membership)
    complete = bool(gate and gate["cap_bytes"] == cap == JOB_CAP
                    and all(gate[k] for k in PREDICATES)
                    and observer.sample_count == len(samples) == len(members) == 2
                    and diagnostic.job_predicates(samples[0], cap) == gate
                    and all(s["owned_match"] and s["names"] == ["llama-server.exe"] for s in snapshots)
                    and all(r.get("observed_active") == 1 for r in members)
                    and members[0]["owned_pid"] == members[1]["owned_pid"]
                    and empty and observer.membership[-1] is closes[0]
                    and launch.accepted_membership(observer)
                    and not (observer.dropped or errors or observer.omitted))
    return dict(remaining_fit=gate, membership=snapshots, empty_at_close=empty,
                dropped=observer.dropped, errors=errors, omitted=observer.omitted, complete=complete)


def direct_worker(args):
    # Frozen bundled CPython, original ANN direct cold path. No product edits.
    bundle=Path(args.bundle)
    sys.path.insert(0,str(bundle/"docs/nexus-x10/genesis"))
    import portable_manifest as pm
    m=pm.verify(bundle)
    need(m==bundle_identity(bundle,args.candidate_source,args.candidate_manifest_sha),"HOLD_DIRECT_MANIFEST")
    import resource_harness_endpoint as rh
    rh.verify_sources()
    import product_runtime as runtime
    from alpha_pilot import CompletionRequest
    direct_run = matched_run(rh)
    observer = rh.launch.membership.MembershipObserver(rh.pilot)
    spec=json.loads(Path(args.direct).read_bytes()); req=spec["body"]
    body,_=rh.normalize(req)
    request=CompletionRequest(prompt=body["messages"][-1]["content"],role=body["role"],messages=body["messages"],stream=body["stream"],
                              context_tokens=body["context_tokens"],threads=body["threads"],output_tokens=body["max_tokens"],gpu=False)
    first=[None]; parts=[]; start=time.perf_counter_ns()
    def emit(text):
        if text and first[0] is None:first[0]=time.perf_counter_ns()
        parts.append(text)
    need(spec["cap_bytes"] == JOB_CAP, "HOLD_PLAN_JOB_CAP")
    result = profiled(observer, direct_run, runtime.verify_archive(runtime.bundled_archive(bundle)),
                      Path(args.model), Path(args.work), authorize=True, cap_mib=spec["cap_bytes"]//(1024**2),
                      request=request, emit=emit if request.stream else None)
    witness = job_witness(observer, rh.launch, spec["cap_bytes"])
    completion=result.get("completion") or {}; text=completion.get("response")
    code = result.get("reason")
    if code is not None and code not in ("HOLD_LIVE_JOB_ACCOUNTING", "HOLD_LIVE_JOB_HEADROOM",
                                         "HOLD_JOB_ASSIGNMENT", "HOLD_JOB_ASSIGN", "HOLD_JOB_QUERY",
                                         "HOLD_PROCESS_MEMORY", "HOLD_JOB_NOT_EMPTY", "HOLD_JOB_TERMINATION",
                                         "HOLD_MODEL_PROCESS_EXIT", "HOLD_LAUNCHER_DRIFT"):
        code = "HOLD_DIRECT_UNCLASSIFIED"
    safe={"control":CONTROL,"job":witness,"status":result.get("status"),"reason":code,"release":result.get("release"),"real_dispatches":result.get("real_dispatches"),
          "neural_inference":result.get("neural_inference"),"role":result.get("role"),"context_tokens":result.get("context_tokens"),
          "model_sha256":result.get("model_sha256"),"map_sha256":result.get("map_sha256"),"runtime_sha256":result.get("runtime_sha256"),
          "cap_bytes":result.get("cap_bytes"),"memory":result.get("memory"),"native_wall_us":result.get("wall_us"),
          "wall_ms":(time.perf_counter_ns()-start)/1e6,"ttft_ms":None if first[0] is None else (first[0]-start)/1e6,
          "prompt_tokens":completion.get("tokens_evaluated"),"completion_tokens":completion.get("tokens_predicted"),
          "finish":completion.get("finish_reason"),"content_sha256":digest(text.encode()) if isinstance(text,str) else None,
          "stream_matches":text=="".join(parts) if request.stream and isinstance(text,str) else None}
    write(args.output,safe)
    return 0 if result.get("status")=="PILOT_COMPLETION_RELEASE_PASS" and witness["complete"] else 2

def direct_control(root,bundle,model,req,aider_row,candidate_source=None,candidate_manifest_sha=None):
    plan=(aider_row.get("plan") or {}).get("plan") or {}
    needed=("model_sha256","map_sha256","runtime_archive_sha256","runtime_sha256","cap_bytes","context","threads","observed_prompt_tokens")
    need(all(plan.get(k) is not None for k in needed),"HOLD_PLAN_MISSING")
    need(plan["model_sha256"]==MODEL_SHA and plan["map_sha256"]==MAP_SHA and plan["runtime_archive_sha256"]==ARCHIVE_SHA and plan["runtime_sha256"]==SERVER_SHA,
         "HOLD_PLAN_IDENTITY")
    need(plan.get("native_completion_attempts")==1 and plan.get("native_worker_released") is True
         and plan.get("release")=="OWNED_JOB_EXIT","HOLD_PLAN_RELEASE")
    need(plan["context"]==CONTEXT and plan["threads"]==THREADS,"HOLD_PLAN_PROFILE")
    need(plan["observed_prompt_tokens"]==aider_row["usage"]["prompt_tokens"],"HOLD_PLAN_PROMPT_COUNTER")
    need(type(plan["cap_bytes"]) is int and plan["cap_bytes"]==JOB_CAP,"HOLD_PLAN_JOB_CAP")
    loc=root/("direct-stream" if req.get("stream") else "direct-unary");loc.mkdir()
    work=loc/"work";work.mkdir();input_file=loc/"input.json";output=loc/"result.json"
    write(input_file,{"body":req,"cap_bytes":plan["cap_bytes"]})
    command=[str(bundle/"runtime/python.exe"),"-I","-B","-S",str(Path(__file__).absolute()),"--direct",str(input_file),
             "--bundle",str(bundle),"--model",str(model),"--work",str(work),"--output",str(output)]
    if candidate_source is not None:command += ["--candidate-source",candidate_source,"--candidate-manifest-sha",candidate_manifest_sha]
    with (loc/"direct.log").open("wb") as log:
        p=subprocess.Popen(command,cwd=loc,stdout=log,stderr=subprocess.STDOUT)
        try: rc=p.wait(timeout=240)
        except subprocess.TimeoutExpired:
            p.kill();p.wait(timeout=10);rc=-1
    if not output.is_file():
        row={"status":"HOLD_DIRECT_NO_RECEIPT","exit":rc,"release":"UNKNOWN"}
    else:
        row=json.loads(output.read_bytes());row["exit"]=rc
    usage=aider_row["usage"]
    parity=(row.get("control")==CONTROL and (row.get("job") or {}).get("complete") is True
            and row.get("role")=="Rapid" and row.get("neural_inference")=="COMPLETION_OBSERVED"
            and (not req.get("stream") or (row.get("stream_matches") is True and (row.get("ttft_ms") or 0)>0))
            and (row.get("native_wall_us") or 0)>0 and (row.get("wall_ms") or 0)>0
            and (row.get("memory") or {}).get("job_limit_bytes")==JOB_CAP
            and rc==0 and row.get("status")=="PILOT_COMPLETION_RELEASE_PASS"
            and row.get("release")=="OWNED_JOB_EXIT" and row.get("real_dispatches")==1
            and row.get("model_sha256")==MODEL_SHA and row.get("map_sha256")==MAP_SHA and row.get("runtime_sha256")==plan["runtime_sha256"]==SERVER_SHA
            and row.get("context_tokens")==CONTEXT and row.get("cap_bytes")==plan["cap_bytes"]
            and row.get("content_sha256")==aider_row["content_sha256"] and row.get("finish")==aider_row["finish"]
            and row.get("prompt_tokens")==usage["prompt_tokens"] and row.get("completion_tokens")==usage["completion_tokens"])
    row["paired_exact_text_and_token_counts"]=parity
    row["generated_token_ids"]="NOT_EXPOSED"
    receipt("DIRECT",row)
    need((row.get("job") or {}).get("complete") is True,"HOLD_DIRECT_JOB_WITNESS")
    need(parity,"HOLD_DIRECT_PARITY")
    return row

def cancellation(port,key,req):
    # Separate scoped gateway probe, not represented as an Aider client feature.
    body=dict(req);body["stream"]=True;body["stream_options"]={"include_usage":True}
    rid=uuid.uuid4().hex; conn=http_client.HTTPConnection("127.0.0.1",port,timeout=45)
    try:
        conn.request("POST","/v1/chat/completions",canonical(body),{"Authorization":"Bearer "+key,"Content-Type":"application/json","X-BCE-Request-ID":rid})
        response=conn.getresponse()
        need(response.status==200,"HOLD_CANCEL_START")
        status,cancel=http(port,"POST","/v1/bce/cancel",key,{"request_id":rid},timeout=30)
        raw=response.read(LIMIT+1)
        need(len(raw)<=LIMIT,"HOLD_CANCEL_BOUND")
        need(b"[DONE]" not in raw,"HOLD_CANCEL_DONE")
        # A cancellation response is not a trusted cleanup receipt; poll actual plan.
        deadline=time.monotonic()+35;plan=None
        while time.monotonic()<deadline:
            plan=get_plan(port,key,rid)
            if plan and plan.get("release") in ("NOT_STARTED","OWNED_JOB_EXIT","OWNED_PROCESS_EXIT_UNASSIGNED") and plan.get("status")!="EXECUTION_PENDING":break
            time.sleep(.25)
        ok=(status==202 and cancel.get("status")=="STOP_REQUESTED" and b"HOLD_CANCELLED" in raw and isinstance(plan,dict)
            and plan.get("status") not in (None,"EXECUTION_PENDING","PILOT_COMPLETION_RELEASE_PASS")
            and plan.get("real_dispatches")==0
            and plan.get("release") in ("NOT_STARTED","OWNED_JOB_EXIT","OWNED_PROCESS_EXIT_UNASSIGNED"))
        receipt("CANCEL",{"accepted_status":status,"cancel_status":cancel.get("status"),"no_done":True,"plan":plan,"pass_scoped":ok,
                           "during_native_inference":"NOT_ESTABLISHED","no_followup_dispatch":True})
        need(ok,"HOLD_CANCEL_RELEASE")
    finally:conn.close()

def owner_checks(cleanup, bundle, state, cred, ownerfile):
    # Evaluate both paths even after a residual. Lack of a trusted binding is unknown.
    if (cred is None or cred.parent.parent != state or cred.name != "session.json"
            or ownerfile != cred.parent/"owner.json"
            or not re.fullmatch(r"BCE-Genesis-Harness-[0-9a-f]{32}", cred.parent.name)):
        return dict(credentials={"api":"UNKNOWN", "owner":"UNKNOWN"},
                    absence_confirmed=False, cleanup_confirmed=False)
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(bundle/"docs/nexus-x10/genesis")]
    try:
        from g21_1r_cleanup_observer import owner_evidence
        from portable_manifest import safe_chain
    finally:
        del sys.path[:2]
    return owner_evidence(cleanup, cred.parent, safe_chain)


def main_run(args):
    root=Path(args.work).absolute();bundle=Path(args.bundle).absolute();model=Path(args.model).absolute()
    need(os.name=="nt","HOLD_WINDOWS_REQUIRED")
    need(callable(http_client.HTTPConnection),"HOLD_HTTP_TRANSPORT_BINDING")
    need(model.stat().st_size==144811072 and sha_file(model)==MODEL_SHA,"HOLD_MODEL_CUSTODY")
    m=bundle_identity(bundle,args.candidate_source,args.candidate_manifest_sha)
    versions={k:importlib.metadata.version(k) for k in ("aider-chat","litellm","openai","httpx","psutil")}
    need(versions=={"aider-chat":"0.86.2","litellm":"1.81.10","openai":"2.20.0","httpx":"0.28.1","psutil":"7.2.2"},"HOLD_DEPENDENCY_PINS")
    receipt("CUSTODY",{"model_sha256":MODEL_SHA,"model_bytes":model.stat().st_size,"model_revision":"91e94c6d3178482531fc34c5532744446f584317",
                       "model_license":"Apache-2.0","release_source":m["source"],"versions":versions,"package_files":len(m["files"])})
    state=root/"state";state.mkdir()
    server_log=root/"gateway.log"; server=None; key=owner=None; port=None; sid=None; cred=None; ownerfile=None; outcome="HOLD"
    try:
        with server_log.open("wb") as log:
            server=subprocess.Popen([str(bundle/"runtime/python.exe"),"-I","-B","-S",str(bundle/"docs/nexus-x10/genesis/portable_harness.py"),
                                     "--headless","--state-parent",str(state),"--rapid",str(model)],cwd=root,stdout=log,stderr=subprocess.STDOUT)
        end=time.monotonic()+80;ready=None
        while time.monotonic()<end:
            if server.poll() is not None:break
            for line in server_log.read_text(encoding="utf-8",errors="replace").splitlines():
                if line.startswith("BCE_HARNESS_READY "):ready=json.loads(line.split(" ",1)[1]);break
            if ready:break
            time.sleep(.25)
        need(ready is not None,"HOLD_GATEWAY_START")
        cred=Path(ready["session_file"]);ownerfile=Path(ready["owner_file"])
        need(cred.parent.parent==state and ownerfile.parent==cred.parent and cred.name=="session.json" and ownerfile.name=="owner.json","HOLD_CREDENTIAL_SCOPE")
        auth=json.loads(cred.read_bytes());own=json.loads(ownerfile.read_bytes())
        key=auth["api_key"];owner=own["control_key"];sid=auth["session_id"];base=auth["base_url"]
        need(key!=owner and own["session_id"]==sid and own["base_url"]==base==ready["base_url"],"HOLD_CREDENTIAL_IDENTITY")
        match=re.fullmatch(r"http://127\.0\.0\.1:([1-9][0-9]{0,4})/v1",base);need(match,"HOLD_LOOPBACK")
        port=int(match.group(1))
        codes=[http(port,"GET","/v1/models")[0],http(port,"GET","/v1/models",owner)[0],
               http(port,"GET","/v1/models",key,extra={"Origin":"https://example.invalid"})[0],
               http(port,"POST","/v1/bce/shutdown",key,{"session_id":sid})[0]]
        s,models=http(port,"GET","/v1/models",key);t,cap=http(port,"GET","/v1/bce/capabilities",key)
        good=codes==[401,401,403,401] and (s,t)==(200,200) and [x["id"] for x in models["data"]]==["Rapid"] and cap["device"]=="CPU" and not cap["persistent"] and cap["tools"]=="UNSUPPORTED"
        receipt("AUTH",{"negative_codes":codes,"catalog_roles":[x["id"] for x in models.get("data",[])],"device":cap.get("device"),"tools":cap.get("tools"),"pass":good})
        need(good,"HOLD_AUTH_OR_CAPABILITIES")
        observed=[]
        for streaming in (False,True):
            req,row=run_client(root,port,key,streaming,server)
            need(req is not None and row.get("complete") and row.get("aider_consumed_exact") and row.get("aider_exit")==0 and (row.get("plan") or {}).get("status")=="PILOT_COMPLETION_RELEASE_PASS"
                 and row["plan"]["release"]=="OWNED_JOB_EXIT" and row["plan"]["real_dispatches"]==1,
                 "HOLD_AIDER_COMPATIBILITY")
            need(req.get("model")=="Rapid" and req.get("context_tokens")==CONTEXT and req.get("threads")==THREADS
                 and req.get("stream",False) is streaming and req.get("max_tokens",req.get("max_completion_tokens"))==OUTPUT,"HOLD_AIDER_PROFILE")
            need(row["http_status"]==200 and (row["wire_ms"] or 0)>0
                 and (not streaming or (row["ttft_ms"] or 0)>0)
                 and all((row[k]["peak_sampled_tree_private_bytes"] or 0)>0
                         for k in ("client_memory","gateway_tree_memory")), "HOLD_AIDER_MEASUREMENT")
            direct_control(root,bundle,model,req,row,args.candidate_source,args.candidate_manifest_sha)
            observed.append(req)
        cancellation(port,key,observed[-1])
        outcome="PASS_SCOPED_NAMED_AIDER_AND_TEXT_TOKEN_COUNT_PARITY"
    except Exception as exc:
        receipt("HOLD",fault(exc))
    finally:
        released=False;cleanup=False;exit_code=None
        if server is not None:
            if server.poll() is None and port is not None and owner is not None:
                try:
                    code,res=http(port,"POST","/v1/bce/shutdown",owner,{"session_id":sid},timeout=15)
                    need(code==202,"HOLD_OWNER_SHUTDOWN")
                except Exception as exc:receipt("STOP_HOLD",fault(exc))
            try: exit_code=server.wait(timeout=40)
            except subprocess.TimeoutExpired:pass
            if exit_code is not None:
                for line in server_log.read_text(encoding="utf-8",errors="replace").splitlines():
                    if line.startswith("BCE_HARNESS_EXIT "):
                        row=json.loads(line.split(" ",1)[1])
                        released=row.get("release") in ("NOT_STARTED","OWNED_JOB_EXIT","OWNED_PROCESS_EXIT_UNASSIGNED")
                        evidence=owner_checks(row.get("cleanup"),bundle,state,cred,ownerfile)
                        cleanup=evidence["cleanup_confirmed"]
                        receipt("OWNER_EXIT",{"release":row.get("release"),"cleanup":row.get("cleanup"),"status":row.get("status"),"launcher_exit":exit_code,**evidence})
                # Never remove a still-active or unconfirmed native workspace.
                direct_released = True
                for loc in (root/"direct-unary", root/"direct-stream"):
                    if loc.exists():
                        result_file = loc/"result.json"
                        direct_released &= result_file.is_file() and json.loads(result_file.read_bytes()).get("release") in (
                            "NOT_STARTED", "OWNED_JOB_EXIT", "OWNED_PROCESS_EXIT_UNASSIGNED")
                released = released and direct_released
                if released and cleanup and exit_code==0:(root/"safe-to-delete").write_text("confirmed")
        if not (released and cleanup and exit_code==0):outcome="HOLD_RELEASE_OR_CLEANUP"
        receipt("FINAL",{"decision":outcome,"release_confirmed":released,"cleanup_confirmed":cleanup,"owner_exit":exit_code,
                         "tool_calls":"UNSUPPORTED","independent_g00":"NOT_RUN","generated_token_ids":"NOT_EXPOSED",
                         "physical_ssd_vram":"NOT_OBSERVED","runtime_paths":"candidate resource fence + "+CONTROL if args.candidate_source else "original unchanged G16.9R + direct original CPU"})
    return 0 if outcome.startswith("PASS_SCOPED") else 2

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--wheel");parser.add_argument("--client-dir");parser.add_argument("--port",type=int)
    parser.add_argument("--streaming",action="store_true");parser.add_argument("--bundle");parser.add_argument("--model")
    parser.add_argument("--work");parser.add_argument("--direct");parser.add_argument("--output")
    parser.add_argument("--candidate-source");parser.add_argument("--candidate-manifest-sha")
    a=parser.parse_args()
    if a.wheel: wheel_verify(a.wheel);return 0
    if a.client_dir:return aider_client(a)
    if a.direct:return direct_worker(a)
    return main_run(a)

if __name__=="__main__":
    try:raise SystemExit(main())
    except Exception as exc:
        receipt("PRECONDITION_HOLD",fault(exc))
        raise SystemExit(2)
