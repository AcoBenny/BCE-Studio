"""One real cold turn to exercise cleanup. No client suite, streaming or cancellation."""
import json
import os
from pathlib import Path
from queue import Queue
import subprocess
import sys
import threading
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g21_1r_cleanup_observer as observer
import g21_1r_probe as probe

MODEL = "SmolLM2-135M-Instruct-Q8_0.gguf"
OPS = ["session.acl"]
for credential in ("api", "owner"):
    OPS.extend(credential+"."+op for op in ("parent_acl", "acl", "identity", "unlink", "remove"))
for directory in ("work", "policy", "workspace"):
    OPS.extend((directory+".chain", directory+".rmdir"))
OPS.append("session.rmdir")
FAILURES = {"MISMATCH", "NOT_EMPTY", "ACCESS_DENIED", "NOT_FOUND", "OS_ERROR", "CHECK_FAILED"}


def require(ok):
    if not ok:
        raise ValueError("HOLD_CLEANUP_CONTRACT")


def verified(root, source):
    bundle = root/"bundle"
    sys.path.insert(0, str(bundle/"docs/nexus-x10/genesis"))
    import portable_manifest as pm
    pm.safe_chain(root)
    evidence = json.loads((root/"candidate-evidence.json").read_bytes(), object_pairs_hook=pm.unique)
    require(evidence["source"] == source and evidence["changed_payloads"] == [probe.CANDIDATE_GATEWAY]
            and evidence["base_zip_sha256"] == probe.ZIP_SHA and evidence["base_source"] == probe.RELEASE_SOURCE)
    manifest = probe.bundle_identity(bundle, source, evidence["manifest_sha256"])
    require(pm.verify(bundle) == manifest and len(manifest["files"]) == 895)
    model = root/MODEL
    pm.safe_chain(model)
    require(model.stat().st_size == 144811072 and probe.sha_file(model) == probe.MODEL_SHA)
    return manifest


def run_owner(root):
    import portable_harness
    import portable_service
    state = root/"state"
    portable_service.e.verify_sources()
    argv = ["--headless", "--state-parent", str(state), "--rapid", str(root/MODEL)]
    data = None
    try:
        with observer.watch(portable_service, root/"bundle", state) as data:
            return portable_harness.main(argv)
    finally:
        if data is not None:
            probe.receipt("CLEANUP_OBSERVER", data)


def bounded_trace(data):
    # Allow only the observer schema across the process/log boundary.
    require(type(data) is dict and set(data) <= {
        "calls", "errors", "cleanup", "operations", "credentials", "directories"})
    require(all(type(data.get(k)) is int and 0 <= data[k] <= 65535 for k in ("calls", "errors")))
    require(type(data.get("cleanup")) is bool or data.get("cleanup") in ("UNOBSERVED", "UNCONFIRMED"))
    require(all(k in OPS and v in FAILURES | {"MATCH","RETURNED","ENTERED"}
                for k,v in data["operations"].items()))
    require(all(k in ("api","owner") and v in ("ABSENT","PRESENT","UNKNOWN")
                for k,v in data.get("credentials",{}).items()))
    for name,row in data.get("directories",{}).items():
        require(name in ("session","workspace","work","policy")
                and row["state"] in ("ABSENT","PRESENT","UNKNOWN","TRUNCATED"))
        require(all(k in ("lock","report","other") and type(v) is int and 0 <= v <= observer.LIMIT
                    for k,v in row.items() if k != "state"))
    return data


def observation(data):
    # Evaluate nested failures before their enclosing remove() and parent rmdir() failures.
    ops = data.get("operations", {})
    failure = next((name for name in OPS if ops.get(name) in FAILURES), None)
    if data.get("calls") != 1 or data.get("errors") != 0:
        return "UNCONFIRMED", False
    if failure:
        return failure, False
    expected = {name: "MATCH" if name.endswith(".identity") else "RETURNED" for name in OPS}
    clean = (data.get("cleanup") is True and ops == expected
             and data.get("credentials") == {"api":"ABSENT", "owner":"ABSENT"}
             and data.get("directories") == {k:{"state":"ABSENT"} for k in ("session","workspace","work","policy")})
    return ("NONE" if clean else "UNCONFIRMED"), clean


def turn(port, token):
    rid = uuid.uuid4().hex
    body = dict(model="Rapid", messages=[dict(role="user", content=probe.PROMPT)],
                context_tokens=probe.CONTEXT, threads=probe.THREADS, max_tokens=probe.OUTPUT,
                bce_device="CPU", temperature=0, seed=1, stream=False)
    status, _ = probe.http(port, "POST", "/v1/chat/completions", token, body,
                           extra={"X-BCE-Request-ID":rid})
    require(status == 200)
    receipt = probe.get_plan(port, token, rid)
    plan = receipt["plan"]
    require(receipt["status"] == "PILOT_COMPLETION_RELEASE_PASS" and receipt["role"] == "Rapid"
            and receipt["real_dispatches"] == plan["native_completion_attempts"] == 1
            and receipt["release"] == plan["release"] == "OWNED_JOB_EXIT"
            and plan["native_worker_released"] is True and plan["cap_bytes"] == probe.JOB_CAP
            and plan["context"] == probe.CONTEXT and plan["threads"] == probe.THREADS
            and plan["model_sha256"] == probe.MODEL_SHA and plan["map_sha256"] == probe.MAP_SHA
            and plan["runtime_archive_sha256"] == probe.ARCHIVE_SHA and plan["runtime_sha256"] == probe.SERVER_SHA)


