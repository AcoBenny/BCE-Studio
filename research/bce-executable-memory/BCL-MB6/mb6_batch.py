"""Execute the offline MB6-0/A/B/C qualification once in a disposable research tree."""

import argparse
import time
import traceback
from pathlib import Path

from mb6_native import ENGINE_SHA256, file_sha, millis, require
from mb6_lineage import lineage
from common import Controls
from mb6_experiments import phase_a, phase_b, phase_c
from protocol import write_json


def main(args):
    work = args.work
    work.mkdir()
    start = time.monotonic()
    deadline = start + args.seconds
    phases = {}
    require(file_sha(args.engine) == ENGINE_SHA256, "Qualified executable pin differs")

    def run(name, operation):
        controls = Controls()
        began = time.monotonic()
        try:
            require(time.monotonic() < deadline, "MB6 wall cap")
            value = operation(controls)
        except Exception as err:
            (work / f"{name}.error.local.log").write_text(traceback.format_exc(), encoding="utf-8")
            phases[name] = {"status": "HOLD" if name == "0" or "wall cap" in str(err) else "FAIL",
                            "reason": str(err), "wall_ms": millis(began), **controls.report()}
            print(f"{name}: {phases[name]['status']} ({type(err).__name__})", flush=True)
            return None
        result = value[0] if isinstance(value, tuple) else value
        phases[name] = {**result, "wall_ms": millis(began), **controls.report()}
        print(f"{name}: {phases[name]['status']} ({phases[name]['passed']} controls)", flush=True)
        return value

    run("0", lambda checks: lineage(args.engine, work / "lineage", args.prior_c, checks))
    a = run("A", lambda checks: phase_a(args.engine, work / "a", checks, deadline))
    original = work / "a/rules"
    if original.is_dir():
        run("B", lambda checks: phase_b(args.engine, work / "b", original, checks, deadline))
        run("C", lambda checks: phase_c(args.engine, work / "c", original, checks, deadline))
        if "candidates" in phases["C"] and phases["B"]["status"] == "PASS":
            phases["B"]["causal_diagnostic"] = {name: {
                "trace_solvers": evidence["solver_traces"], "bfs_dispatch_trace_count": evidence["bfs_dispatch_trace_count"],
                "auto_vs_forced_rule": evidence["offline_rule_route_comparison"],
                "auto_vs_forced_macro": evidence["offline_macro_route_comparison"],
                "forced_horn_rule_vs_macro": evidence["forced_horn_comparison"]}
                for name, evidence in phases["C"]["candidates"].items()}
    else:
        for name in ("B", "C"):
            phases[name] = {"status": "HOLD", "reason": "Shared rule-only experimental fixture unavailable", "passed": 0}
    complete = all(phase["status"] in ("PASS", "PASS_TARGETED_DEVELOPMENT") for phase in phases.values())
    write_json(work / "results.local.json", {
        "status": "PASS_DEVELOPMENT" if complete else "HOLD_OR_FAIL",
        "classification": "WINDOWS_NATIVE_DEVELOPMENT", "phases": phases, "elapsed_ms": millis(start),
        "wall_cap_seconds": args.seconds, "model_requests": 0, "independent_acceptance": "HOLD",
    })
    return int(not complete)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("work", "engine", "prior-c"):
        parser.add_argument("--" + arg, required=True, type=lambda s: Path(s).resolve())
    parser.add_argument("--seconds", type=int, default=3600)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 3600:
        parser.error("Choose at most 3600 seconds")
    raise SystemExit(main(args))
