"""Single Windows-native MB5-A, B1, B2, C1 and C2 experimental batch."""

import argparse
import time
import traceback
from pathlib import Path

from common import CHECKPOINT, ENGINE_SHA256, MB4_FREEZE, MODEL_MANIFEST, Controls, file_sha, millis, require, write_json
from ablation import compare
from archive_checks import archive_controls
from controls import failure_controls, novel_controls, rule_and_interruption
from model import Model


def main(args):
    scratch = args.work
    scratch.mkdir()
    start = time.monotonic()
    deadline = start + args.seconds
    results = {}
    pipeline = {"checkpoint": CHECKPOINT, "classification": "DEVELOPMENT_WINDOWS_NATIVE",
                "engine_sha256": ENGINE_SHA256, "mb4_freeze_sha256": MB4_FREEZE,
                "phases": results, "model": None, "independent_acceptance": "NOT_RUN", "scope": args.scope,
                "batch_wall_cap_seconds": args.seconds, "batch_model_call_cap": 4}

    def phase(name, controls, fn):
        begin = time.monotonic()
        try:
            require(time.monotonic() < deadline, "Total MB5 wall budget")
            value = fn()
        except Exception as err:
            (scratch / f"{name}.error.local.log").write_text(traceback.format_exc(), encoding="utf-8")
            results[name] = {"status": "HOLD" if "wall budget" in str(err) else "FAIL",
                             "error": str(err), **controls.report(), "wall_ms": millis(begin)}
            print(f"{name}: {results[name]['status']} ({type(err).__name__})", flush=True)
            return None
        summary = value[0] if isinstance(value, tuple) else value
        results[name] = {"status": "PASS", **summary, **controls.report(), "wall_ms": millis(begin)}
        print(f"{name}: {results[name]['status']} ({controls.report()['passed']} controls)", flush=True)
        return value

    require(file_sha(args.engine) == ENGINE_SHA256, "Exact qualified engine required")
    for arm in ("a", "b1", "b2", "c"):
        (scratch / arm).mkdir()
    a = Controls()
    phase("A", a, lambda: failure_controls(args.engine, scratch / "a", a))
    if args.scope != "a-repair":
        b1 = Controls()
        measured = phase("B1", b1, lambda: compare(args.engine, scratch / "b1", b1, deadline))
        if measured:
            _, histories, queries = measured
            b2 = Controls()
            phase("B2", b2, lambda: archive_controls(args.engine, scratch / "b2", histories, queries, b2, deadline))
        else:
            results["B2"] = {"status": "HOLD", "reason": "B1 retained histories unavailable", "passed": 0}
    if args.scope != "all":
        pipeline.update(elapsed_ms=millis(start), actual_model_calls=0)
        write_json(scratch / "batch.local.json", pipeline)
        return int(any(row["status"] == "FAIL" for row in results.values()))
    c1 = Controls()
    model = None
    if args.ollama and args.cache and time.monotonic() < deadline:
        try:
            model = Model(args.ollama, args.cache, scratch / "model", deadline).__enter__()
            require(model.preflight["manifest_sha256"] == MODEL_MANIFEST, "Model manifest changed")
            pipeline["model"] = model.preflight
        except (ValueError, OSError, RuntimeError, KeyError) as err:
            if model is not None:
                model.close()
            model = None
            pipeline["model"] = {"status": "HOLD", "reason": str(err)}
    try:
        phase("C1", c1, lambda: {"model_extraction": novel_controls(args.engine, scratch / "c", c1, model)})
    finally:
        if model is not None:
            model.close()
            pipeline["actual_model_calls"] = sum(model.calls.values())
        else:
            pipeline["actual_model_calls"] = 0
    require(pipeline["actual_model_calls"] <= 4, "Batch model cap")
    c2 = Controls()
    phase("C2", c2, lambda: rule_and_interruption(args.engine, scratch / "c", c2))
    pipeline["elapsed_ms"] = millis(start)
    write_json(scratch / "batch.local.json", pipeline)
    return int(any(row["status"] == "FAIL" for row in results.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "engine", "ollama", "cache"):
        parser.add_argument("--" + key, type=lambda s: Path(s).resolve(), required=key in ("work", "engine"))
    parser.add_argument("--seconds", type=int, default=3600)
    parser.add_argument("--scope", choices=("all", "native-repair", "a-repair"), default="all")
    args = parser.parse_args()
    if (not 1 <= args.seconds <= 3600 or (args.ollama is None) != (args.cache is None)
            or args.scope != "all" and args.ollama is not None):
        parser.error("Choose at most 3600 seconds and supply both existing model components or neither")
    raise SystemExit(main(args))
