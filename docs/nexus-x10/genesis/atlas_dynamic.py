"""G12: observe one original cold ANN CPU invocation, not neural authority.

Only trusted local repository code may invoke this adapter. No receipt import,
persistent attachment, model acquisition, scheduler, or policy learning.
"""
from __future__ import annotations

from dataclasses import dataclass
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import platform
import re
import statistics
import sys
import threading
import time
import uuid

from atlas_adapter import Atlas, is_digest

SCHEMA = "BCE-GENESIS-ATLAS-DYNAMIC-1"
SERVER = "9bffa472725bde2de0cf2935dfbef978aa3a49e7f10c68093680f90bdae0dd81"
ARCHIVE = "1210d24cd62458225181108ebd71fb80ae58765ff018ebd0865d6577dce6cd91"
PROVIDER = "LLAMA_CPP_B13667_CPU"
SOURCE_PINS = {
    "docs/ann/alpha_pilot.py": "9cd803b719acd23144938ed2b0cd73a940d1317fb5b25c5a3bf0a258e8e8d97e",
    "docs/ann/ggml_native_probe.py": "51dd5e9767523bc45a4c01af5e37a659c69913ffe0ce19f41f0072aafedfb030",
    "docs/ann/real_model_probe.py": "9fdf5c8356b5188765c6ef13a1694539cb55d4d367059dfe745e15accff17ee4",
    "docs/ann/backend_bridge.py": "a0e25aea85af6edddb7c776a8fb45e1782e7ebe7f9b7d85af3b7e8708c4511cf",
    "docs/ann/model_map.py": "1c07921b1a835c0e2db8db545a8eab1dc7a3895e8549893956487b69260c06da",
    "docs/ann/hardware_discovery.py": "0f3fb08e65ceaad9d01d8da45f05ef6541f2018923a889bd838272251fd1b501",
    "docs/ann/hardware_governor.py": "5d3848d5dfedbb87d06dd40b3b7ffab41adc44bdf58fba5586751a80d4ae65c5",
    "docs/ann/product_observations.py": "9a252fb6e601361698a01c2632e1f1d0da55cf69dcffc407e43c2d790853da1f",
    "docs/nexus-x10/genesis/atlas_adapter.py": "adf37016746b88202ba62df40b5456a9a674c9c0a91cb390ee020edb7056b967",
    "research/bce-executable-memory/BCE-FCR015/gguf_inspector.py": "62a18536e271fa9c085e4dd6d5a78d2c044fa563ebe22767fc68eed33c4cd67f",
    "research/bce-executable-memory/BCE-FCR015/conversion_contracts.py": "e501f0effd842f5ab8d8dc797d12cad6c9167fd949560c30ef7eae5cdd4f9010"
}
MAX_EVENTS = 128
MAX_NS = 600_000_000_000
MAX_INT = 2**63 - 1
PHASES = frozenset(("VERIFYING", "ADMISSION", "LOADING", "TOKENIZING",
                    "GENERATING", "RELEASING", "FINISHED", "HOLD"))
STEPS = frozenset(("ENGINE_ARCHIVE", "HOST_IDENTITY", "BEFORE_PROCESS",
                   "BEFORE_RESUME", "VERIFYING_RESULT"))
HASH_STEPS = frozenset(("MODEL_SHA256", "ENGINE_SHA256"))
MEMORY = ("private_bytes", "working_set_bytes", "peak_working_set_bytes",
          "peak_process_commit_bytes", "peak_job_commit_bytes",
          "job_limit_bytes", "active_processes")
OPAQUE = {"operators": "UNSUPPORTED", "quantized_blocks": "UNSUPPORTED",
          "kv_cache_actual": "OPAQUE", "model_ram_actual": "OPAQUE",
          "process_vram": "OPAQUE", "weight_residency": "OPAQUE",
          "transfers": "UNSUPPORTED", "native_session_id": "UNSUPPORTED",
          "native_allocator": "OPAQUE", "backend_instrumentation_overhead": "NOT_RUN"}


@dataclass(frozen=True)
class Binding:
    model_sha256: str
    map_sha256: str
    runtime_sha256: str
    hardware_sha256: str
    volume_sha256: str
    role: str = "Rapid"

    def valid(self):
        return (all(is_digest(getattr(self, k)) for k in (
            "model_sha256", "map_sha256", "runtime_sha256", "hardware_sha256",
            "volume_sha256")) and self.runtime_sha256 == SERVER and self.role == "Rapid")


