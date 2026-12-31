"""One streaming request and at most one authenticated cancel. No owner output forwarding."""
import http.client
import json
import os
from pathlib import Path
from queue import Queue
import re
import secrets
import subprocess
import sys
import threading
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g21_cancel_observer as witness
import g21_1r_cleanup as cleanup
from g21_1r_cleanup import candidate, observer, probe, require


def verified(root, source, digest):
    bundle = root/"bundle"
    sys.path.insert(0, str(bundle/"docs/nexus-x10/genesis"))
    import portable_manifest as pm
    pm.safe_chain(root)
    manifest = pm.verify(bundle)
    evidence = json.loads((root/"candidate-evidence.json").read_bytes(), object_pairs_hook=pm.unique)
    require(manifest == probe.bundle_identity(bundle, source, digest) and len(manifest["files"]) == 895
            and candidate.POLICY not in manifest["files"] and evidence["changed_payloads"] == [candidate.GATEWAY]
            and evidence["source"] == source and evidence["manifest_sha256"] == digest
            and evidence["gateway_sha256"] == candidate.CANDIDATE_GATEWAY_SHA
            and evidence["base_zip_sha256"] == probe.ZIP_SHA and evidence["base_source"] == probe.RELEASE_SOURCE)
    model = root/cleanup.MODEL
    pm.safe_chain(model)
    require(model.stat().st_size == 144811072 and probe.sha_file(model) == probe.MODEL_SHA)
    return manifest


def run_owner(root):
    import portable_harness
    import portable_service as service
    service.e.verify_sources()
    require(service.e.Controller.__module__ == "resource_harness_endpoint")
    state = root/"state"
    trace = data = None
    try:
        with observer.watch(service, root/"bundle", state) as trace:
            with witness.observe(service.e, lambda ok: probe.receipt("SIGNAL", ok)) as data:
                return portable_harness.main(["--headless", "--state-parent", str(state),
                                              "--rapid", str(root/cleanup.MODEL)])
    finally:
        if trace is not None:
            probe.receipt("CLEANUP_OBSERVER", cleanup.bounded_trace(trace))
        if data is not None:
            probe.receipt("ORDER", witness.validate(data))


def collect(pipe, records, ready, signal):
    # Anonymous pipe. The private credential locations never reach the Actions log.
    queues = {"BCE_HARNESS_READY":ready, "G211R_SIGNAL":signal}
    try:
        with pipe:
            for index in range(12):
                line = pipe.readline(8193)
                if not line:
                    return
                require(len(line) <= 8192)
                name, _, raw = line.partition(b" ")
                key = name.decode("ascii")
                if key in queues or key in ("BCE_HARNESS_EXIT","G211R_CLEANUP_OBSERVER","G211R_ORDER"):
                    require(key not in records)
                    records[key] = json.loads(raw)
                    if key in queues:
                        queues[key].put(records[key])
            records["invalid"] = True
    except Exception:
        records["invalid"] = True
    finally:
        for key, queue in queues.items():
            if key not in records:
                queue.put(None)


def cancelled_stream(raw):
    require(len(raw) <= probe.LIMIT)
    chunks = []
    for line in raw.splitlines():
        if not line or line.startswith(b":"):
            continue
        require(line.startswith(b"data:") and line[5:].strip() != b"[DONE]")
        chunks.append(json.loads(line[5:]))
    require(len(chunks) >= 2 and chunks[-1] == {"error":dict(
        message="HOLD_CANCELLED", type="bce_hold", code="HOLD_CANCELLED")})
    first = chunks[0]
    require(re.fullmatch("chatcmpl-[a-f0-9]{32}", first["id"]))
    for index, chunk in enumerate(chunks[:-1]):
        require(chunk["id"] == first["id"] and chunk["object"] == "chat.completion.chunk"
                and chunk["model"] == "Rapid" and len(chunk["choices"]) == 1
                and chunk["usage"] is None)
        choice = chunk["choices"][0]
        require(choice["index"] == 0 and choice["finish_reason"] is None)
        delta = choice["delta"]
        if not index:
            require(delta == {"role":"assistant"})
        else:
            require(set(delta) == {"content"} and type(delta["content"]) is str and delta["content"])


