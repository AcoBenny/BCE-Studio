"""One streaming request and at most one authenticated cancel. No owner output forwarding."""
import json
import os
from pathlib import Path
from queue import Queue
import re
import subprocess
import sys
import threading

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g21_cpu_delivery as delivery
import g21_cpu_session as cpu
import g21_stream_candidate as builder
import g21_setup_observer as setup_observer
from g21_cancel import stream, witness
import g21_1r_cleanup as cleanup
from g21_1r_cleanup import candidate, observer, probe, require


def verified(root, source, digest):
    bundle = root/"bundle"
    sys.path.insert(0, str(bundle/"docs/nexus-x10/genesis"))
    import portable_manifest as pm
    pm.safe_chain(root)
    manifest = builder.identity(bundle,source,digest)
    evidence = json.loads((root/"candidate-evidence.json").read_bytes(), object_pairs_hook=pm.unique)
    require(evidence == builder.evidence(source,digest))
    import portable_service as service
    import g21_stream_policy as sp
    require(all(Path(mod.__file__).resolve() == (bundle/path).resolve() for mod,path in
                ((service.e,candidate.GATEWAY),(sp.ps,candidate.POLICY),(sp,builder.STREAM))))
    require(service.e.Controller.__module__ == "g21_stream_policy"
            and service.e.Controller.__base__.__module__ == "resource_harness_endpoint"
            and service.e.Controller.__base__.__base__ is sp.ps.product.Controller)
    service.e.verify_sources()
    model = root/cleanup.MODEL
    pm.safe_chain(model)
    require(model.stat().st_size == 144811072 and probe.sha_file(model) == probe.MODEL_SHA)
    return manifest


def run_owner(root):
    import portable_harness
    import portable_service as service
    import g21_stream_policy as sp
    state = root/"state"
    trace = data = diagnostic = None
    try:
        with observer.watch(service, root/"bundle", state) as trace:
            with witness.observe(service.e, lambda ok: probe.receipt("SIGNAL", ok)) as data:
                with setup_observer.watch(service,sp.ps,state) as diagnostic:
                    return portable_harness.main(["--headless", "--state-parent", str(state),
                                                  "--rapid", str(root/cleanup.MODEL)])
    finally:
        if trace is not None:
            probe.receipt("CLEANUP_OBSERVER", cleanup.bounded_trace(trace))
        if data is not None:
            probe.receipt("ORDER", witness.validate(data))
        if diagnostic is not None:
            try:
                payload = diagnostic.receipt()
            except Exception:
                payload = None
            probe.receipt("SETUP_DIAGNOSTIC", payload)


def collect(pipe, records, ready, signal, final):
    from portable_manifest import unique
    # Anonymous pipe. The private credential locations never reach the Actions log.
    queues = {"BCE_HARNESS_READY":ready, "G211R_SIGNAL":signal, "G211R_STORE_FINAL":final}
    try:
        with pipe:
            for index in range(16):
                line = pipe.readline(8193)
                if not line:
                    return
                require(len(line) <= 8192)
                name, _, raw = line.partition(b" ")
                key = name.decode("ascii")
                if key in queues or key in ("BCE_HARNESS_EXIT","G211R_CLEANUP_OBSERVER","G211R_ORDER","G211R_STORE_SETUP",
                                              "G211R_SETUP_DIAGNOSTIC"):
                    require(key not in records)
                    records[key] = json.loads(raw,object_pairs_hook=unique)
                    if key in queues:
                        queues[key].put(records[key])
                else:
                    records["invalid"] = True
            records["invalid"] = True
    except Exception:
        records["invalid"] = True
    finally:
        for key, queue in queues.items():
            if key not in records:
                queue.put(None)


def exclusive_read(acl, path):
    import ctypes
    handle = acl.create(str(path), 0x80000000, 0, None, 3, 0x80, None)
    require(handle not in (None, 0, ctypes.c_void_p(-1).value))
    require(acl.close(handle))


