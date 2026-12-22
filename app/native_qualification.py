"""AR02a Arena-native candidate fixture (development only; never enables Arena).
Use the R2.1 generated executable, not the historical BCE-011-D base binary.
No user workspace, model, install, CI or automatic build. No fallback.
"""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import platform
import statistics
import struct
import subprocess
import sys
import tempfile
import time

import launch


def require(ok, message):
    if not ok:
        raise ValueError(message)


def trusted_exe(path, expected):
    require(launch.core.sha(expected), "independent SHA-256 required")
    require(path is not None, "candidate executable path required")
    path = Path(path).absolute()
    launch.core.safe_dir(path.parent)
    require(path.suffix.lower() == ".exe", "Windows PE candidate required")
    n, actual = launch.core.file_hash(path)
    require(n > 0 and actual == expected, "native candidate identity mismatch")
    with path.open("rb") as f:
        header = f.read(64)
        require(len(header) == 64 and header[:2] == b"MZ", "native candidate missing DOS header")
        offset = struct.unpack_from("<I", header, 60)[0]
        require(64 <= offset <= n-26, "invalid PE offset")
        f.seek(offset)
        pe = f.read(26)
        require(len(pe) == 26 and pe[:4] == bytes((80, 69, 0, 0)) and
                struct.unpack_from("<H", pe, 4)[0] == 0x8664 and
                struct.unpack_from("<H", pe, 24)[0] == 0x20b,
                "expected Windows x64 PE32+ candidate")
    return path


def rows(store):
    return [{k: c[k] for k in ("slot", "id", "body", "active", "source")}
            for c in store.state()["cells"]]


def answer(store, goal, status, expected):
    result = store.query(goal)
    require(result["status"] == status and result["matches"] == expected
            and result["verified"] == (status == "OK"), "fixture answer mismatch")
    if status == "OK":
        require(bool(result["proof"]), "missing verified proof")
    return {k: result[k] for k in ("status", "matches", "verified")}


def fixture(exe=None):
    """Same pinned R2 Store and ownership wrapper as Arena; no product gate bypass."""
    root, Store, _ = launch.verified_sources()
    start = time.perf_counter()
    timing = []
    goal = ["reach", "a", "z"]
    # Reachability uses the approved explicit rule templates, not invented facts.
    expected = [["reach", "a", "z"]]
    result = {}
    engine = "Rust native" if exe else "Python reference"
    with tempfile.TemporaryDirectory(prefix="bce-ar02-private-") as tmp:
        with launch.arena_workspace.session(Path(tmp), protected=(launch.REPO, root)) as data:
            with Store(data, exe) as store:
                require(store.engine == engine, "wrong backend")
                payload = {"source": "AR02 owned synthetic fixture",
                           "facts": [["edge", "a", "b"], ["edge", "b", "z"]],
                           "rules": ["reach-direct", "reach-recursive"]}
                preview = store.preview(payload)
                original = store.open()[0]
                try:
                    store.commit(payload, "0"*64)
                except ValueError:
                    pass
                else:
                    raise ValueError("unapproved import accepted")
                require(store.open()[0] == original and store.state()["total"] == 0,
                        "unapproved import mutated revision")
                rid = store.commit(payload, preview["digest"])
                result["initial_rows"] = rows(store)
                for _ in range(5):
                    t = time.perf_counter()
                    result["query"] = answer(store, goal, "OK", expected)
                    timing.append((time.perf_counter()-t)*1000)
                result["unknown"] = answer(store, ["reach", "a", "absent"], "UNKNOWN", [])
                require(store.open()[0] == rid, "query changed revision")
                cid = next(c["id"] for c in rows(store)
                           if c["body"].get("atom") == ["edge", "b", "z"])
                store.revoke(cid, rid)
                result["revoked"] = answer(store, goal, "UNKNOWN", [])
                restored = store.restore(rid, store.restore_preview(rid)["digest"])
                result["restored"] = answer(store, goal, "OK", expected)
                result["restored_rows"] = rows(store)
                require(result["initial_rows"] == result["restored_rows"], "restore rows differ")
            with Store(data, exe) as reopened:
                require(reopened.engine == engine and reopened.open()[0] == restored,
                        "reopen identity")
                result["reopen"] = answer(reopened, goal, "OK", expected)
    return {"engine": engine, "semantic": result,
            "latency": {"verified_query_ms": timing, "median_ms": statistics.median(timing),
                        "fixture_total_ms": (time.perf_counter()-start)*1000}}


