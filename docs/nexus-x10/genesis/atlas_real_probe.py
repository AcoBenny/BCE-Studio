"""G12.1 one hosted CPU trace with pinned existing archive custody and one model.
No downloads here, no automatic retry, no prompt or response logging.
"""
from pathlib import Path
import argparse
import hashlib
import json
import platform
import re
import sys

import atlas_dynamic as D
from atlas_adapter import Atlas, Hold

ROOT=Path(__file__).resolve().parents[3]
ANN=ROOT/"docs"/"ann"
MODEL="SmolLM2-135M-Instruct-Q8_0.gguf"
MODEL_SHA="40f7094960b6ede829145d102ca79451b364b27d9d8694d4406e002024cff357"
MODEL_BYTES=144811072
# Independently derived before acquisition from frozen prior header evidence +
# prior fully verified source SHA, using unchanged ANN _from_inspection.
MAP_SHA="ec0ef57fe564da7b8e5d6dde3b09f3d2444b7d38dd722834145fd9c1a1abe2c6"
ARCHIVE="llama-b13667-bin-win-cpu-x64.zip"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def need(ok,reason):
    if not ok: raise ValueError(reason)


def verify_source():
    need(all(sha(ROOT/p)==digest for p,digest in D.SOURCE_PINS.items()),"HOLD_SOURCE_PINS")


def preflight(stage):
    verify_source()
    import product_runtime as p
    import alpha_pilot as pilot
    archive=stage/ARCHIVE
    p.assemble_custody(ANN/"runtime-assets",archive)
    need(archive.stat().st_size==27763086 and sha(archive)==D.ARCHIVE,"HOLD_RUNTIME_CUSTODY")
    r=pilot.real.runtime_preflight(archive,stage)
    guard=r.get("host_guard",{})
    need(r.get("status")=="PINNED_RUNTIME_OPTIONS_PASS" and
         r.get("runtime_sha256")==D.SERVER and r.get("archive_sha256")==D.ARCHIVE and
         guard.get("status")=="HOST_JOB_GUARD_PASS" and guard.get("active_processes_after")==0 and
         all(r.get(k)==0 for k in ("model_downloads","model_loads","requests_inference","real_dispatches")),
         "HOLD_RUNTIME_PREFLIGHT")
    host=pilot.hd.discover(stage)
    hardware,volume=pilot.cpu_identity(host,pilot.hd.discover(stage))
    # Binding captured before acquisition, compared again inside unchanged admission.
    binding=D.Binding(MODEL_SHA,MAP_SHA,D.SERVER,hardware,volume)
    need(binding.valid(),"HOLD_HOST_BINDING")
    pre=dict(status="RUNTIME_HOST_PREFLIGHT_PASS",archive_sha256=D.ARCHIVE,
             runtime_sha256=D.SERVER,archive_bytes=archive.stat().st_size,
             runtime_custody="REASSEMBLED_46_EXISTING_GIT_PARTS",
             host_guard=guard["status"],active_processes_after=guard["active_processes_after"],
             binding=vars(binding),real_dispatches=0,model_downloads=0)
    with (stage/"preflight.json").open("x",encoding="utf-8") as f:json.dump(pre,f)
    return {k:v for k,v in pre.items() if k!="binding"}


def trace(stage):
    verify_source()
    pre=json.loads((stage/"preflight.json").read_text(encoding="utf-8"))
    need(pre.get("status")=="RUNTIME_HOST_PREFLIGHT_PASS","HOLD_PREFLIGHT")
    b=D.Binding(**pre["binding"])
    need(b.valid() and b.model_sha256==MODEL_SHA and b.map_sha256==MAP_SHA,"HOLD_EXPECTED_BINDING")
    model=stage/MODEL
    archive=stage/ARCHIVE
    need(model.stat().st_size==MODEL_BYTES and sha(model)==MODEL_SHA,"HOLD_MODEL_FILE")
    need(archive.stat().st_size==27763086 and sha(archive)==D.ARCHIVE,"HOLD_RUNTIME_CUSTODY")
    with Atlas(model,MODEL_SHA,MAP_SHA,project_declared_model=True) as a:
        r=a.receipt()
        need(r.get("declared_type_projection")=="EXACT_MODEL_SAME_HELD_HEADER"
             and r.get("tensor_count")==272 and r.get("macro_count")==63,"HOLD_DECLARED_MODEL_OR_MAP")
        # No authority: original ANN governor/admission remains obligatory.
        print("G121_ATLAS "+json.dumps(r,sort_keys=True),flush=True)
    # Sole authorized dispatch. No retry or fallback even on unknown effect.
    result=D.run_local_cpu(b,archive,model,stage,authorize=True,
                           project_declared_model=True,measure_callback_cost=True,cap_mib=2048)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--stage",required=True,type=Path)
    parser.add_argument("--mode",required=True,choices=("preflight","trace"))
    args=parser.parse_args()
    sys.path.insert(0,str(ANN))
    attempted=False
    try:
        need(platform.system()=="Windows" and platform.machine().lower() in ("amd64","x86_64"),
             "HOLD_WINDOWS_X64")
        if args.mode=="preflight":
            r=preflight(args.stage)
            print("G121_PREFLIGHT "+json.dumps(r,sort_keys=True),flush=True)
            return 0
        # Trace stage has no retry; before dispatch explicit atlas marker. A
        # thrown exception does not invent an observed dispatch/release.
        attempted=True
        r=trace(args.stage)
        print("G121_TRACE "+json.dumps(r,sort_keys=True),flush=True)
        return 0 if (r.get("status") in ("PASS_SCOPED","PASS_SCOPED_PARTIAL")
                     and r.get("real_trace")=="OBSERVED_SCOPED"
                     and r.get("real_dispatches")==1 and r.get("release")=="OWNED_JOB_EXIT"
                     and r.get("cap_bytes")==2147483648
                     and r.get("declared_type_projection")=="EXACT_MODEL_SAME_HELD_HEADER"
                     and r.get("observations",{}).get("callback_body_timing",{}).get("handler_calls",0)>0) else 2
    except Exception as exc:
        reason=str(exc)
        if not re.fullmatch(r"HOLD_[A-Z0-9_]{1,100}",reason): reason=type(exc).__name__
        print("G121_HOLD "+json.dumps(dict(status="HOLD",stage=args.mode,reason=reason,
                    real_trace="UNVERIFIED" if attempted else "NOT_RUN",
                    real_dispatches=None if attempted else 0),sort_keys=True),flush=True)
        return 2


if __name__=="__main__":
    sys.exit(main())