def _int(v, lo=0, hi=MAX_INT):
    return type(v) is int and lo <= v <= hi


def _memory(value, cap=None):
    if type(value) is not dict:
        return None
    if not all(_int(value.get(k)) for k in MEMORY):
        return None
    v = {k: value[k] for k in MEMORY}
    maximum = v["job_limit_bytes"]
    if not (v["active_processes"] == 1 and maximum > 0
            and (cap is None or maximum == cap)
            and 0 < v["private_bytes"] <= maximum
            and 0 < v["peak_job_commit_bytes"] <= maximum
            and v["working_set_bytes"] <= v["peak_working_set_bytes"]):
        return None
    return v


class _Collector:
    """Fixed-capacity, thread-safe, privacy-whitelisted observation only."""
    def __init__(self):
        self.session = uuid.uuid4().hex
        self.start = time.perf_counter_ns()
        self.lock = threading.Lock()
        self.events = []
        self.dropped = 0
        self.invalid = 0
        self.closed = False

    def _record(self, row):
        with self.lock:
            if self.closed:
                return
            t = time.perf_counter_ns() - self.start
            if row is None:
                self.invalid = min(MAX_INT, self.invalid + 1)
            elif not 0 <= t <= MAX_NS or len(self.events) >= MAX_EVENTS:
                self.dropped = min(MAX_INT, self.dropped + 1)
            else:
                self.events.append(dict(elapsed_ns=t, **row))

    def phase(self, value):
        self._record({"phase": value} if type(value) is str and value in PHASES else None)

    def activity(self, value):
        row = None
        if type(value) is dict:
            step = value.get("step")
            if "process" in value:
                sample = _memory(value["process"])
                if sample is not None:
                    row = {"process_job": sample}
            elif type(step) is str and step in HASH_STEPS:
                done, total = value.get("bytes_done"), value.get("bytes_total")
                if _int(total, 1) and _int(done, 0, total):
                    row = {"step": step, "bytes_done": done, "bytes_total": total}
            elif type(step) is str and step in STEPS:
                row = {"step": step}
            elif "gpu_os" in value:
                # Not per-process VRAM. Deliberately do not retain device data.
                return
        self._record(row)

    def finish(self):
        with self.lock:
            if self.closed:
                return None
            self.closed = True
            return list(self.events), self.dropped, self.invalid


def _empty(status, *, attempted=False, session=None):
    return dict(schema=SCHEMA, status=status, session=session,
                session_scope="CALLER_OWNED_COLD_INVOCATION_NOT_NATIVE_SESSION",
                real_trace="HOLD" if attempted else "NOT_RUN",
                backend_invoked=attempted, real_dispatches=None if attempted else 0,
                release="UNVERIFIED" if attempted else "NOT_STARTED",
                observations={}, estimates={}, capabilities=dict(OPAQUE),
                physical_qualification="NOT_RUN", authority=False)


def _atlas_matches(a, binding):
    return (type(a) is dict and a.get("status") == "VERIFIED_STRUCTURAL_ONLY"
            and a.get("runtime_status") == "NOT_ADMITTED"
            and a.get("source_sha256") == binding.model_sha256
            and a.get("map_sha256") == binding.map_sha256
            and type(a.get("architecture")) is str
            and _int(a.get("tensor_count"), 1) and _int(a.get("macro_count"), 1))