def retention(store, final):
    import g21_stream_policy as sp
    require(type(final) is dict and set(final) == {"mode","seal","stage","closed","lookup"}
            and final["stage"] == "finalized" and final["closed"] is True and final["lookup"] is True
            and final["mode"] in (sp.LOCK_ONLY,sp.REPORT) and sp.ps.product.h.digest(final["seal"]))
    mode = final["mode"]
    snap = sp.snapshot(store,mode)
    require(store.seal((mode,snap)) == final["seal"])
    for name in store.inventory(1 if mode == sp.LOCK_ONLY else 2):
        exclusive_read(store.acl, store.path/name)
    require(sp.snapshot(store,mode) == snap)
    return mode,snap


def bound_pipe(records):
    # The signal is sent before cancel, finalization before shutdown and cleanup.
    return list(records) == ["G211R_STORE_SETUP","BCE_HARNESS_READY","G211R_SIGNAL",
                             "G211R_STORE_FINAL","BCE_HARNESS_EXIT","G211R_CLEANUP_OBSERVER",
                             "G211R_ORDER"] and records["G211R_STORE_SETUP"] == "configured"


def setup_evidence(records):
    # Keep the original cancellation/cleanup receipt sequence independently checkable.
    require(records and next(reversed(records)) == "G211R_SETUP_DIAGNOSTIC")
    row = setup_observer.bounded(records.pop("G211R_SETUP_DIAGNOSTIC"), records["G211R_STORE_SETUP"])
    early = row["startup"]
    require((early is None) == ("BCE_HARNESS_READY" in records))
    if early is not None:
        require(list(records) == ["G211R_STORE_SETUP","BCE_HARNESS_EXIT","G211R_CLEANUP_OBSERVER","G211R_ORDER"])
        order = witness.validate(records["G211R_ORDER"])
        require(not order["events"] and order["attempts"] == order["signal_count"] == 0
                and order["status"] == order["effect"] == "UNOBSERVED"
                and order["real_dispatches"] is None and not order["task_bound"] and not order["owned_exit"])
        require(records["BCE_HARNESS_EXIT"]["cleanup"] in ("PASS","HOLD_RESIDUAL")
                and records["BCE_HARNESS_EXIT"]["release"] == "NOT_STARTED"
                and records["BCE_HARNESS_EXIT"]["status"] == "HOLD")
        require((early["cleanup"] == "RETURNED_TRUE") == (records["BCE_HARNESS_EXIT"]["cleanup"] == "PASS"))
    return row