def windows_sample(root_pid):
    """Point-in-time sum of working set/private commit of worker and descendants.
    Sampling can miss short-lived processes; never claim an exact job peak.
    No extra package or administrative privileges required.
    """
    from ctypes import wintypes as W
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    ps = ctypes.WinDLL("psapi", use_last_error=True)

    class Entry(ctypes.Structure):
        _fields_ = [("size", W.DWORD), ("usage", W.DWORD), ("pid", W.DWORD),
                    ("heap", ctypes.c_size_t), ("module", W.DWORD), ("threads", W.DWORD),
                    ("parent", W.DWORD), ("priority", W.LONG), ("flags", W.DWORD),
                    ("exe", W.WCHAR * 260)]

    class Counters(ctypes.Structure):
        _fields_ = [("size", W.DWORD), ("faults", W.DWORD)] + [
            (key, ctypes.c_size_t) for key in ("peak_ws", "ws", "peak_pool_paged",
                "pool_paged", "peak_pool_nonpaged", "pool_nonpaged", "pagefile",
                "peak_pagefile", "private")]

    def api(dll, name, args, restype):
        f = getattr(dll, name); f.argtypes = args; f.restype = restype
        return f

    snapshot = api(k, "CreateToolhelp32Snapshot", [W.DWORD, W.DWORD], W.HANDLE)
    first = api(k, "Process32FirstW", [W.HANDLE, ctypes.POINTER(Entry)], W.BOOL)
    nxt = api(k, "Process32NextW", [W.HANDLE, ctypes.POINTER(Entry)], W.BOOL)
    close = api(k, "CloseHandle", [W.HANDLE], W.BOOL)
    opened = api(k, "OpenProcess", [W.DWORD, W.BOOL, W.DWORD], W.HANDLE)
    memory = api(ps, "GetProcessMemoryInfo",
                 [W.HANDLE, ctypes.POINTER(Counters), W.DWORD], W.BOOL)
    snap = snapshot(2, 0)
    if snap == ctypes.c_void_p(-1).value:
        return None
    parents = {}
    try:
        e = Entry(); e.size = ctypes.sizeof(e)
        if not first(snap, ctypes.byref(e)):
            return None
        while True:
            parents[e.pid] = e.parent
            if not nxt(snap, ctypes.byref(e)):
                break
    finally:
        close(snap)
    if root_pid not in parents:
        return None
    tree = {root_pid}
    while True:
        children = {pid for pid, parent in parents.items() if parent in tree}
        expanded = tree | children
        if expanded == tree:
            break
        tree = expanded
    ws = private = missing = 0
    for pid in tree:
        process = opened(0x410, False, pid)  # QUERY_INFORMATION | VM_READ
        if not process:
            missing += 1
            continue
        try:
            counters = Counters(); counters.size = ctypes.sizeof(counters)
            if memory(process, ctypes.byref(counters), counters.size):
                ws += counters.ws; private += counters.private
            else:
                missing += 1
        finally:
            close(process)
    return {"ws": ws, "private": private, "processes": len(tree), "missing": missing}


def arm(exe=None, digest=None):
    """Fresh process per arm, same fixture; reference and native never mixed."""
    args = [sys.executable, "-B", str(Path(__file__).resolve()), "--reference-only"]
    if exe:
        args = [sys.executable, "-B", str(Path(__file__).resolve()),
                "--native-fixture", "--exe", str(exe), "--sha256", digest]
    with tempfile.TemporaryDirectory(prefix="bce-ar02-measure-") as tmp:
        output = Path(tmp)/"stdout.json"
        errors = Path(tmp)/"stderr.log"
        samples, misses = [], 0
        with output.open("wb") as out, errors.open("wb") as err:
            with subprocess.Popen(args, stdout=out, stderr=err) as proc:
                deadline = time.monotonic()+120
                try:
                    while proc.poll() is None:
                        if time.monotonic() >= deadline:
                            raise ValueError("fixture deadline; no retry")
                        sample = windows_sample(proc.pid)
                        if sample and not sample["missing"]:
                            samples.append(sample)
                        else:
                            misses += 1
                        time.sleep(.02)
                finally:
                    if proc.poll() is None:
                        proc.kill(); proc.wait()
        if proc.returncode != 0:
            # Only the disposable synthetic fixture; preserve the first failing arm.
            with errors.open("rb") as diagnostic:
                diagnostic.seek(max(0, errors.stat().st_size-8192))
                detail = diagnostic.read(8192).decode("utf-8", errors="replace")
            print("AR02_FIXTURE_DIAGNOSTIC " + ("native" if exe else "reference")
                  + " exit=" + str(proc.returncode) + " " + repr(detail), file=sys.stderr)
            raise ValueError("fixture failed; no fallback or retry")
        require(output.stat().st_size <= 1024*1024, "fixture report cap")
        result = json.loads(output.read_text(encoding="utf-8"))
        child_observed = max((s["processes"] for s in samples), default=0) > 1
        status = ("NOT_OBSERVED" if not samples else "SAMPLED_INCOMPLETE"
                  if misses or (exe and not child_observed) else "SAMPLED")
        result["ram"] = {"status": status,
                         "samples": len(samples), "incomplete_samples": misses,
                         "peak_sampled_tree_ws_bytes": max((s["ws"] for s in samples), default=None),
                         "peak_sampled_tree_private_bytes": max((s["private"] for s in samples), default=None),
                         "max_sampled_processes": max((s["processes"] for s in samples), default=None),
                         "definition": "20ms requested interval; observed simultaneous tree sum, lower bound"}
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--reference-only", action="store_true")
    mode.add_argument("--paired", action="store_true")
    mode.add_argument("--native-fixture", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--sha256")
    a = parser.parse_args()
    # Production remains closed regardless of this standalone receipt.
    if a.reference_only:
        require(a.exe is None and a.sha256 is None, "reference-only means no executable")
        result = fixture()
        result["status"] = "REFERENCE_ONLY_NOT_QUALIFIED"
    else:
        require(sys.platform == "win32", "actual native qualification requires Windows")
        exe = trusted_exe(a.exe, a.sha256)
        if a.native_fixture:
            result = fixture(exe)
            result["status"] = "NATIVE_FIXTURE_ONLY_NOT_ADMITTED"
        else:
            reference = arm()
            native = arm(exe, a.sha256)
            require(reference["semantic"] == native["semantic"], "native/reference semantic mismatch")
            trusted_exe(exe, a.sha256)
            result = {"status": "PAIRED_FIXTURE_PASS_NOT_ADMITTED",
                      "sha256": a.sha256, "host": platform.platform(),
                      "reference": reference, "native": native}
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, RuntimeError) as exc:
        print("AR02 HOLD: " + str(exc), file=sys.stderr)
        raise SystemExit(2)