def collect(pipe, records, ready):
    try:
        read_records(pipe, records, ready)
    except Exception:
        records["invalid"] = True


def read_records(pipe, records, ready):
    # Keep the private ready record inside the parent. Never forward child stdout.
    with pipe:
        for index in range(12):
            line = pipe.readline(8193)
            if not line:
                break
            if len(line) > 8192:
                records["invalid"] = True
                return
            prefix, _, raw = line.partition(b" ")
            if prefix in (b"BCE_HARNESS_READY", b"BCE_HARNESS_EXIT", b"G211R_CLEANUP_OBSERVER"):
                key = prefix.decode("ascii")
                if key in records:
                    records["duplicate"] = True
                    return
                records[key] = json.loads(raw)
                if key == "BCE_HARNESS_READY":
                    ready.put(records[key])


def run_parent(root, source):
    import portable_service as service
    bundle, state = root/"bundle", root/"state"
    state.mkdir()
    records, ready = {}, Queue()
    cred = ownerfile = control = None
    completed = stopped = False
    command = [str(bundle/"runtime/python.exe"), "-I", "-B", "-S", str(Path(__file__).resolve()),
               str(root), source, "owner"]
    child = subprocess.Popen(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    reader = threading.Thread(target=collect, args=(child.stdout, records, ready), daemon=True)
    reader.start()
    try:
        row = ready.get(timeout=90)
        api, owner = Path(row["session_file"]), Path(row["owner_file"])
        require(api.parent.parent == state and owner.parent == api.parent)
        service.exact_session_path(api, "API")
        service.exact_session_path(owner, "OWNER")
        cred, ownerfile = api, owner
        acl = service.WindowsACL()
        port, control, sid = service.read_credential(acl, owner, "OWNER")
        api_port, token, api_sid = service.read_credential(acl, api, "API")
        require(port == api_port and sid == api_sid and token != control
                and row["base_url"] == f"http://127.0.0.1:{port}/v1")
        turn(port, token)
        completed = True
    except Exception:
        pass  # Still request original owner shutdown if bound. Never retry a turn.
    finally:
        if control is not None and child.poll() is None:
            try:
                status, reply = service.call(port, control, "POST", "/v1/bce/shutdown", {"session_id":sid})
                stopped = status == 202 and reply == dict(status="STOP_REQUESTED", release="PENDING", session_id=sid)
            except Exception:
                pass
    rc = child.wait(timeout=60)
    reader.join(5)
    result = records.get("BCE_HARNESS_EXIT", {})
    owner_ok = result.get("cleanup") == "PASS"
    checks = probe.owner_checks(result.get("cleanup"), bundle, state, cred, ownerfile)
    try:
        trace = bounded_trace(records.get("G211R_CLEANUP_OBSERVER"))
    except Exception:
        trace = {}
    first, observed_clean = observation(trace)
    released = result.get("release") == "OWNED_JOB_EXIT"
    passed = (completed and stopped and released and owner_ok and checks["cleanup_confirmed"]
              and observed_clean and rc == 0 and result.get("status") == "PASS"
              and not reader.is_alive() and not records.get("duplicate") and not records.get("invalid"))
    probe.receipt("CLEANUP_OBSERVER", trace)
    probe.receipt("CLEANUP_EXIT", dict(**checks, first_failure=first, owner_exit=rc,
                  owner_cleanup=result.get("cleanup") if result.get("cleanup") in ("PASS","HOLD_RESIDUAL") else "UNKNOWN",
                  turn_confirmed=completed, shutdown_accepted=stopped, release_confirmed=released,
                  decision="CLEANUP_PASS_CURRENT_ONLY" if passed else "HOLD"))
    return passed


def dispose(root, manifest):
    # Only after all original guards and both absence checks. Never descend into state.
    (root/"state").rmdir()
    bundle = root/"bundle"
    dirs = set()
    for name in manifest["files"]:
        path = bundle/name
        path.unlink()
        for parent in path.parents:
            if parent == bundle:
                break
            dirs.add(parent)
    for folder in sorted(dirs, key=lambda x:len(x.parts), reverse=True):
        folder.rmdir()
    (bundle/"manifest.json").unlink()
    bundle.rmdir()
    for name in (MODEL, "candidate-evidence.json", "base.zip"):
        (root/name).unlink()
    root.rmdir()


def main():
    root = Path(sys.argv[1])
    source, mode = sys.argv[2:]
    require(os.name == "nt" and root == Path(os.environ["RUNNER_TEMP"])/("G211R-cleanup-"+os.environ["GITHUB_RUN_ID"])
            and os.environ["GITHUB_RUN_ATTEMPT"] == "1" and mode in ("parent","owner"))
    manifest = verified(root, source)
    if mode == "owner":
        return run_owner(root)
    if not run_parent(root, source):
        print("G211R_DISPOSAL=WITHHELD")
        return 2
    require(verified(root, source) == manifest and probe.sha_file(root/"base.zip") == probe.ZIP_SHA)
    dispose(root, manifest)
    print("G211R_DISPOSAL=PASS")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        print("G211R_CLEANUP=HOLD_UNCONFIRMED", flush=True)
        raise SystemExit(2)