def _project(binding, atlas, receipt, collector, *, direct=False, verified=False):
    """Private projection of the direct return. No public raw receipt ingestion."""
    sealed = collector.finish()
    result = _empty("HOLD_IDENTITY_OR_RECEIPT", attempted=direct, session=collector.session)
    if not direct:
        result["evidence_class"] = "SYNTHETIC_CONTRACT_ONLY"
    if sealed is None:
        result["status"] = "HOLD_SESSION_REUSE"
        return result
    events, dropped, invalid = sealed
    if type(receipt) is not dict or verified is not True or not binding.valid() or not _atlas_matches(atlas, binding):
        return result
    expected = dict(vars(binding), schema="BCE-ANN-ALPHA-PILOT-1",
                    provider=PROVIDER, origin="LOCAL_OWNER_PRODUCT", phase="FINISHED",
                    status="PILOT_COMPLETION_RELEASE_PASS", release="OWNED_JOB_EXIT",
                    neural_inference="COMPLETION_OBSERVED",
                    process_witness="PROCESS_IMAGE_FILE_MATCH",
                    resource_scope="ENFORCED_OS_JOB_CAP_NOT_ENGINE_ALLOCATOR")
    if (any(receipt.get(k) != v for k, v in expected.items())
            or receipt.get("authority") is not False
            or any(not _int(receipt.get(k), 1, 1) for k in ("requests_inference", "real_dispatches"))
            or any(not _int(receipt.get(k), 0, 0) for k in ("policy_writes", "model_downloads"))
            or not _int(receipt.get("context_tokens"), 256, 256)
            or not _int(receipt.get("max_tokens"), 4, 4)
            or not _int(receipt.get("cap_bytes"), 1)):
        return result
    m = receipt.get("model_map")
    if (type(m) is not dict or m.get("map_sha256") != binding.map_sha256
            or m.get("architecture") != atlas["architecture"]
            or m.get("topology_status") != "STRUCTURAL_TEMPLATE"
            or m.get("execution_scope") != "STRUCTURAL_FULL_MODEL"
            or not _int(m.get("tensor_count"), atlas["tensor_count"], atlas["tensor_count"])
            or not _int(m.get("macro_nodes"), atlas["macro_count"], atlas["macro_count"])):
        return result
    cap = receipt["cap_bytes"]
    mem = _memory(receipt.get("memory"), cap)
    completion = receipt.get("completion")
    if (mem is None or type(completion) is not dict or not _int(completion.get("tokens_predicted"), 1, 4)
            or not _int(completion.get("tokens_evaluated"), 1, 236)
            or not _int(receipt.get("wall_us"), 1) or not _int(receipt.get("load_ms"))):
        return result
    # Binding applies only to the same owned, cold invocation. No native session ID.
    clean = []
    for e in events:
        if "process_job" in e and _memory(e["process_job"], cap) is None:
            invalid += 1
        else:
            clean.append(e)
    obs = dict(backend_completion_wall_us=receipt["wall_us"],
               backend_load_ms=receipt["load_ms"],
               tokens_predicted=completion["tokens_predicted"],
               tokens_evaluated=completion["tokens_evaluated"],
               os_process_job_memory=mem, callbacks=clean)
    estimates = {}
    diagnostics = receipt.get("diagnostics")
    budget = diagnostics.get("budget") if type(diagnostics) is dict else None
    if type(budget) is dict:
        kv = budget.get("estimated_kv_bytes")
        if (budget.get("estimate_kind") == "FULL_CONTEXT_F16_ENVELOPE"
                and budget.get("backend") == PROVIDER
                and _int(budget.get("context_tokens"), 256, 256)
                and _int(kv, 1)):
            estimates["kv_cache_bytes"] = {"bytes": kv, "kind": "PLAN_ESTIMATE_FULL_CONTEXT_F16"}
    result.update(status="PASS_SCOPED_PARTIAL" if dropped or invalid else "PASS_SCOPED",
                  evidence_class="DIRECT_OWNED_BACKEND" if direct else "SYNTHETIC_CONTRACT_ONLY",
                  real_trace="OBSERVED_SCOPED" if direct else "NOT_RUN",
                  real_dispatches=1 if direct else 0,
                  release="OWNED_JOB_EXIT" if direct else "NOT_STARTED",
                  binding=vars(binding).copy(), observations=obs, estimates=estimates,
                  callback_dropped=dropped, callback_invalid=invalid,
                  observation_scope="ORIGINAL_BACKEND_RESPONSE_AND_WINDOWS_OS_JOB",
                  callback_scope="BOUNDED_SAMPLED_NOT_COMPLETE", cap_bytes=cap)
    # Synthetic test projections never assert physical completion.
    if not direct:
        result["observation_scope"] = "SYNTHETIC_FIXTURE_VALUES_ONLY"
    return result


