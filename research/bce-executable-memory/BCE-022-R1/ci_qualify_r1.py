"""Hosted qualification of the frozen BCE-022 harness. No model or paid service calls.
Print stage receipts immediately; raw observations retained in chunked gzip/base64 logs.
No retries, no alternative solver substitution, no artifact storage.
"""
import argparse, base64, gzip, hashlib, json, platform, sys, tempfile, traceback
from pathlib import Path
import qualify_r1 as Q

def emit(event, data):
    print("BCE022_R1 " + json.dumps({"event": event, **data}, sort_keys=True, allow_nan=False), flush=True)

def evidence(name, value):
    raw = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    encoded = base64.b64encode(gzip.compress(raw, mtime=0)).decode("ascii")
    chunks = [encoded[i:i+3000] for i in range(0,len(encoded),3000)]
    emit("evidence", {"name":name,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"chunks":len(chunks)})
    for index, chunk in enumerate(chunks):
        print(f"BCE022_R1_RAW {name} {index+1}/{len(chunks)} {chunk}", flush=True)

def summary(rows):
    return {"capacity":rows.get("capacity"),"imported":rows.get("imported"),
            "transfer":rows.get("transfer"),"reuse":rows.get("reuse"),
            "scenarios":rows.get("scenarios"),"revoked":rows.get("revoked"),
            "base_unchanged":rows.get("base_unchanged"),"publication_failure_isolated":rows.get("publication_failure_isolated"),
            "stale_approval_rejected":rows.get("stale_approval_rejected"),
            "benchmark":rows.get("benchmark"),"lifecycle_ms":rows.get("lifecycle_ms")}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--exe",type=Path,required=True)
    exe=parser.parse_args().exe.resolve()
    Q.require(exe.is_file(),"Native binary missing; no fallback")
    emit("host",{"host":platform.platform(),"python":sys.version,"exe_sha256":hashlib.sha256(exe.read_bytes()).hexdigest(),"generated_git_blobs":Q.GENERATED})
    emit("adapter_negative",{"scope":"separate test_session and test_adapter steps"})
    failures=[]
    results={}
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for name, operation in (
            ("recovery",lambda:Q.native_crash(exe,root/"crash")),
            ("reference",lambda:Q.lifecycle(root/"reference",full=True)),
            ("native",lambda:Q.lifecycle(root/"native",exe,full=True))):
            emit("start",{"stage":name})
            try:
                value=operation()
                results[name]=value
                emit("stage_pass",{"stage":name,"result":value if name=="recovery" else summary(value)})
                evidence(name,value)
            except Exception as exc:
                failure={"stage":name,"type":type(exc).__name__,"reason":str(exc)}
                failures.append(failure)
                emit("stage_fail",failure)
                traceback.print_exc()
        parity="NOT_RUN"
        if "reference" in results and "native" in results:
            lhs={k:v for k,v in results["reference"].items() if k not in ("benchmark","lifecycle_ms")}
            rhs={k:v for k,v in results["native"].items() if k not in ("benchmark","lifecycle_ms")}
            parity="PASS" if lhs==rhs else "FAIL"
            if parity=="FAIL":
                failures.append({"stage":"parity","keys":[k for k in sorted(lhs.keys()|rhs.keys()) if lhs.get(k)!=rhs.get(k)]})
        emit("final",{"parity":parity,"recovery":"PASS" if "recovery" in results else "FAIL","native":"PASS_IN_SCOPE" if not failures and parity=="PASS" else "HOLD","failures":failures})
    return 0 if not failures and parity=="PASS" else 1

if __name__=="__main__":
    sys.exit(main())
