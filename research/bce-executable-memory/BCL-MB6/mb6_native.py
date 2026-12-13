"""Read-only native sessions, with proof and revision binding at the operator boundary."""

import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
for module in ("BCL-MB4", "BCL-MB3"):
    sys.path.insert(0, str(RESEARCH / module))

from coordinator import B, S, Lab, initialize, digest, valid_goal, ENGINE_SHA256, VERIFIER
from protocol import canonical, file_sha, ordinary, require, sha
from session_r2 import MAX_FRAMES, pack, run_session

MAX_WORK = 20_000
ROUTES = {"auto", "horn", "tree"}
STATUSES = ("OK", "UNKNOWN", "REFUTED", "CONFLICT", "HOLD")
POLICY = "mb6-native-read-only-v1"


def millis(start):
    return round((time.monotonic() - start) * 1000, 3)


def binding(lab):
    require(ordinary(lab.path / "CURRENT"), "Revision pointer is not ordinary")
    revision, db, manifest = lab.open()
    require(ordinary(db) and ordinary(db.with_name("manifest.json"))
            and not db.parent.is_symlink() and not db.parent.is_junction(), "Revision files are not ordinary")
    cells = B.read_cells(db, S.SC)
    require(len(cells) <= 256 and len(manifest["learning"]) <= 128
            and all(manifest["sources"].get(cell) for cell in cells), "Snapshot limits or provenance")
    identity = {"revision": revision, "db_sha256": file_sha(db),
                "manifest_sha256": file_sha(db.with_name("manifest.json")),
                "sources_sha256": digest(manifest["sources"]), "ledger_sha256": digest(manifest["learning"]),
                "cells_sha256": digest(cells), "schema_sha256": digest(S.SC), "engine_sha256": ENGINE_SHA256,
                "verifier": VERIFIER, "policy": POLICY}
    require(identity["db_sha256"] == manifest["db_sha256"] and digest(manifest) == revision,
            "Snapshot files differ from committed revision")
    return identity, db, manifest, cells


def status_matches(answer):
    return answer["status"], sorted(answer["matches"])


def receipt(goal, response, budget, identity, manifest, cells):
    require(type(response) is dict and response.get("status") in STATUSES and response.get("goal") == goal
            and "learned" in response and response["learned"] is None, "Unbound native query response")
    matches, proof = response["matches"], response["proof"]
    require(type(matches) is list and type(proof) is list, "Invalid native proof envelope")
    status = response["status"]
    if status != "HOLD":
        B.verify(response, goal, cells)
        work = response["work"]
        require(type(work) is int and 0 <= work <= budget, "Native charged work exceeds budget")
    else:
        require(not matches and not proof and response.get("cache_hit") is False,
                "HOLD contained accepted native evidence")
        # Native returns work=0 after an error and does not attest charge.
        work = None
    require(type(response["cache_hit"]) is bool, "Invalid cache marker")
    sources = {}
    for node in proof:
        cell = node["cell"]
        require(cell in cells and type(manifest["sources"].get(cell)) is str and manifest["sources"][cell],
                "Proof source not bound")
        sources[cell] = manifest["sources"][cell]
    return {"status": status, "reason": response.get("reason"), "goal": goal, "matches": matches,
            "verified": status == "OK", "budget": budget, "charged_work": work,
            "native_reported_work": response.get("work"), "cache_hit": response["cache_hit"],
            "cache_type": "subsumed" if response["solver"] == "table_subsumption" else
                "exact" if response["cache_hit"] else None,
            "solver": response["solver"], "native_route": response["route"],
            "events": response.get("events", []), "proof_nodes": len(proof), "proof_bytes": len(canonical(proof)),
            "proof_sha256": digest(proof), "proof_sources_count": len(sources),
            "proof_sources_sha256": digest(sources), "binding": identity}


