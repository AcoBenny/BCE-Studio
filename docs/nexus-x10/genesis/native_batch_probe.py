"""G08: read-only R2.1 ABI economics on a disposable, exact symbolic fixture.
Existing bounded worker/session, proof verifier and Python Reference only.
No Rust build, new dispatch policy, G05 cache, models or product admission.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "app"))
import launch
import native_runtime
from native_qualification import windows_sample

EXE_SHA = "af0bb3dceecf854b8abff99b116b60426599608e66f52e4cddb3b8db0bc7cca4"
EXE_BYTES = 2872832
MODES = ("native_single", "native_grouped", "native_batch",
         "reference_single", "reference_grouped")
SIZES = (1, 12)
ROUNDS = 3
BUDGET = 20000

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")

def sources():
    launch.verified_sources()
    from adapter_r2 import NativeRuntime, S, B, check_snapshot
    return NativeRuntime, S, B, check_snapshot

def fixture_data():
    facts = []
    for i in range(6):
        facts.extend([["edge", f"a{i}", f"b{i}"], ["edge", f"b{i}", f"z{i}"],
                      ["voltage", f"c{i}", str(30 + 5*i)], ["resistance", f"c{i}", "5"]])
    goals = [
        ["reach","a0","z0"], ["current","c0","?v"], ["reach","a1","absent"],
        ["power","c1","?v"], ["reach","a2","?v"], ["current","c2","?v"],
        ["reach","a3","z3"], ["power","c3","?v"], ["reach","absent","z4"],
        ["current","c4","?v"], ["power","c5","?v"], ["current","missing","?v"],
    ]
    expected = [
        [["reach","a0","z0"]], [["current","c0","6"]], [],
        [["power","c1","245"]], [["reach","a2","b2"],["reach","a2","z2"]],
        [["current","c2","8"]], [["reach","a3","z3"]], [["power","c3","405"]],
        [], [["current","c4","10"]], [["power","c5","605"]], [],
    ]
    return facts, goals, expected

def seed(path):
    _, S, B, _ = sources()
    facts, _, _ = fixture_data()
    runtime = S.Runtime(path, S.SC)
    bodies = [S.clean_fact(x) for x in facts] + list(S.RULES.values())
    try:
        for body in bodies:
            runtime.add(body)
    finally:
        runtime.close()
    expected = {S.digest(b): b for b in bodies}
    require(B.read_cells(path, S.SC) == expected, "seed content")
    raw = B.file_state(path)
    require(0 < len(raw) <= 8*1024**2, "seed bytes")
    return raw

def verify_exe():
    exe = native_runtime.verify()
    require(launch.core.file_hash(exe) == (EXE_BYTES, EXE_SHA), "G08 exact binary")
    return exe

def requests(goals):
    return [{"op":"query","goal":g,"budget":BUDGET,"learn":False,
             "route":"auto","trace":False} for g in goals]

def batch_rows(value, count):
    require(type(value) is dict and set(value) == {"results","work","complete"}
            and value["complete"] is True and type(value["results"]) is list
            and len(value["results"]) == count, "batch completeness")
    rows = value["results"]
    require(all(type(r) is dict and type(r.get("work")) is int
                and 0 <= r["work"] <= BUDGET for r in rows), "batch per-goal work")
    require(type(value["work"]) is int and value["work"] ==
            sum(max(1, r["work"]) for r in rows) <= count*BUDGET, "batch shared work")
    return rows

def validate_rows(rows, goals, expected, cells, B):
    require(type(rows) is list and len(rows) == len(goals) == len(expected), "response count")
    results = []
    proofs = []
    works = []
    for row, goal, truth in zip(rows, goals, expected):
        require(type(row) is dict and type(row.get("work")) is int
                and 0 <= row["work"] <= BUDGET, "per-goal work/cap")
        require(row.get("status") == ("OK" if truth else "UNKNOWN")
                and row.get("matches") == truth and row.get("goal") == goal,
                "exact independent expected answer/order")
        B.verify(row, goal, cells)
        results.append({"goal":goal,"status":row["status"],"matches":row["matches"],
                        "verified":row["status"]=="OK"})
        proofs.append(sha(canonical(row["proof"])))
        works.append(row["work"])
    return {"results":results,"proof_sha256":proofs,"work":works,
            "semantic_sha256":sha(canonical(results))}

def one_group(mode, exe, db, raw, size, persistent=None):
    Native, S, B, _ = sources_loaded()
    start = time.perf_counter_ns()
    require(B.file_state(db) == raw, "pre-group snapshot")
    cells = B.read_cells(db, S.SC)
    _, goals, expected = fixture_data()
    goals, expected = goals[:size], expected[:size]
    reqs = requests(goals)
    if mode.startswith("native"):
        r = Native(exe, db, S.SC)
        if mode == "native_single":
            rows = [r.request(req) for req in reqs]
        elif mode == "native_grouped":
            rows = r.request_many(reqs)
        else:
            rows = batch_rows(r.request({"op":"batch","goals":goals,
                 "budget":BUDGET*len(goals),"route":"auto","trace":False}),len(goals))
        sessions = r.sessions
        r.close()
    else:
        def query(runtime, goal):
            return B.strict(B.canon(runtime.query(goal,budget=BUDGET,learn=False,
                                                  route="auto",trace=False)),1048576)
        sessions = 0
        if mode == "reference_grouped":
            require(persistent is not None, "reference persistent runtime required")
            rows = [query(persistent, g) for g in goals]
        else:
            rows = []
            for g in goals:
                runtime = S.Runtime(db, S.SC)
                try:
                    rows.append(query(runtime, g))
                finally:
                    runtime.close()
    checked = validate_rows(rows, goals, expected, cells, B)
    require(B.file_state(db) == raw, "post-group snapshot bytes")
    checked.update(group_ms=(time.perf_counter_ns()-start)/1e6,
                   native_sessions=sessions)
    return checked

_LOADED = None

def sources_loaded():
    global _LOADED
    if _LOADED is None:
        _LOADED = sources()
    return _LOADED

def worker(mode, size, source_path, source_sha, launched_ns):
    require(mode in MODES and size in SIZES, "fixed trial")
    Native,S,B,_ = sources_loaded()
    exe = verify_exe() if mode.startswith("native") else None
    raw = B.file_state(source_path)
    require(sha(raw) == source_sha, "seed identity")
    with tempfile.TemporaryDirectory(prefix="bce-g08-arm-") as tmp:
        db = Path(tmp)/"stage.db"
        db.write_bytes(raw)
        persistent = S.Runtime(db,S.SC) if mode == "reference_grouped" else None
        try:
            cold = one_group(mode,exe,db,raw,size,persistent)
            cold_end = time.perf_counter_ns()
            warm_start = time.perf_counter_ns()
            warm = one_group(mode,exe,db,raw,size,persistent)
            require(cold["results"] == warm["results"], "cold/warm parity")
        finally:
            if persistent is not None:
                persistent.close()
        require(B.file_state(db) == raw and B.file_state(source_path) == raw,
                "closed staged/source bytes changed")
        if exe:
            verify_exe()
        warm_end = time.perf_counter_ns()
    return {"mode":mode,"size":size,"seed_sha256":source_sha,
            "cold":cold,"warm":warm,"cold_e2e_ms":(cold_end-launched_ns)/1e6,
            "warm_e2e_ms":(warm_end-warm_start)/1e6,
            "worker_checked_ms":(warm_end-launched_ns)/1e6}

def measured_arm(mode, size, seed_path, seed_sha):
    # Reuse actual AR02 sampler; request ~20ms cadence. Short-lived children
    # can be missed; sampled sum is only a lower bound, not exact job peak.
    with tempfile.TemporaryDirectory(prefix="bce-g08-measure-") as tmp:
        out, err = Path(tmp)/"out.json", Path(tmp)/"err.log"
        samples, misses = [], 0
        with out.open("wb") as stdout, err.open("wb") as stderr:
            started = time.perf_counter_ns()
            argv = [sys.executable,"-B",str(Path(__file__).resolve()),"--worker",
                    mode,str(size),str(seed_path),seed_sha,str(started)]
            with subprocess.Popen(argv,stdout=stdout,stderr=stderr) as proc:
                deadline = time.monotonic()+60
                try:
                    while proc.poll() is None:
                        require(time.monotonic()<deadline,"trial deadline")
                        sample = windows_sample(proc.pid)
                        if sample and not sample["missing"]:
                            samples.append(sample)
                        else:
                            misses += 1
                        time.sleep(.02)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()
            # poll cadence can add <= requested interval + sampler overhead;
            # total is supervisor-observed completion, not kernel exit time.
            total = (time.perf_counter_ns()-started)/1e6
        if proc.returncode:
            print("G08_ARM_ERROR "+mode+" "+err.read_bytes()[-8192:].decode("utf-8","replace"),flush=True)
            raise ValueError("arm failed; no retry or fallback")
        require(out.stat().st_size <= 1024**2, "arm output cap")
        result = json.loads(out.read_text(encoding="utf-8"))
        max_procs = max((x["processes"] for x in samples), default=0)
        observed = bool(samples) and (not mode.startswith("native") or max_procs>1)
        result["ram"] = {"status":"SAMPLED" if observed and not misses else
                         "SAMPLED_INCOMPLETE" if samples else "NOT_OBSERVED",
                         "samples":len(samples),"incomplete_samples":misses,
                         "max_sampled_processes":max_procs,
                         "peak_tree_ws_bytes":max((x["ws"] for x in samples),default=None),
                         "peak_tree_private_bytes":max((x["private"] for x in samples),default=None)}
        result["supervisor_total_ms"] = total
        require(result["mode"]==mode and result["size"]==size and result["seed_sha256"]==seed_sha
                and 0 < result["cold_e2e_ms"] <= result["worker_checked_ms"] <= total
                and 0 < result["warm_e2e_ms"] <= result["worker_checked_ms"], "worker timing identity")
        return result

def summarize(rows):
    summaries = []
    for size in SIZES:
        for mode in MODES:
            group = [r for r in rows if r["size"]==size and r["mode"]==mode]
            require(len(group)==ROUNDS, "trial count")
            summaries.append({"size":size,"mode":mode,"trials":len(group),
                **{f"median_{k}":statistics.median(r[k] for r in group) for k in
                   ("cold_e2e_ms","warm_e2e_ms","worker_checked_ms","supervisor_total_ms")},
                "ram_complete":all(r["ram"]["status"]=="SAMPLED" for r in group),
                **{k:statistics.median(r["ram"][k] for r in group)
                   if all(r["ram"][k] is not None for r in group) else None
                   for k in ("peak_tree_ws_bytes","peak_tree_private_bytes")}})
    return summaries

def controls(exe, seed_path, raw):
    Native,S,B,check_snapshot = sources_loaded()
    check_snapshot(exe,seed_path,S.SC)
    r = Native(exe,seed_path,S.SC)
    from core import Hold
    from session_r2 import pack
    _,goals,_ = fixture_data()
    # Real binary must refuse a shared-budget-exhausted batch and 65 goals.
    # No partial result may escape original adapter's HOLD.
    for req in ({"op":"batch","goals":goals,"budget":1},
                {"op":"batch","goals":[goals[0]]*65,"budget":20000}):
        try:
            r.request(req)
        except Hold:
            pass
        else:
            raise ValueError("unsafe batch admitted")
    try:
        pack(requests([goals[0]]*33))
    except ValueError:
        pass
    else:
        raise ValueError("frame cap absent")
    require(B.file_state(seed_path)==raw,"controls mutated seed")
    print("G08_NATIVE_CONTROLS "+json.dumps({"snapshot_verified":True,
          "shared_budget_rejected":True,"batch_65_rejected":True,
          "frames_33_rejected":True,"seed_unchanged":True}),flush=True)

def main():
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        _, mode, size, path, digest, stamp = sys.argv[1:]
        print(json.dumps(worker(mode,int(size),Path(path),digest,int(stamp)),sort_keys=True))
        return
    require(sys.platform=="win32","existing PE requires Windows native host")
    exe = verify_exe()
    print("G08_HOST "+json.dumps({"platform":platform.platform(),"python":sys.version,
           "exe_sha256":EXE_SHA,"exe_bytes":EXE_BYTES}),flush=True)
    with tempfile.TemporaryDirectory(prefix="bce-g08-seed-") as tmp:
        p = Path(tmp)/"seed.db"
        raw = seed(p)
        controls(exe,p,raw)
        all_rows = []
        # Fixed cyclic order; no post-result best-arm or repeat selection.
        for size in SIZES:
            for repeat in range(ROUNDS):
                offset = (repeat + (1 if size==12 else 0)) % len(MODES)
                order = MODES[offset:]+MODES[:offset]
                pair = []
                for mode in order:
                    row = measured_arm(mode,size,p,sha(raw))
                    row.update(repeat=repeat)
                    pair.append(row); all_rows.append(row)
                    print("G08_ROW "+json.dumps(row,sort_keys=True),flush=True)
                require(len({r[phase]["semantic_sha256"] for r in pair
                             for phase in ("cold","warm")})==1,"paired exact parity")
                require(p.read_bytes()==raw,"seed changed")
        verify_exe()
        print("G08_SUMMARY "+json.dumps({"status":"PASS_IN_SCOPE","rows":len(all_rows),
              "checked_results":sum(2*r["size"] for r in all_rows),
              "summaries":summarize(all_rows),"seed_sha256":sha(raw),
              "scope":"read-only staged ABI; no product promotion",
              "memory":"20ms requested simultaneous tree WS/private samples; lower bound; shared pages may double count"},
              sort_keys=True),flush=True)

if __name__=="__main__":
    main()
