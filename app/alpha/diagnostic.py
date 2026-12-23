"""Owner Alpha automated diagnostic; only disposable synthetic data, no model downloads."""
import argparse
from contextlib import contextmanager, closing
import hashlib
import http.client
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import tempfile
import time
import zipfile

HERE=Path(__file__).resolve().parent
APP=HERE.parent
ROOT=APP.parent
sys.path[:0]=[str(HERE),str(APP),str(ROOT/"research/bce-executable-memory/BCE-FCR015")]
import start_center as center
import telemetry as tm
INSTALLED=(ROOT/"installer/install_core.py").is_file()
if INSTALLED:
    sp,_=center.arena_converter.source_product()
    import synthetic_fixture
else:
    import studio_product as sp

FIXTURE=ROOT/"research/mb2-neural/c15/tiny-mixed.bcebrain"
BRAIN_SHA="233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911"
SOURCE_SHA="4eb9bb6c24bfc58e2ccd7e857ba8d464149041f837f6893ea954e10b7468e3b6"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def handoff_checks(converted, c17, hybrid):
    """Check the canonical published file, not its temporary 8.3 spelling."""
    center.core.safe_dir(converted.parent)
    original = center.core.no_link(converted)
    canonical = converted.resolve(strict=True)
    center.core.safe_dir(canonical.parent)
    center.core.require(os.path.samestat(original, center.core.no_link(canonical)),
                        "diagnostic publication identity changed")
    return {mode: {"digest": v["digest"] == BRAIN_SHA,
                   "path": Path(v["input"]) == canonical,
                   "explicit_mode": center.MODES.get(v["mode"]) == (mode, None),
                   "create_refused": v["create"] is False}
            for mode, v in (("c17", c17), ("hybrid", hybrid))}


def operation_evidence(result, elapsed):
    """Same allowlisted engine receipt and measured projection as Arena."""
    op={}
    if type(result) is not dict:
        return op
    if result.get("failure_hint") in ("DESTINATION_NONCANONICAL", "DESTINATION_OCCUPIED_OR_ALIAS",
            "DESTINATION_IDENTITY_CHANGED", "DESTINATION_PUBLICATION_COLLISION"):
        op["failure_hint"] = result["failure_hint"]
    receipt=result.get("receipt")
    if type(receipt) is dict:
        op["engine_receipt"]=sp.receipt.redact(receipt)
        evaluated=op["engine_receipt"].get("evaluated_count")
        if type(evaluated) is int:
            op["evaluated_positions"]=evaluated
            op["evaluated_positions_per_request_second"]=evaluated/max(elapsed,1e-9)
            op["evaluation_rate_scope"]="live evaluated positions per whole HTTP request; includes prompt"
    cost=result.get("hybrid_cost")
    if type(cost) is dict:
        op["hybrid_cost"]=sp.receipt.redact({"hybrid_cost":cost}).get("hybrid_cost",{})
    observed=center.arena_converter.measured_resources(result.get("product_resources"))
    if observed is not None:
        op["product_resources"]=observed
    generated=result.get("result")
    if type(generated) is dict and type(generated.get("selected_ids")) is list:
        op["selected_tokens"]=len(generated["selected_ids"])
        op["selected_tokens_per_request_second"]=op["selected_tokens"]/max(elapsed,1e-9)
        op["selected_rate_scope"]="returned selections per whole HTTP request; not decoder throughput"
    return op