def sessions(lab, inputs, *, cache=None, trace=False, expected=None, native_batch=False):
    """Each call is one logical group and one gated native process, with no retry."""
    started = time.monotonic()
    require(type(inputs) is list and 0 < len(inputs) <= 30, "Read-only group count")
    for goal, budget, route in inputs:
        require(valid_goal(goal) and type(budget) is int and budget >= 1 and route in ROUTES,
                "Unsupported read-only request")
    total = sum(budget for _, budget, _ in inputs)
    require(total <= MAX_WORK, "Logical group work limit")
    if native_batch:
        require(len({route for _, _, route in inputs}) == 1, "Native batch requires one route")
        queries = [{"op": "batch", "goals": [goal for goal, _, _ in inputs], "budget": total,
                    "trace": trace, "route": inputs[0][2]}]
    else:
        queries = [{"op": "query", "goal": goal, "budget": budget, "route": route,
                    "trace": trace, "learn": False} for goal, budget, route in inputs]
    requests = ([] if cache is None else [{"op": "cache", "enabled": cache}]) + queries
    if cache is not None or trace or native_batch:
        requests.append({"op": "metrics"})
    require(len(requests) <= min(MAX_FRAMES, 32) and len(pack(requests)) <= 65536,
            "Native request framing limit")
    identity, db, manifest, cells = binding(lab)
    require(expected is None or expected == identity, "Stale snapshot binding")
    require(file_sha(lab.native_exe) == ENGINE_SHA256, "Qualified executable changed")
    prepare_started = time.monotonic()
    with tempfile.TemporaryDirectory() as temporary:
        copy = Path(temporary) / "query.db"
        shutil.copyfile(db, copy)
        require(file_sha(copy) == identity["db_sha256"], "Snapshot copy changed")
        prepare_ms = millis(prepare_started)
        run = run_session([lab.native_exe, copy, B.canon(S.SC), "--gate"], requests,
                          memory=256 * 1024**2, cpu=5, wall=10, output=1024**2)
        require(file_sha(copy) == identity["db_sha256"] and binding(lab)[0] == identity
                and file_sha(lab.native_exe) == ENGINE_SHA256,
                "Source or disposable snapshot changed during query")
    stats = run.get("io", {})
    measured = {"logical_goals": len(inputs), "frames": len(requests),
                "processes": int(stats.get("spawn_done_ms") is not None), "allocated_work": total,
                "cache_enabled_requested": cache, "native_batch": native_batch, "trace": trace,
                "native_session_ms": run.get("elapsed_ms"), "spawn_done_ms": stats.get("spawn_done_ms"),
                "output_bytes": stats.get("stdout_bytes"), "snapshot_copy_ms": prepare_ms,
                "worker_peak_actual_bytes": None, "windows_job_limit": run.get("limits"), "binding": identity}
    if run["status"] != "OK":
        return {**measured, "status": "HOLD", "reason": run.get("reason"), "rows": [],
                "charged_work": None, "proof_check_ms": None, "wall_ms": millis(started)}
    before_proofs = time.monotonic()
    saved = run["values"]
    require(len(saved) == len(requests), "Partial native transport")
    offset = int(cache is not None)
    values = saved[offset:offset + len(queries)]
    if native_batch:
        require(values[0].get("complete") is True, "Incomplete native batch")
        batch_work = values[0]["work"]
        values = values[0]["results"]
        require(len(values) == len(inputs) and type(batch_work) is int and 0 < batch_work <= total,
                "Invalid native batch work")
        rows = [receipt(goal, response, total, identity, manifest, cells)
                for (goal, _, _), response in zip(inputs, values, strict=True)]
        require(all(row["charged_work"] is not None for row in rows)
                and batch_work == sum(max(row["charged_work"], 1) for row in rows), "Native batch accounting")
        charged = batch_work
    else:
        rows = [receipt(goal, response, budget, identity, manifest, cells)
                for (goal, budget, _), response in zip(inputs, values, strict=True)]
        charged = sum(row["charged_work"] for row in rows) if all(
            row["charged_work"] is not None for row in rows) else None
    require(charged is None or charged <= total, "Group exceeded allocated work")
    return {**measured, "status": "HOLD" if charged is None else "OK",
            "rows": rows, "charged_work": charged, "proof_check_ms": millis(before_proofs),
            "native_metrics": saved[-1] if requests[-1]["op"] == "metrics" else None,
            "wall_ms": millis(started)}


def one(lab, goal, route="auto", *, budget=800, trace=False, expected=None):
    result = sessions(lab, [(goal, budget, route)], trace=trace, expected=expected)
    if len(result["rows"]) == 1:
        row = result["rows"][0]
    else:
        row = {"status": "HOLD", "reason": result.get("reason"), "goal": goal, "matches": [],
               "verified": False, "charged_work": None, "cache_hit": False, "solver": None, "events": []}
    return row, {key: value for key, value in result.items() if key != "rows"}