class _TimedCallbacks:
    """Actual callback-body wall durations; includes timer resolution, excludes
    the recording lock after each handler and backend-side preparation/polling.
    Sum may overlap threads; not a counterfactual end-to-end overhead."""
    def __init__(self, collector):
        self.collector=collector
        self.lock=threading.Lock()
        self.calls=0;self.total_ns=0;self.max_ns=0

    def _call(self, fn, value):
        begin=time.perf_counter_ns()
        try:
            fn(value)
        finally:
            elapsed=max(0,time.perf_counter_ns()-begin)
            with self.lock:
                self.calls+=1;self.total_ns+=elapsed
                self.max_ns=max(self.max_ns,elapsed)

    def phase(self,value):
        self._call(self.collector.phase,value)

    def activity(self,value):
        self._call(self.collector.activity,value)

    def receipt(self):
        with self.lock:
            return dict(handler_calls=self.calls,handler_wall_sum_ns=self.total_ns,
                        handler_wall_max_ns=self.max_ns,scope="MEASURED_CALLBACK_BODY_WALL_SUM_NOT_E2E_DELTA")


def run_local_cpu(binding, archive, model, work_dir, *, authorize=False,
                  project_declared_model=False, measure_callback_cost=False, cap_mib=None):
    """At most one explicitly authorized, existing local CPU model invocation.

    The original engine enforces admission, exact runtime and model identity,
    owned listener/process and release. G11 full reverify is retained. The
    original private cold engine is used for its expected_model guard, which
    the public run_pilot wrapper does not expose. No retries or fallback.
    """
    entered = time.perf_counter_ns()
    if authorize is not True:
        return _empty("NOT_RUN_NOT_AUTHORIZED")
    if cap_mib is not None and (type(cap_mib) is not int or cap_mib!=2048):
        return _empty("HOLD_OBSERVER_CAP")
    if type(project_declared_model) is not bool or type(measure_callback_cost) is not bool:
        return _empty("HOLD_OBSERVER_OPTIONS")
    if type(binding) is not Binding or not binding.valid():
        return _empty("HOLD_BINDING")
    if platform.system() != "Windows" or platform.machine().lower() not in ("amd64", "x86_64"):
        return _empty("NOT_RUN_WINDOWS_X64_REQUIRED")
    try:
        archive, model, work_dir = map(Path, (archive, model, work_dir))
        if not (archive.is_file() and model.is_file() and model.suffix.lower() == ".gguf"
                and work_dir.is_dir()):
            return _empty("NOT_RUN_EXISTING_LOCAL_INPUTS_REQUIRED")
        root = Path(__file__).resolve().parents[3]
        if any(hashlib.sha256((root / p).read_bytes()).hexdigest() != v
               for p, v in SOURCE_PINS.items()):
            return _empty("HOLD_RUNTIME_SOURCE")
        ann = root / "docs" / "ann"
        sys.path.insert(0, str(ann))
        try:
            pilot = importlib.import_module("alpha_pilot")
        finally:
            sys.path.pop(0)
        if (Path(pilot.__file__).resolve() != ann / "alpha_pilot.py"
                or pilot.real.SERVER_SHA != SERVER or pilot.native.ARCHIVE_SHA != ARCHIVE):
            return _empty("HOLD_RUNTIME_SOURCE")
        with Atlas(model, binding.model_sha256, binding.map_sha256,
                   project_declared_model=project_declared_model) as atlas:
            a = atlas.receipt()
            if not _atlas_matches(a, binding):
                return _empty("HOLD_ATLAS")
            hardware, volume = pilot.cpu_identity(pilot.hd.discover(model.resolve().parent),
                                                  pilot.hd.discover(work_dir))
            if (hardware, volume) != (binding.hardware_sha256, binding.volume_sha256):
                return _empty("HOLD_HOST_BINDING")
            atlas.verify_current()
            c = _Collector()
            timed = _TimedCallbacks(c) if measure_callback_cost else None
            callbacks = timed if timed is not None else c
            try:
                request = pilot.CompletionRequest("Reply OK.", role=binding.role,
                                                  output_tokens=4, context_tokens=256,
                                                  threads=2, gpu=False)
                engine = pilot._engine(archive, model, work_dir, persistent=False,
                    authorize=True, policy_dir=None, request=request, expected_model=binding.model_sha256,
                    cap_mib=cap_mib,
                    phase=callbacks.phase, activity=callbacks.activity)
                try:
                    next(engine)
                except StopIteration as end:
                    receipt = end.value
                else:
                    engine.close()
                    c.finish()
                    return _empty("HOLD_UNEXPECTED_RESIDENCY", attempted=True, session=c.session)
                atlas.verify_current()
                cap_verified = cap_mib is None or (type(receipt) is dict and
                            _int(receipt.get("cap_bytes"),cap_mib*1024**2,cap_mib*1024**2))
                report = _project(binding, a, receipt, c, direct=True, verified=cap_verified)
                if report["status"] in ("PASS_SCOPED", "PASS_SCOPED_PARTIAL"):
                    report["observations"]["adapter_end_to_end_ns"] = time.perf_counter_ns()-entered
                    if a.get("declared_type_projection")=="EXACT_MODEL_SAME_HELD_HEADER":
                        report["declared_type_projection"]=a["declared_type_projection"]
                    if timed is not None:
                        report["observations"]["callback_body_timing"]=timed.receipt()
                elif type(receipt) is dict:
                    # Only allowlisted status/reason of the directly returned backend.
                    # Never forward a failed receipt as an admitted observation.
                    reason=receipt.get("reason")
                    if type(reason) is str and re.fullmatch(r"HOLD_[A-Z0-9_]{1,100}",reason):
                        report["backend_hold_reason"]=reason
                    if receipt.get("status") in ("HOLD_PILOT","HOLD_RELEASE_OR_COMPLETION"):
                        report["backend_status"]=receipt["status"]
                    for key in ("requests_inference","real_dispatches"):
                        v=receipt.get(key)
                        if v is None or _int(v,0,1):
                            report["backend_reported_"+key]=v
                    if _int(receipt.get("cap_bytes"),1):
                        report["backend_reported_cap_bytes"]=receipt["cap_bytes"]
                    if receipt.get("release") in ("NOT_STARTED","OWNED_JOB_EXIT","OWNED_PROCESS_EXIT_UNASSIGNED","HOLD_RELEASE_UNCONFIRMED"):
                        report["backend_reported_release"]=receipt["release"]
                return report
            except Exception:
                c.finish()
                return _empty("HOLD_INVOCATION_OR_REVERIFY", attempted=True, session=c.session)
    except Exception:
        return _empty("HOLD_LOCAL_PREFLIGHT")