class Diagnostic:
    def __init__(self):
        self.checks=[];self.sessions=[];self.operations=[];self.failure=None;self.current_check=None
    def check(self,name,condition,detail=None):
        self.current_check=name
        self.checks.append({"name":name,"status":"PASS" if condition else "FAIL"})
        if detail is not None: self.checks[-1]["detail"]=detail
        print(self.checks[-1]["status"],name,flush=True)
        if not condition: raise AssertionError(name)
    @contextmanager
    def serve(self,values,*,handoff=False):
        mode=values["mode"]; t=time.perf_counter()
        self.current_check="readiness: "+mode
        session=center.Session(center.command_for(values))
        sample=tm.Sampler(session.proc.pid).start()
        record={"mode":mode,"start_gpu":tm.gpu()}
        try:
            deadline=time.monotonic()+120
            while time.monotonic()<deadline:
                try: event,url=session.events.get(timeout=.25)
                except queue.Empty:
                    if session.proc.poll() is not None: raise RuntimeError("child exited before readiness")
                    continue
                if event!="ready": raise RuntimeError("service refused readiness")
                break
            else: raise TimeoutError("service readiness")
            record["readiness_seconds"]=time.perf_counter()-t
            port=int(re.fullmatch(r"http://127\.0\.0\.1:(\d+)/",url)[1])
            def request(path,data=None,token=None):
                headers={}
                if token: headers["X-BCE-Session"]=token
                if data is not None: headers.update({"Origin":url[:-1],"Content-Type":"application/json"})
                with closing(http.client.HTTPConnection("127.0.0.1",port,timeout=120)) as conn:
                    conn.request("GET" if data is None else "POST",path,None if data is None else json.dumps(data),headers)
                    r=conn.getresponse();return r.status,r.read(4*1024*1024),dict(r.getheaders())
            status,page,heads=request("/")
            token=re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"',page)
            self.check("readiness + browser shell + CSP "+mode,status==200 and token is not None and "default-src 'none'" in heads.get("Content-Security-Policy",""))
            token=token[1].decode()
            def call(path,data=None,status=200,authorized=True):
                self.current_check=mode+" "+path
                start=time.perf_counter()
                code,raw,_=request(path,data,token if authorized else None)
                elapsed=time.perf_counter()-start
                op={"mode":mode,"route":path,"http_status":code,"request_seconds":elapsed}
                try: result=json.loads(raw)
                except ValueError: result={}
                op.update(operation_evidence(result,elapsed))
                self.operations.append(op)
                if code!=status: raise RuntimeError("HTTP "+str(code)+" for "+path)
                return result
            yield (call,request,session) if handoff else (call,request)
        except Exception as exc:
            self.failure={"mode":mode,"check":self.current_check,"type":type(exc).__name__}
            raise
        finally:
            record["telemetry"]=sample.stop()
            record["end_gpu"]=tm.gpu()
            session.stop()
            try: rc=session.proc.wait(timeout=45)
            except subprocess.TimeoutExpired:
                # Emergency stop only dedicated disposable diagnostic child.
                session.proc.kill();session.proc.wait(timeout=10);rc=-1
            session.finish()
            record["exit_code"]=rc;record["startup_phases"]=list(session.startup_phases);record["startup_frames"]=list(session.startup_frames);self.sessions.append(record)
            self.check("cooperative stop "+mode,rc==0)

    def e2e(self,root,*,workspace=None,product=False,primary="reference"):
        data=root/"workspace" if workspace is None else center.core.safe_dir(workspace)
        if workspace is None:
            data.mkdir()
        else:
            center.core.require(not any(data.iterdir()), "installed diagnostic requires disposable empty workspace")
        owner=data/"owner.txt";owner.write_text("unchanged owner data")
        source=root/"tiny.gguf"; converted=root/"converted.bcebrain"
        if INSTALLED:
            synthetic_fixture.fixture_model(source,True)
            sha=digest(source)
        else:
            sha=sp.fixture_source(FIXTURE,source)
        self.check("pinned synthetic GGUF identity",sha==SOURCE_SHA)
        values=dict(mode="Symbolic — "+primary,workspace=str(data),input="",digest="",profile="alpha",budget="4",target="",create=False)
        with self.serve(values) as (call,request):
            if product:
                info=call("/arena-info")
                self.check("explicit primary backend and no fallback",info["engine"]==primary and info["backend"]==("Rust native" if primary=="native" else "Python reference") and center.MODES.get("Symbolic — reference")==("symbolic","reference"))
            facts={"source":"Final isolated synthetic graph","facts":[["edge","alpha","beta"],["edge","beta","gamma"]],"rules":["reach-direct","reach-recursive"]}
            p=call("/preview",facts);rev=call("/commit",{"data":facts,"digest":p["digest"],"rights":True})["revision"]
            q=call("/query",["reach","alpha","gamma"])
            self.check("symbolic import -> persisted revision -> proof",q["verified"] and q["matches"]==[["reach","alpha","gamma"]] and q["revision"]==rev)
            self.check("anonymous state refused",request("/state")[0] in (403,404))
        symdb=data/"arena-v1"/("rev-"+rev)/"store.db";dbhash=digest(symdb)
        gg=dict(values,mode="GGUF — prepare Brain",input=str(source),digest=sha,target=str(converted),create=True)
        with self.serve(gg,handoff=True) as (call,request,session):
            self.check("GGUF route scope",call("/converter-state")["mode"]=="gguf")
            i=call("/converter/inspect",{})
            self.check("actual inspection and rights requirement",i["sha256"]==sha and i["decoder_status"]=="SCHEMA_PASS" and i["rights_status"]=="RIGHTS_CONFIRMATION_REQUIRED")
            call("/converter/convert",{"inspection":i["inspection"],"grant":"0"*64,"confirm":True},status=400)
            self.check("conversion without grant refused",not converted.exists())
            g=call("/converter/confirm-rights",{"inspection":i["inspection"],"evidence":i["rights_evidence_digest"],"attestation":sp.rights.ATTESTATION})
            self.check("explicit fixture rights grant",g["rights_status"]=="LOCAL_RIGHTS_CONFIRMED")
            out=call("/converter/convert",{"inspection":g["inspection"],"grant":g["rights_grant_id"],"confirm":True})
            self.check("actual GGUF conversion and published digest",converted.is_file() and out["brain_sha256"]==BRAIN_SHA and digest(converted)==BRAIN_SHA)
            self.check("published decoder schema",out["validation"]["status"]=="DECODER_SCHEMA_PASS")
            self.sizes={"source_bytes":source.stat().st_size,"brain_bytes":converted.stat().st_size}
            if product:
                cv=session.prepare_brain("c17");hv=session.prepare_brain("hybrid")
                handoff=handoff_checks(converted,cv,hv)
                self.check("verified Start Center handoff",all(all(row.values()) for row in handoff.values()),detail=handoff)
                cv["create"]=True;hv["create"]=True
                self.check("conversion resource observation",out.get("product_resources",{}).get("scope")=="WHOLE_PROCESS_BEFORE_AFTER_NOT_OPERATION_PEAK")
        source.unlink()
        self.check("separate synthetic GGUF no longer present",not source.exists())
        if not product: cv=dict(values,mode="C17 — Brain",input=str(converted),digest=BRAIN_SHA,create=True)
        with self.serve(cv) as (call,request):
            self.check("converted Brain admitted",call("/converter-state")["brain_sha256"]==BRAIN_SHA)
            o=call("/converter/run",{"prompt":"ab","limit":3,"persist":False})
            self.check("actual C17 synthetic generation with no separate GGUF",o["route"]=="NEURAL_C17" and o["result"]["selected_ids"]==[9,3,5] and o["truth"] is None)
            if product:
                self.check("C17 measured vs estimate and live evaluation",o.get("product_resources",{}).get("scope")=="WHOLE_PROCESS_BEFORE_AFTER_NOT_OPERATION_PEAK" and o["receipt"]["resource_plan"]["scope"]=="EXACT_REQUEST_ESTIMATE_NOT_RSS_CAP" and o["receipt"]["evaluated_count"]>0)
            call("/converter/registry",{},status=404)
            self.check("C17 refuses hybrid registry",not (data/"arena-c17-v1/alpha/c19-registry.sqlite").exists())
        if not product: hv=dict(cv,mode="Hybrid — Brain")
        with self.serve(hv) as (call,request):
            call("/converter/activate",{"confirm":True})
            payload={"prompt":"ab","limit":3,"persist":True}
            a=call("/converter/run",payload);b=call("/converter/run",payload);c=call("/converter/run",payload)
            self.check("hybrid verified exact reuse",a["observation_state"]=="PENDING" and b["observation_state"]=="VERIFIED" and c["route"]=="EXACT_NEURAL_REUSE" and c["hybrid_cost"]["neural_calls_avoided"]==1)
            # Exact reuse is not live neural throughput.
            if product:
                self.check("Hybrid exact reuse zero evaluations",c["receipt"]["evaluated_count"]==0 and c.get("product_resources",{}).get("scope")=="WHOLE_PROCESS_BEFORE_AFTER_NOT_OPERATION_PEAK")
        with self.serve(dict(hv,create=False)) as (call,request):
            self.check("hybrid persistence across Start Center restart",call("/converter/run",payload)["route"]=="EXACT_NEURAL_REUSE")
        with self.serve(values) as (call,request):
            self.check("symbolic revision preserved after other modes",call("/state")["revision"]==rev and digest(symdb)==dbhash)
        self.check("separate workspace roots and owner file",all((data/x).is_dir() for x in ("arena-v1","arena-gguf-v1","arena-c17-v1","arena-hybrid-v1")) and owner.read_text()=="unchanged owner data")

