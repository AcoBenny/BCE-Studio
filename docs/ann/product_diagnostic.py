"""One authorized comparison, two independent Jobs. No prompt or output in the export."""
import json
import re
import time
import uuid
import alpha_pilot as pilot
from product_settings import safe_chain

SAFE_EXIT=("NOT_STARTED","OWNED_JOB_EXIT","OWNED_PROCESS_EXIT_UNASSIGNED")


def snapshot():
    try:
        rows=pilot.hd.nvidia_metadata()
        if rows and len(rows)==1:
            return rows[0]["vram_free"]
    except (OSError,ValueError,KeyError):
        pass
    return None


def compare(config,role,vulkan,context,threads,cancel,notify,report):
    identity=None
    for device,archive in (("CPU",config["archive"]),("VULKAN",vulkan)):
        if cancel.is_set():break
        run=dict(device=device,turns=[],release="HOLD_RELEASE_UNCONFIRMED",
                 vram_free_before_bytes=snapshot())
        report["runs"].append(run)
        req=pilot.CompletionRequest("Count from one to twenty in words.",role,32,None,True,
                                    context,threads,gpu=device=="VULKAN")
        def emit(piece):
            nonlocal first
            if piece and first is None:first=time.perf_counter()
        def phase(value):
            notify(device,kind,value)
        engine=pilot._engine(archive,config["models"][role],config["work"],persistent=True,
            request=req,authorize=True,emit=emit,phase=phase,cancel=cancel,expected_model=identity)
        suspended=False
        try:
            for kind in ("COLD","WARM"):
                first=None
                start=time.perf_counter()
                suspended=False
                try:
                    r=next(engine) if kind=="COLD" else engine.send((req,cancel,emit,phase,None))
                except StopIteration as end:
                    result=end.value
                    reason=result.get("reason","")
                    run["hold"]=reason if re.fullmatch("HOLD_[A-Z0-9_]+",reason) else "HOLD_ENGINE"
                    run["release"]=result["release"]
                    run["inference"]=result["neural_inference"]
                    break
                suspended=True
                if r["load_kind"]!=kind or r["status"]!="SESSION_COMPLETION_RESIDENT":
                    raise ValueError("HOLD_SESSION")
                identity=r["model_sha256"]
                diag=r["diagnostics"]
                budget=diag["budget"]
                proof=diag.get("offload",{})
                if device=="VULKAN" and not proof.get("layers"):raise ValueError("HOLD_OFFLOAD")
                run["turns"].append(dict(kind=kind,load_ms=r["load_ms"],turn_ms=r["turn_ms"],
                    ttft_ms=None if first is None else round((first-start)*1000,2),
                    tokens=r["completion"]["tokens_predicted"],wall_us=r["wall_us"],
                    tokens_per_second=round(r["completion"]["tokens_predicted"]*1e6/r["wall_us"],3),
                    job_bytes={k:v for k,v in r["memory"].items() if k.endswith("_bytes")},
                    vram_free_observed_bytes=diag.get("gpu_free_os_bytes") if req.gpu else snapshot(),
                    backend_layers=proof.get("layers",0),backend_model_mib=proof.get("model_buffer_mib"),
                    estimated_kv_bytes=budget["estimated_kv_bytes"],estimated_layout=budget["layout"]))
                if cancel.is_set():break
        finally:
            if suspended:
                try:next(engine)
                except StopIteration as end:run["release"]=end.value["release"]
            run["vram_free_after_bytes"]=snapshot()
        if run["release"] not in SAFE_EXIT or run.get("inference")=="HOLD_UNKNOWN_EFFECT":break
    return len(report["runs"])==2 and all(r["release"]=="OWNED_JOB_EXIT" and len(r["turns"])==2
        and all(t["ttft_ms"] is not None for t in r["turns"]) for r in report["runs"])


def execute(c,role,context,threads):
    report=dict(schema="BCE-ANN-ALPHA24-1",context_tokens=context,threads=threads,runs=[],
                ttft_scope="TURN_START_TO_FIRST_NONEMPTY_SSE_TEXT",rate_scope="COMPLETION_WALL",
                vram_scope="OS_FREE_SNAPSHOTS",status="HOLD_DIAGNOSTIC")
    def notify(device,kind,phase):
        with c.lock:c.task.update(device=device,phase=phase,load_kind=kind)
    path=None
    try:
        ok=compare(c.config,role,c.vulkan,context,threads,c.cancel,notify,report)
        report["status"]="CANCELLED" if c.cancel.is_set() else "DIAGNOSTIC_COMPLETE" if ok else "DIAGNOSTIC_PARTIAL"
    except Exception:
        pass  # No exception text or paths in the shareable report.
    try:
        folder=c.config["work"]/("diagnostic-"+uuid.uuid4().hex)
        safe_chain(folder)
        folder.mkdir()
        target=folder/"REPORT_SHARE.json"
        with target.open("x",encoding="utf-8") as out:
            json.dump(report,out,indent=2,allow_nan=False)
        path=str(target)
    except (OSError,ValueError,TypeError):
        report["status"]="HOLD_REPORT_WRITE"
    with c.lock:
        c.quarantined |= any(r["release"] not in SAFE_EXIT for r in report["runs"])
        c.task.update(status=report["status"],report=report,report_path=path,phase="FINISHED",
                      release="HOLD_RELEASE_UNCONFIRMED" if c.quarantined else "IDLE")
