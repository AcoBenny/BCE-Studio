"""Integrated ANN reference navigator. Explicit synthetic adapter only; no neural inference."""
import argparse
from pathlib import Path
import tempfile
import time
import json

import hardware_governor as h
import model_map as mm
import policy_memory as pm

SCHEMA = "BCE-ANN-NAVIGATOR-1"
HW = h.identity(["ANN-HARDWARE-FIXTURE-V2", "SYNTHETIC"])
VOL = h.identity(["SSD", "SYNTHETIC"])
RT = h.identity(["ANN-SYNTHETIC-V1"])
WORK = h.Workload(h.identity(["fixture-workload-v1"]), 32, 16)
ORIGIN = "SYNTHETIC"


def result(status, **extra):
    return dict(schema=SCHEMA, status=status, origin=ORIGIN, real_dispatches=0,
                neural_inference="NOT_RUN", physical_qualification="NOT_RUN", **extra)


def select_request(mode, *, role=None, route=None, complexity=None, allowed_routes=None):
    """Shared selection contract; choosing a role never admits a model or route."""
    if mode in ("auto", "hybrid"):
        h.require(role is None and route is None and complexity in h.COMPLEXITY,
                  "invalid auto request")
        h.require((mode == "hybrid") == (allowed_routes is not None),
                  "hybrid requires explicit route allowlist")
        if allowed_routes is not None:
            h.route_allowlist(allowed_routes)
        return h.COMPLEXITY[complexity]
    h.require(mode == "manual" and role in h.ROLES and type(route) is str
              and 0 < len(route) <= 128 and complexity is None and allowed_routes is None,
              "invalid manual request")
    return role


def fixture_paths(folder):
    """Reuse the existing tiny GGUF test generator only in explicit synthetic CLI."""
    from test_model_map import fixture
    paths = {}
    for role in h.ROLES:
        path = Path(folder) / (role + ".gguf")
        fixture(path, fields={"general.name": (8, "SYNTHETIC-" + role)})
        paths[role] = path
    return paths


def trace_digest(model, work, ordered_nodes):
    # Deterministic symbolic visitation trace, NOT logits/token computation.
    state = h.identity([model.source_sha256, model.map_sha256, work.id,
                        work.prompt_tokens, work.output_tokens])
    for n in ordered_nodes:
        state = h.identity([state, n])
    return state


class SyntheticAdapter:
    """Fixed fixture capabilities and declared outcomes. No device API or allocator."""
    def sample(self):
        return dict(at=time.monotonic(), ram_total=16*h.GIB, ram=12*h.GIB, commit=12*h.GIB,
                    vram_total=8*h.GIB, vram=7*h.GIB, storage=50*h.GIB,
                    scope="synthetic-engine-v1", origin=ORIGIN, gpu_scope="ACTUAL_ENGINE_BUDGET", vram_memory_kind="DEDICATED",
                    storage_medium="SSD", hardware_sha256=HW, volume_sha256=VOL)

    def routes(self, models, workload):
        routes = []
        for role, model in models.items():
            for dev in ("CPU", "GPU"):
                vram = 0 if dev == "CPU" else 4*h.GIB
                routes.append(h.Route(
                    name=role+"-"+dev, role=role, model=model, runtime_sha256=RT,
                    hardware_sha256=HW, volume_sha256=VOL, scope="synthetic-engine-v1",
                    workload=workload, device=dev, schedule=tuple((n, dev) for n in model.operators),
                    need=(2*h.GIB, 2*h.GIB, vram, h.MIB),
                    resident=(h.GIB, 0 if dev=="CPU" else 3*h.GIB, model.file_bytes),
                    io_policy="DIRECT_SLICES", cache_bytes=4*h.MIB, prefetch_bytes=h.MIB,
                    compute_ms=20 if dev=="CPU" else 10, verify_ms=1, moves=(),
                    admitted=True, sample=self.sample))
        return routes

    def execute(self, plan, model, workload):
        h.require(plan["status"] == "RESERVED_PLAN_ONLY" and plan["lease"]
                  and plan["model_sha256"] == model.source_sha256
                  and plan["map_sha256"] == model.map_sha256 and plan["runtime_sha256"] == RT
                  and plan["workload_id"] == workload.id, "invalid synthetic reservation")
        visited = tuple(x[0] for x in plan["schedule"])
        # Deliberately fixture CPU wins despite GPU's lower declared estimate.
        # These values are fabricated synthetic inputs, never measured latency.
        return dict(status="COMPLETE", trace_sha256=trace_digest(model, workload, visited),
                    visited=visited, metrics=dict(wall_us=100 if plan["device"]=="CPU" else 200,
                    read_bytes=0, peak_ram_bytes=None, peak_vram_bytes=None))