def regression():
    # Existing 21 tests in a separate interpreter to avoid source module shadowing.
    code=r"""import json,unittest,sys,io,re,pathlib
suite=unittest.defaultTestLoader.discover(sys.argv[1],pattern='test_*.py')
result=unittest.TextTestRunner(stream=io.StringIO(),verbosity=0).run(suite)
def frames(tb):
    return [dict(file=pathlib.Path(p).name,line=int(n),function=f) for p,n,f in re.findall(r'File "([^"]+)", line (\d+) in ([A-Za-z0-9_<>.]+)',tb)][-12:]
print(json.dumps(dict(details={t.id():frames(tb) for t,tb in result.failures+result.errors},run=result.testsRun,failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=[t.id() for t,_ in result.skipped],success=result.wasSuccessful())))
"""
    try:
        p=subprocess.run([sys.executable,"-I","-B","-c",code,str(APP/"tests")],capture_output=True,text=True,timeout=300)
        r=json.loads(p.stdout.splitlines()[-1])
        r["status"]="PASS" if p.returncode==0 and r["success"] and r["run"]==21 and not r["skipped"] else "FAIL"
        return r
    except (OSError,ValueError,IndexError,subprocess.SubprocessError):
        return {"status":"FAIL","detail":"regression subprocess refused or timed out"}