def stream(port, token, signal, wire):
    rid = uuid.uuid4().hex
    # Fresh bounded counting task, separate from parity. No prompt or output receipts.
    start = 10 + secrets.randbelow(40)
    body = dict(model="Rapid", messages=[dict(role="user",content=f"Count from {start} through {start+49} in English words.")],
                context_tokens=probe.CONTEXT, threads=probe.THREADS, max_tokens=probe.OUTPUT,
                bce_device="CPU", temperature=0, seed=1, stream=True, stream_options={"include_usage":True})
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=215)
    try:
        wire["stage"] = "authenticated_stream"
        conn.request("POST","/v1/chat/completions",probe.canonical(body),{"Authorization":"Bearer "+token,
                     "Content-Type":"application/json","X-BCE-Request-ID":rid})
        response = conn.getresponse()
        require(response.status == 200 and response.getheader("X-BCE-Request-ID") == rid
                and response.getheader("Content-Type","").split(";")[0] == "text/event-stream")
        wire.update(authenticated_stream=True, stage="native_signal")
        if signal.get(timeout=215) is True:
            wire.update(stage="cancel_http", cancel_requests=1)
            status, reply = probe.http(port,"POST","/v1/bce/cancel",token,{"request_id":rid},timeout=30)
            wire["cancel_http"] = status
            wire["accepted"] = status == 202 and reply == dict(status="STOP_REQUESTED",release="PENDING")
        wire["stage"] = "stream_terminal"
        raw = response.read(probe.LIMIT+1)
        try:
            cancelled_stream(raw)
            wire["cancel_error_without_finish_or_done"] = True
        except (ValueError, KeyError, IndexError, TypeError):
            wire["cancel_error_without_finish_or_done"] = False
    finally:
        conn.close()
    wire["stage"] = "terminal_plan"
    deadline = time.monotonic()+60
    while True:
        row = probe.get_plan(port,token,rid)
        if row["status"] != "EXECUTION_PENDING":
            break
        require(time.monotonic() < deadline)
        time.sleep(.2)  # status reads only, after the stream has closed
    plan = row["plan"]
    require(row["role"] == "Rapid" and row["status"] == "HOLD_PILOT" and row["real_dispatches"] is None
            and row["release"] == plan["release"] == "OWNED_JOB_EXIT" and plan["native_completion_attempts"] == 1
            and plan["cap_bytes"] == probe.JOB_CAP and plan["context"] == probe.CONTEXT
            and plan["threads"] == probe.THREADS and plan["model_sha256"] == probe.MODEL_SHA
            and plan["map_sha256"] == probe.MAP_SHA and plan["runtime_archive_sha256"] == probe.ARCHIVE_SHA
            and plan["runtime_sha256"] == probe.SERVER_SHA)
    wire.update(terminal_plan=True, stage="NONE")


def run_parent(root, source, digest):
    import portable_service as service
    bundle, state = root/"bundle", root/"state"
    ready, signal, records = Queue(), Queue(), {}
    api = owner = control = None
    stopped = False
    wire = dict(stage="owner_start", authenticated_stream=False, cancel_requests=0, cancel_http=None,
                accepted=False, cancel_error_without_finish_or_done=False, terminal_plan=False)
    command = [str(bundle/"runtime/python.exe"), "-I","-B","-S",str(Path(__file__).resolve()),
               str(root),source,digest,"owner"]
    child = subprocess.Popen(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    reader = threading.Thread(target=collect, args=(child.stdout,records,ready,signal), daemon=True)
    reader.start()
    try:
        row = ready.get(timeout=90)
        wire["stage"] = "credentials"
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
        stream(port,token,signal,wire)
    except Exception:
        pass  # no second dispatch, cancel or attempt
    finally:
        if control is not None and child.poll() is None:
            try:
                status, reply = service.call(port,control,"POST","/v1/bce/shutdown",{"session_id":sid})
                stopped = status == 202 and reply == dict(status="STOP_REQUESTED",release="PENDING",session_id=sid)
            except Exception:
                pass
    probe.receipt("CANCEL_WIRE",wire)
    rc = child.wait(timeout=90)
    reader.join(5)
    result = records.get("BCE_HARNESS_EXIT",{})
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
    if fault == "NONE":
        fault = next((name for name, ok in (
            ("pipe",valid), ("loopback",wire["authenticated_stream"]), ("cancel_http",wire["accepted"]),
            ("stream_error",wire["cancel_error_without_finish_or_done"]), ("plan",wire["terminal_plan"]),
            ("cancel",cancelled), ("release",released), ("shutdown",stopped),
            (first if first != "NONE" else "cleanup",clean)) if not ok), "NONE")
    probe.receipt("CANCEL_EXIT",dict(**checks,first_failure=fault,cleanup_first_failure=first,
        native_cancel_confirmed=cancelled, release_confirmed=released, shutdown_accepted=stopped,
        owner_exit=rc, owner_cleanup=result.get("cleanup") if result.get("cleanup") in ("PASS","HOLD_RESIDUAL")
        else "UNKNOWN", cleanup_pass=clean))
    return fault == "NONE"


def main():
    root = Path(sys.argv[1])
    source, digest, mode = sys.argv[2:]
    env = os.environ
    require(os.name == "nt" and sys.version_info[:2] == (3,12) and env["GITHUB_RUN_ATTEMPT"] == "1"
            and env["GITHUB_REPOSITORY"] == "AcoBenny/BCE-Studio"
            and env["GITHUB_REF"] == "refs/heads/the-impossible-dreams-about-me"
            and re.fullmatch(r"[1-9][0-9]{0,19}",env["GITHUB_RUN_ID"])
            and root == Path(env["RUNNER_TEMP"])/("G211R-cancel-"+env["GITHUB_RUN_ID"])
            and mode in ("parent","owner"))
    manifest = verified(root,source,digest)
    if mode == "owner":
        return run_owner(root)
    (root/"state").mkdir()
    owned = cleanup.temporary_inventory(root,manifest)
    evidence_sha = probe.sha_file(root/"candidate-evidence.json")
    print("G211R_CANCEL_IDENTITY=PASS",flush=True)
    if not run_parent(root,source,digest):
        print("G211R_DISPOSAL=WITHHELD",flush=True)
        return 2
    require(verified(root,source,digest) == manifest and probe.sha_file(root/"base.zip") == probe.ZIP_SHA
            and probe.sha_file(root/"candidate-evidence.json") == evidence_sha)
    cleanup.dispose(root,manifest,owned)
    require(not root.exists())
    print("G211R_DISPOSAL=PASS",flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        print("G211R_CANCEL=HOLD_UNCONFIRMED",flush=True)
        raise SystemExit(2)