class Navigator:
    """Reference orchestrator; does not accept a live adapter or model dispatch."""
    def __init__(self, paths, store_folder, adapter=None, workload=WORK):
        h.require(set(paths) == set(h.ROLES) and isinstance(workload, h.Workload) and workload.valid(),
                  "invalid model roster")
        self.paths = dict(paths)
        self.workload = workload
        self.adapter = adapter or SyntheticAdapter()
        h.require(isinstance(self.adapter, SyntheticAdapter), "HOLD_REAL_BACKEND_UNAVAILABLE")
        self.models = {role:h.Model.from_map(mm.build_map(path)) for role,path in self.paths.items()}
        self.governor = h.Governor(self.models, self.adapter.routes(self.models, workload), HW)
        self.memory = pm.PolicyMemory(store_folder, VOL)

    def advise(self, complexity, allowed_routes=None):
        """Preview only, no lease or synthetic execution. Advice may not admit a route."""
        preview = self.governor.preview(complexity=complexity, workload=self.workload, allowed_routes=allowed_routes)
        if preview["status"] != "CANDIDATES_ONLY":
            return result(preview["status"], reason=preview)
        candidates = preview["candidates"]
        try:
            advice = self.memory.recommend(candidates, ORIGIN, self.adapter.sample())
        except (ValueError, OSError, TypeError, KeyError) as exc:
            return result("HOLD_POLICY_MEMORY", error_type=type(exc).__name__)
        if advice["status"] == "ADVISORY_POLICY":
            chosen = next((p for p in candidates if pm.binding(p, ORIGIN)[2] == advice["strategy_sha256"]), None)
            source = "PERSISTENT_ADVICE"
        elif advice["status"] == "HOLD_INSUFFICIENT_OBSERVATIONS":
            chosen = next((p for p in candidates if p["route"] == preview["baseline_route"]), None)
            source = "DECLARED_BASELINE_INSUFFICIENT_HISTORY"
        else:
            return result("HOLD_POLICY_ADVICE", advice=advice)
        if chosen is None:
            return result("HOLD_NO_COMPARABLE_ROUTE", advice=advice)
        return result("ADVICE_ONLY", role=preview["role"], route=chosen["route"],
                      selection_origin=source, advice=advice, candidate=chosen,
                      rejected=preview["rejected"])

    def run(self, *, mode, role=None, route=None, complexity=None, allowed_routes=None):
        expected = None
        expected_contract = None
        advice = None
        select_request(mode, role=role, route=route, complexity=complexity, allowed_routes=allowed_routes)
        if mode in ("auto", "hybrid"):
            proposed = self.advise(complexity) if allowed_routes is None else self.advise(complexity, allowed_routes)
            if proposed["status"] != "ADVICE_ONLY":
                return proposed
            role, route = proposed["role"], proposed["route"]
            expected = pm.binding(proposed["candidate"], ORIGIN)[2]
            expected_contract = h.plan_contract_sha256(proposed["candidate"])
            selection, advice = proposed["selection_origin"], proposed["advice"]
        else:
            selection = "EXPLICIT_MANUAL"
        try:
            # Fresh source map identity before resource revalidation and reservation.
            current = h.Model.from_map(mm.build_map(self.paths[role]))
            if current != self.models[role]:
                return result("HOLD_MODEL_CHANGED", role=role, route=route)
        except (OSError, ValueError, TypeError):
            return result("HOLD_MODEL_CHANGED", role=role, route=route)
        # Exact selected route only, including auto advice; no fallback if fit changes.
        plan = self.governor.reserve(mode="manual", workload=self.workload, role=role, route_name=route,
                                     expected_plan_sha256=expected_contract)
        if plan["status"] != "RESERVED_PLAN_ONLY":
            return result(plan["status"], role=role, route=route, selection_origin=selection,
                          revalidation=plan, advice=advice)
        outcome = None
        try:
            key = pm.binding(plan, ORIGIN)[2]
            if expected is not None and key != expected:
                outcome = result("HOLD_STRATEGY_CHANGED", role=role, route=route)
            else:
                executed = self.adapter.execute(plan, current, self.workload)
                reference = trace_digest(current, self.workload, current.operators)
                if (executed.get("status") != "COMPLETE" or executed.get("trace_sha256") != reference
                        or tuple(executed.get("visited", ())) != current.operators):
                    outcome = result("HOLD_SYNTHETIC_EQUIVALENCE", role=role, route=route)
                else:
                    receipt = dict(lease=plan["lease"], strategy_sha256=key, origin=ORIGIN,
                                   status="COMPLETE", exact_equivalent=True, metrics=executed["metrics"])
                    observed = self.memory.observe(plan, receipt, self.adapter.sample())
                    outcome = result("SYNTHETIC_COMPLETE", role=role, route=route, selection_mode=mode,
                                     selection_origin=selection, advice=advice,
                                     strategy_sha256=key, model_sha256=current.source_sha256,
                                     map_sha256=current.map_sha256, trace_sha256=reference,
                                     visited_operators=len(current.operators), synthetic_metrics=executed["metrics"],
                                     observation=observed, revalidated=True)
        except Exception as exc:
            # No retry or route fallback on synthetic adapter or storage failure.
            outcome = result("HOLD_SYNTHETIC_OR_OBSERVATION", role=role, route=route,
                             error_type=type(exc).__name__)
        finally:
            # Only synthetic adapter, no physical allocation, trusted logical release.
            released = self.governor.release(plan["lease"], confirmed_unloaded=True)
        if released["status"] != "RELEASED_LOGICAL":
            return result("HOLD_RELEASE_UNCONFIRMED", role=role, route=route)
        return dict(outcome, release=released["status"])