def run_parent(root, source, digest):
    import g21_stream_policy as sp
    import portable_service as service
    bundle, state = root/"bundle", root/"state"
    ready, signal, final, records = Queue(), Queue(), Queue(), {}
    store = snap = mode = None
    retained = dict(ssd_volume=False, opened_empty=False, lookup=False, handle_closed=False,
                    before_shutdown=False, after_exit=False, mode="UNCONFIRMED")
    phase = "owner_start"
    session = None
    api = owner = control = None
    stopped = False
    wire = dict(stage="owner_start", authenticated_stream=False, cancel_requests=0, cancel_http=None,
                accepted=False, cancel_error_without_finish_or_done=False, terminal_plan=False)
    command = [str(bundle/"runtime/python.exe"), "-I","-B","-S",str(Path(__file__).resolve()),
               str(root),source,digest,"owner"]
    child = subprocess.Popen(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    reader = threading.Thread(target=collect, args=(child.stdout,records,ready,signal,final), daemon=True)
    reader.start()
    try:
        row = ready.get(timeout=90)
        require(row and records["G211R_STORE_SETUP"] == "configured")
        retained["ssd_volume"] = True
        phase = wire["stage"] = "credentials"
        cred, ownerfile = Path(row["session_file"]), Path(row["owner_file"])
        require(cred.parent.parent == state and ownerfile.parent == cred.parent)
        service.exact_session_path(cred,"API")
        service.exact_session_path(ownerfile,"OWNER")
        api, owner = cred, ownerfile
        acl = service.WindowsACL()
        port, control, sid = service.read_credential(acl,owner,"OWNER")
        api_port, token, api_sid = service.read_credential(acl,api,"API")
        require(port == api_port and sid == api_sid and token != control
                and row["base_url"] == f"http://127.0.0.1:{port}/v1")
        phase = "open_empty"
        store = sp.ps.Store(cred.parent/"workspace")
        retained["opened_empty"] = True
        phase = "session_checks"
        session = cpu.preflight(probe.http, port, token, control, store)
        if not cpu.matched(session):
            phase = "session_" + session["first_failure"]
            raise ValueError("HOLD_SESSION_CHECKS")
        try:
            stream(port,token,signal,wire)
        except Exception:
            pass  # Preserve wire failure and still check custody if completion won.
        phase = "final_receipt"
        receipt = final.get(timeout=90)
        if type(receipt) is dict and receipt.get("stage") in sp.STAGES:
            phase = receipt["stage"]
        if phase == "finalized":
            phase = "independent_read"
        mode,snap = retention(store,receipt)
        retained.update(mode=mode, lookup=True, handle_closed=True, before_shutdown=True)
        phase = "NONE"
    except Exception:
        pass  # no second dispatch, cancel or attempt
    finally:
        if control is not None and child.poll() is None:
            try:
                status, reply = service.call(port,control,"POST","/v1/bce/shutdown",{"session_id":sid})
                stopped = status == 202 and reply == dict(status="STOP_REQUESTED",release="PENDING",session_id=sid)
            except Exception:
                pass
    probe.receipt("CPU_SESSION", session if session is not None else "NOT_RUN")
    probe.receipt("CANCEL_WIRE",wire)
    rc = child.wait(timeout=90)
    reader.join(5)
    diagnosis = None
    try:
        require(not reader.is_alive() and not records.get("invalid"))
        diagnosis = setup_evidence(records)
        probe.receipt("SETUP_DIAGNOSTIC",diagnosis)
        if diagnosis["first_failure"] != "NONE":
            phase = diagnosis["first_failure"]
    except Exception:
        phase = "setup_unconfirmed"
    if snap is not None:
        try:
            retained["after_exit"] = sp.snapshot(store,mode) == snap
        except Exception:
            pass
    result = records.get("BCE_HARNESS_EXIT",{})
    if diagnosis is not None:
        probe.receipt("REFUSAL_SCOPE", cpu.startup_scope(
            diagnosis, records.get("G211R_ORDER"), rc, result))
    checks = probe.owner_checks(result.get("cleanup"),bundle,state,api,owner)
    try:
        trace = cleanup.bounded_trace(records.get("G211R_CLEANUP_OBSERVER"))
    except Exception:
        trace = {}
    first, clean = cleanup.observation(trace)
    probe.receipt("CLEANUP_OBSERVER",trace)
    valid = not reader.is_alive() and not records.get("invalid")
    try:
        data = witness.validate(records["G211R_ORDER"])
        fault, released = witness.assess(data)
        probe.receipt("NATIVE_ORDER", data)
    except Exception:
        fault, released = "unconfirmed", False
    released = released and valid and result.get("release") == "OWNED_JOB_EXIT"
    cancelled = (valid and fault == "NONE" and records.get("G211R_SIGNAL") is True
                 and wire["accepted"] and wire["cancel_requests"] == 1
                 and wire["cancel_error_without_finish_or_done"] and wire["terminal_plan"])
    clean = (valid and clean and checks["cleanup_confirmed"] and rc == 0 and result.get("status") == "PASS")
    if phase != "NONE":
        fault = phase
    elif fault == "NONE":
        fault = next((name for name, ok in (
            ("pipe",valid and bound_pipe(records)), ("loopback",wire["authenticated_stream"]), ("cancel_http",wire["accepted"]),
            ("stream_error",wire["cancel_error_without_finish_or_done"]), ("plan",wire["terminal_plan"]),
            ("cancel",cancelled), ("release",released), ("lock_only",mode == sp.LOCK_ONLY),
            ("shutdown",stopped), ("after_exit",retained["after_exit"]),
            (first if first != "NONE" else "cleanup",clean)) if not ok), "NONE")
    retained["pipe_consistent"] = diagnosis is not None and valid and bound_pipe(records)
    probe.receipt("RETENTION",retained)
    probe.receipt("CANCEL_EXIT",dict(**checks,first_failure=fault,cleanup_first_failure=first,
        native_cancel_confirmed=cancelled, release_confirmed=released, shutdown_accepted=stopped,
        owner_exit=rc, owner_cleanup=result.get("cleanup") if result.get("cleanup") in ("PASS","HOLD_RESIDUAL")
        else "UNKNOWN", cleanup_pass=clean))
    disposition = cpu.recovery(
        released=released, stopped=stopped, clean=clean, fault=fault,
        retained=(mode == sp.LOCK_ONLY and snap is not None and all(retained[k] is True for k in (
            "ssd_volume", "opened_empty", "lookup", "handle_closed",
            "before_shutdown", "after_exit", "pipe_consistent"))))
    probe.receipt("RECOVERY", disposition)
    if fault == "NONE" and cpu.matched(session) and disposition == "REVALIDATE":
        return store, mode, snap


def main():
    root = Path(sys.argv[1])
    source, digest, mode = sys.argv[2:]
    env = os.environ
    require(os.name == "nt" and sys.version_info[:2] == (3,12) and env["GITHUB_RUN_ATTEMPT"] == "1"
            and env["GITHUB_REPOSITORY"] == "AcoBenny/BCE-Studio"
            and env["GITHUB_REF"] == "refs/heads/the-impossible-dreams-about-me"
            and re.fullmatch(r"[1-9][0-9]{0,19}",env["GITHUB_RUN_ID"])
            and root == Path(env["RUNNER_TEMP"])/("G211R-policy-"+env["GITHUB_RUN_ID"])
            and mode in ("parent","owner"))
    require(source == delivery.SOURCE and digest == delivery.MANIFEST)
    if mode == "parent":
        # Trusted external interpreter, before importing or launching anything in the bundle.
        probe.receipt("EXTERNAL_INVENTORY", delivery.verify(root/"bundle", source, digest))
    manifest = verified(root,source,digest)
    if mode == "owner":
        return run_owner(root)
    (root/"state").mkdir()
    owned = cleanup.temporary_inventory(root,manifest)
    evidence_sha = probe.sha_file(root/"candidate-evidence.json")
    print("G211R_INTEGRATED_IDENTITY=PASS",flush=True)
    retained = run_parent(root,source,digest)
    if retained is None:
        print("G211R_DISPOSAL=WITHHELD",flush=True)
        return 2
    print("G211R_STAGE=revalidate_before_disposal",flush=True)
    require(verified(root,source,digest) == manifest and probe.sha_file(root/"base.zip") == probe.ZIP_SHA
            and probe.sha_file(root/"candidate-evidence.json") == evidence_sha)
    import g21_stream_policy as sp
    store,mode,snap = retained
    require(sp.snapshot(store,mode) == snap)
    print("G211R_STAGE=dispose_owned_inventory",flush=True)
    cleanup.dispose(root,manifest,owned)
    require(not root.exists())
    print("G211R_DISPOSAL=PASS",flush=True)
    print("G211R_STAGE=retention_after_disposal",flush=True)
    require(sp.snapshot(store,mode) == snap)
    print("G211R_POLICY_RETENTION=PASS_JOB_SCOPED",flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        print("G211R_INTEGRATED=HOLD_UNCONFIRMED",flush=True)
        raise SystemExit(2)