def run_c17_cpu(binding,brain,work_dir,*,authorize=False,requested_array_bytes=4*1024**2,
                cache_bytes=None,read_ahead_cap=4,project_declared_model=False,
                prompt='ab',limit=3,cancel=None):
    """Explicit G16.2 C17 provider; does not alter the original ANN cold route.
    Lazy import preserves the original dependency-free ANN observer.
    Only the existing authored-fixture scope is admitted; otherwise HOLD.
    """
    from atlas_c17 import run
    return run(binding,brain,work_dir,authorize=authorize,requested_array_bytes=requested_array_bytes,
               cache_bytes=cache_bytes,read_ahead_cap=read_ahead_cap,
               project_declared_model=project_declared_model,prompt=prompt,limit=limit,cancel=cancel)


def overhead():
    """Measured Python callback projection cost only; no ANN dispatch or model."""
    value = {"step": "MODEL_SHA256", "bytes_done": 10, "bytes_total": 20}
    def noop(_):
        pass
    profiles = {}
    for count in (MAX_EVENTS, 2048):
        samples = []
        for _ in range(5):
            a = time.perf_counter_ns()
            for _ in range(count):
                noop(value)
            baseline = time.perf_counter_ns() - a
            c = _Collector()
            a = time.perf_counter_ns()
            for _ in range(count):
                c.activity(value)
            measured = time.perf_counter_ns() - a
            rows, dropped, invalid = c.finish()
            assert len(rows) == MAX_EVENTS and dropped == count - MAX_EVENTS and invalid == 0
            samples.append(dict(baseline_ns=baseline, instrumented_ns=measured,
                                delta_ns=measured-baseline, retained=len(rows), dropped=dropped))
        profiles[str(count)] = dict(callbacks_per_repeat=count, repeats=samples,
            median_delta_ns_per_callback=statistics.median(s["delta_ns"] for s in samples)/count)
    return dict(evidence_class="MEASURED_SYNTHETIC_CALLBACK_MICROBENCH",
                real_trace="NOT_RUN", real_backend_overhead="NOT_RUN", profiles=profiles)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="G12 synthetic callback benchmark only")
    parser.add_argument("--overhead", action="store_true", required=True)
    parser.parse_args()
    print(json.dumps(overhead(), sort_keys=True))