def demo(paths, store_folder):
    """Cold baseline -> explicit fixture observations -> warm read -> new-instance restart."""
    nav = Navigator(paths, store_folder)
    h.require(not nav.memory.path.exists() and not nav.memory.stage.exists(),
              "HOLD_DEMO_REQUIRES_EMPTY_STORE")
    steps = [nav.run(mode="auto", complexity="simple")]
    for device in ("GPU", "CPU", "CPU"):
        if steps[-1]["status"] != "SYNTHETIC_COMPLETE":
            return result("HOLD_DEMO", steps=steps)
        steps.append(nav.run(mode="manual",role="Rapid",route="Rapid-"+device))
    if steps[-1]["status"] != "SYNTHETIC_COMPLETE":
        return result("HOLD_DEMO", steps=steps)
    cold = nav.advise("simple")
    warm = nav.advise("simple")
    reopened = Navigator(paths, store_folder)
    after_restart = reopened.advise("simple")
    if any(x["status"] != "ADVICE_ONLY" for x in (cold,warm,after_restart)):
        return result("HOLD_DEMO", steps=steps, advice=[cold,warm,after_restart])
    resumed = reopened.run(mode="auto",complexity="simple")
    if (steps[0]["route"] != "Rapid-GPU" or cold["route"] != "Rapid-CPU"
            or cold["advice"]["tier"] != "STORAGE" or warm["advice"]["tier"] != "RAM"
            or after_restart["advice"]["tier"] != "STORAGE"
            or resumed["status"] != "SYNTHETIC_COMPLETE" or resumed["route"] != "Rapid-CPU"):
        return result("HOLD_DEMO", steps=steps, resumed=resumed)
    return result("SYNTHETIC_DEMO_COMPLETE", initial_route=steps[0]["route"],
                  initial_selection=steps[0]["selection_origin"], training_runs=len(steps),
                  trained_route=cold["route"], cold=cold["advice"], warm=warm["advice"],
                  reopened=after_restart["advice"], resumed=resumed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("demo", "run"))
    parser.add_argument("--synthetic", action="store_true", required=True,
                        help="explicit synthetic-only adapter; real models unavailable")
    parser.add_argument("--store-dir", type=Path, required=True, help="existing private runtime SSD directory")
    parser.add_argument("--mode", choices=("auto","manual","hybrid"))
    parser.add_argument("--complexity", choices=tuple(h.COMPLEXITY))
    parser.add_argument("--role", choices=h.ROLES)
    parser.add_argument("--route", choices=tuple(role+"-"+dev for role in h.ROLES for dev in ("CPU","GPU")))
    parser.add_argument("--allow-route", action="append")
    a = parser.parse_args(argv)
    try:
        # CLI generates only small temporary synthetic GGUFs; no user model paths accepted.
        with tempfile.TemporaryDirectory(prefix="bce-ann-synthetic-") as temp:
            paths = fixture_paths(temp)
            if a.command == "demo":
                h.require(not any((a.mode,a.complexity,a.role,a.route,a.allow_route)), "demo has fixed fixture sequence")
                receipt = demo(paths, a.store_dir)
            else:
                receipt = Navigator(paths, a.store_dir).run(mode=a.mode, role=a.role,
                                                            route=a.route, complexity=a.complexity, allowed_routes=a.allow_route)
        print(json.dumps(receipt, sort_keys=True, ensure_ascii=True, allow_nan=False))
        return 0 if receipt["status"] in ("SYNTHETIC_COMPLETE","SYNTHETIC_DEMO_COMPLETE") else 2
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(json.dumps(result("HOLD_REFERENCE", error_type=type(exc).__name__)))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