def tkinter_probe():
    if sys.platform!="win32": return {"status":"NOT_RUN","reason":"Windows desktop required"}
    try:
        import tkinter as tk
        root=tk.Tk()
        try:
            root.title("BCE diagnostic");root.geometry("240x80")
            tk.Label(root,text="BCE diagnostic in progress").pack()
            root.update_idletasks();root.update()
            return {"status":"PASS" if root.winfo_ismapped() else "FAIL","scope":"Tk mapping only; no visual acceptance"}
        finally: root.destroy()
    except Exception as e: return {"status":"FAIL","type":type(e).__name__}

def run(report_path,skip_regression=False):
    import numpy
    begin=time.perf_counter()
    d=Diagnostic()
    report={"schema":"BCE-ALPHA-DIAGNOSTIC-1","scope":"synthetic local Alpha; no admission, real LLM, GPU inference or build",
            "python":sys.version.split()[0],"numpy":numpy.__version__,
            "runtime_lock_sha256":os.environ.get("BCE_ALPHA_RUNTIME_LOCK_SHA256"),
            "fixture_sha256":BRAIN_SHA,"source_sha256":SOURCE_SHA,"checks":d.checks,
            "sessions":d.sessions,"operations":d.operations,"source_pins":{p:digest(APP/p) for p in ("pins.json","converter-pins.json","launch.py","start_center.py","win_supervision.py","alpha/diagnostic.py","alpha/telemetry.py","alpha/bootstrap-lock.json")}}
    try:
        manifest=ROOT/"PREVIEW_MANIFEST.json"
        if manifest.is_file():
            provenance=json.loads(manifest.read_text(encoding="utf-8"))
            report["preview_source_commit"]=provenance["source_commit"]
            report["preview_manifest_sha256"]=digest(manifest)
        report["hardware"]=tm.hardware(report_path.parent)
        report["tk"]=tkinter_probe()
        if INSTALLED:
            center.core.require(Path(sys.executable).resolve()==(ROOT/"runtime/python.exe").resolve() and center.launch.native_runtime.available(),"installed Native/private runtime required")
        report["regression"]={"status":"NOT_RUN"} if skip_regression or INSTALLED else regression()
        with tempfile.TemporaryDirectory(prefix="bce-alpha-diagnostic-") as tmp:
            d.e2e(Path(tmp),product=INSTALLED,primary="native" if INSTALLED else "reference")
        report["sizes"]=d.sizes
        report["product_mode"]="installed-native" if INSTALLED else "source-reference"
        report["status"]="PASS" if len(d.checks)==(34 if INSTALLED else 29) and report["regression"]["status"] in ("PASS","NOT_RUN") and report["tk"]["status"]!="FAIL" else "FAIL"
    except Exception as e:
        report.update(status="FAIL",error_type=type(e).__name__,failed_check=(d.failure or {}).get("check",d.current_check),failure=d.failure)
    report["wall_seconds"]=time.perf_counter()-begin
    # Fresh file only. No raw stdout, local paths, account, prompt or user data.
    raw=json.dumps(report,indent=2,allow_nan=False).encode()
    with zipfile.ZipFile(report_path,"x",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("report.json",raw)
        z.writestr("README.txt","BCE Alpha diagnostic; share this ZIP with project maintainer. UNAVAILABLE is not a failure. No real-model or Windows package qualification.")
    with zipfile.ZipFile(report_path) as z:
        if z.testzip() is not None or z.read("report.json")!=raw: raise OSError("report readback failed")
    print("BCE diagnostic",report["status"],len(d.checks),"checks",flush=True)
    return 0 if report["status"]=="PASS" else 2

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--report",required=True,type=Path)
    parser.add_argument("--delta-only",action="store_true",help="developer delta smoke only, skips historical 21 regression")
    args=parser.parse_args()
    path=args.report.absolute()
    if path.suffix.lower()!=".zip" or path.exists(): parser.error("fresh ZIP path required")
    center.core.safe_dir(path.parent)
    return run(path,args.delta_only)
if __name__=="__main__": raise SystemExit(main())
