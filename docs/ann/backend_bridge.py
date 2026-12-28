"""ANN local provider admission bridge, metadata + simulated lifecycle only."""
import argparse
from contextlib import ExitStack
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import uuid

import hardware_governor as h
import model_map as mm
import navigator as n
from cognitive_frames import canonical
import gguf_inspector as gg

SCHEMA = "BCE-ANN-BACKEND-1"
SYNTHETIC = "SYNTHETIC_GGUF"
MAX_RUNTIME = 64 * h.MIB
OPS = ("metadata", "load_simulated", "state", "unload_simulated")
CATALOG = {
    # Source-bound scopes, not a discovery result or live provider capability claims.
    "BCE_C17": {"input": "BCE_BRAIN", "device": "CPU", "scope": "SOURCE_ONLY_HOLD_REFERENCE",
                "status": "HOLD_ORIGINAL_GGUF_UNSUPPORTED"},
    "BCE_HYBRID": {"input": "BCE_BRAIN", "device": "CPU", "scope": "OWNER_ACTIVATION_REQUIRED",
                   "status": "HOLD_ORIGINAL_GGUF_UNSUPPORTED"},
    "BCE_RUST_NATIVE": {"input": "SYMBOLIC", "device": "CPU", "scope": "PUBLIC_EXPERIMENTAL",
                        "status": "HOLD_NEURAL_BACKEND_UNSUPPORTED"},
    "LOCAL_GGUF": {"input": "GGUF_V3_LE", "device": "UNKNOWN", "scope": "UNVERIFIED",
                   "status": "HOLD_PROVIDER_NOT_QUALIFIED"},
    SYNTHETIC: {"input": "GGUF_V3_LE", "device": "SIMULATED_CPU_GPU", "scope": "FIXTURE_ONLY",
                "status": "SYNTHETIC_METADATA_LIFECYCLE_ONLY"},
}


def receipt(status, **extra):
    return dict(schema=SCHEMA, status=status, real_dispatches=0,
                neural_inference="NOT_RUN", physical_qualification="NOT_RUN", **extra)


def catalog():
    return receipt("METADATA_CATALOG_ONLY", providers=CATALOG,
                   authority=False, runtime_discovery="NOT_RUN")


def kv_geometry(stream, size, report):
    """Only numeric attention fields, from the same C13-checked descriptor.
    C13 deliberately skips array contents and Gemma 4 SWA dimensions.
    Replay metadata only when these fields exist. Never change the model map.
    """
    prefix = report["architecture"] + "."
    names = ("block_count", "embedding_length", "attention.head_count",
             "attention.head_count_kv", "attention.key_length", "attention.value_length",
             "attention.key_length_swa", "attention.value_length_swa")
    fields = report["metadata_fields"]
    result = {"arch": report["architecture"]}
    pending = set()
    for name in names:
        key = prefix + name
        if key not in fields:
            continue
        field = fields[key]
        if field["type"] == "UINT32":
            if key in report["architecture_metadata"]:
                result[name] = report["architecture_metadata"][key]
            else:
                pending.add(key)
        elif (name in ("attention.head_count", "attention.head_count_kv")
              and field.get("element_type") == "UINT32" and 0 < field["count"] <= 512):
            pending.add(key)
        else:
            result[name] = None  # present but invalid, never infer from a different field
    if pending:
        stream.seek(0)
        reader = gg.Reader(stream, size)
        gg.require(reader.read(4) == b"GGUF" and reader.unpack("I") == 3
                   and reader.unpack("Q") == report["tensor_count"]
                   and reader.unpack("Q") == report["metadata_count"], "ANN header changed")
        for _ in range(report["metadata_count"]):
            key, kind = reader.name(), reader.unpack("I")
            gg.require(key in fields and gg.TYPES.get(kind) == fields[key]["type"], "ANN field changed")
            if key not in pending:
                reader.value(kind, False)
                continue
            if kind == 9:
                count = fields[key]["count"]
                gg.require(reader.unpack("I") == 4 and reader.unpack("Q") == count, "ANN array changed")
                value = tuple(reader.unpack("I") for _ in range(count))
            else:
                value = reader.value(kind, True)
            result[key[len(prefix):]] = value
            pending.remove(key)
            if not pending:
                break
        gg.require(not pending, "ANN attention metadata changed")
    return result


class HeldFile:
    """Reuse C13 regular-file identity and streamed hashing, keep descriptor until release."""
    def __init__(self, path, *, model=False, runtime_max_bytes=MAX_RUNTIME, progress=None):
        self.path = Path(os.path.abspath(os.fspath(path)))
        self.model = model
        self.progress = progress
        h.require(h.integer(runtime_max_bytes) and 0 < runtime_max_bytes <= gg.MAX_FILE,
                  "HOLD_RUNTIME_SIZE_ENVELOPE")
        self.runtime_max_bytes = runtime_max_bytes
        self.stream = None

    def __enter__(self):
        try:
            self.initial = gg._path_identity(self.path)
            self.stream = os.fdopen(gg._open_regular(self.path), "rb")
            h.require(gg._file_identity(self.stream) == self.initial, "HOLD_SOURCE_CHANGED")
            size = self.initial[2]
            h.require(0 < size <= (gg.MAX_FILE if self.model else self.runtime_max_bytes), "HOLD_FILE_SIZE")
            report = mm._parse_ann_header(self.stream, size) if self.model else None
            if report is not None:
                self.kv_geometry = kv_geometry(self.stream, size, report)
            self.sha256 = self._hash()
            self.check()
            if report is not None:
                self.context_train=report["architecture_metadata"].get(report["architecture"]+".context_length")
                self.has_chat_template="tokenizer.chat_template" in report["metadata_fields"]
                self.has_split_metadata=any(k.startswith("split.") for k in report["metadata_fields"])
                report.update(sha256=self.sha256, hash_status="FULL_SHA256")
                self.model_map = mm._from_inspection(report)
            return self
        except BaseException:
            self.close()
            raise

    def _hash(self):
        if self.progress is None:
            return gg._hash_file(self.stream)
        # Exact same held descriptor, digest, size envelope and EOF checks as C13.
        self.stream.seek(0)
        size=self.initial[2]
        digest=hashlib.sha256();done=0
        self.progress(0,size)
        while done<size:
            chunk=self.stream.read(min(size-done,gg.HASH_CHUNK))
            h.require(bool(chunk),"HOLD_SOURCE_CHANGED")
            digest.update(chunk);done+=len(chunk)
            self.progress(done,size)
        h.require(not self.stream.read(1),"HOLD_SOURCE_CHANGED")
        return digest.hexdigest()

    def check(self, *, full=False):
        h.require(self.stream is not None and not self.stream.closed
                  and gg._file_identity(self.stream) == self.initial == gg._path_identity(self.path),
                  "HOLD_SOURCE_CHANGED")
        if full:
            h.require(self._hash() == self.sha256
                      and gg._file_identity(self.stream) == self.initial == gg._path_identity(self.path),
                      "HOLD_SOURCE_CHANGED")

    def close(self):
        if self.stream is not None:
            self.stream.close()

    def __exit__(self, *_):
        self.close()


class SyntheticBackend(n.SyntheticAdapter):
    """Trusted in-process metadata/simulated state adapter, not an actual runtime."""
    def __init__(self):
        self.session = uuid.uuid4().hex
        self.loaded = None
        self._state_lock = threading.RLock()

    def capabilities(self):
        return dict(protocol=SCHEMA, provider=SYNTHETIC, input_format="GGUF_V3_LE",
                    architectures=("llama",), devices=("CPU","GPU"), operations=OPS,
                    runtime_sha256=n.RT, session=self.session, origin="SYNTHETIC",
                    budget_origin="SYNTHETIC_ENGINE_BUDGET")

    def engine_sample(self, route):
        return dict(self.sample(), scope=route.scope, engine_session=self.session,
                    engine_runtime_sha256=route.runtime_sha256,
                    engine_model_sha256=route.model.source_sha256,
                    engine_map_sha256=route.model.map_sha256, budget_origin="SYNTHETIC_ENGINE_BUDGET")

    def _checked_sample(self, route, session):
        s = self.engine_sample(route)
        h.require(self.session == session and s.get("engine_session") == session
                  and s.get("engine_runtime_sha256") == route.runtime_sha256
                  and s.get("engine_model_sha256") == route.model.source_sha256
                  and s.get("engine_map_sha256") == route.model.map_sha256
                  and s.get("budget_origin") == "SYNTHETIC_ENGINE_BUDGET"
                  and s.get("origin") == n.ORIGIN, "HOLD_ENGINE_BUDGET_BINDING")
        return s

    def routes(self, models, workload):
        # Distinct simulated bridge scope: prior Navigator fixture observations cannot leak in.
        routes = []
        for original in super().routes(models, workload):
            r = replace(original, scope="synthetic-local-bridge-v1")
            routes.append(replace(r, sample=lambda route=r, session=self.session: self._checked_sample(route,session)))
        return routes

    def state(self):
        with self._state_lock:
            return dict(session=self.session, runtime_sha256=n.RT,
                        state="EMPTY" if self.loaded is None else "LOADED_SIMULATED",
                        binding=dict(self.loaded) if self.loaded is not None else None)

    def simulate_load(self, binding):
        with self._state_lock:
            h.require(self.loaded is None, "HOLD_BACKEND_RESIDENT")
            self.loaded = dict(binding)
            return self.state()

    def simulate_unload(self, binding):
        with self._state_lock:
            h.require(self.loaded == binding, "HOLD_BACKEND_BINDING")
            self.loaded = None
            return self.state()

    def execute(self, *_):
        raise ValueError("HOLD_REAL_EXECUTION")


def _lease_binding(plan, session):
    return dict(session=session, lease=plan["lease"], source_sha256=plan["model_sha256"],
                map_sha256=plan["map_sha256"], runtime_sha256=plan["runtime_sha256"],
                strategy_sha256=h.plan_contract_sha256(plan), route=plan["route"])


class LocalBridge:
    """One trusted synthetic provider and one leased source/runtime pair per bridge.

    Real provider admission is deliberately HOLD. No child process, socket or inference.
    """
    def __init__(self, paths, store_folder, runtime_file, expected_runtime_sha256, *, provider, adapter=None):
        h.require(provider == SYNTHETIC, "HOLD_REAL_PROVIDER_NOT_QUALIFIED")
        h.require(h.digest(expected_runtime_sha256), "HOLD_RUNTIME_IDENTITY")
        self.adapter = SyntheticBackend() if adapter is None else adapter
        h.require(isinstance(self.adapter, SyntheticBackend), "HOLD_UNTRUSTED_PROVIDER")
        self.provider = provider
        self.session = self.adapter.session
        h.require(type(self.session) is str and len(self.session) == 32, "HOLD_SESSION_IDENTITY")
        self.runtime_file = runtime_file
        self.expected_runtime = expected_runtime_sha256
        self.nav = n.Navigator(paths, store_folder, self.adapter)
        self.lock = threading.Lock()
        self.state = "IDLE"
        self.plan = None
        self.binding = None
        self.stack = None

    def _negotiate(self, model_map=None, device=None):
        c = self.adapter.capabilities()
        expected = dict(protocol=SCHEMA, provider=self.provider, input_format="GGUF_V3_LE",
                        architectures=("llama",), devices=("CPU","GPU"), operations=OPS,
                        runtime_sha256=self.expected_runtime, session=self.session,
                        origin="SYNTHETIC", budget_origin="SYNTHETIC_ENGINE_BUDGET")
        h.require(c == expected and self.adapter.session == self.session and self.expected_runtime == n.RT
                  and type(c["session"]) is str and len(c["session"]) == 32, "HOLD_CAPABILITY_NEGOTIATION")
        if model_map is not None:
            h.require(model_map["format"] == c["input_format"]
                      and model_map["architecture"] in c["architectures"]
                      and device in c["devices"], "HOLD_CAPABILITY_NEGOTIATION")
        return c

    def _state_matches(self, state, loaded):
        return state == dict(session=self.session, runtime_sha256=self.expected_runtime,
                             state="LOADED_SIMULATED" if loaded else "EMPTY",
                             binding=self.binding if loaded else None)

    def prepare(self, *, mode, role=None, route=None, complexity=None, allowed_routes=None):
        with self.lock:
            if self.state != "IDLE":
                return receipt("HOLD_BRIDGE_OCCUPIED", lifecycle=self.state)
            stack = ExitStack()
            reserved = None
            try:
                self._negotiate()
                h.require(self._state_matches(self.adapter.state(), False), "HOLD_BACKEND_NOT_EMPTY")
                expected_plan = None
                n.select_request(mode, role=role, route=route, complexity=complexity, allowed_routes=allowed_routes)
                if mode in ("auto", "hybrid"):
                    advice = self.nav.advise(complexity) if allowed_routes is None else self.nav.advise(complexity, allowed_routes)
                    if advice["status"] != "ADVICE_ONLY":
                        return receipt(advice["status"], reason=advice)
                    role, route = advice["role"], advice["route"]
                    expected_plan = h.plan_contract_sha256(advice["candidate"])
                    selection = advice["selection_origin"]
                else:
                    selection = "EXPLICIT_MANUAL"
                runtime = stack.enter_context(HeldFile(self.runtime_file))
                h.require(runtime.sha256 == self.expected_runtime, "HOLD_RUNTIME_IDENTITY")
                source = stack.enter_context(HeldFile(self.nav.paths[role], model=True))
                model = h.Model.from_map(source.model_map)
                h.require(model == self.nav.models[role], "HOLD_MODEL_CHANGED")
                selected_device = next((r.device for r in self.nav.governor._routes
                                        if r.name == route and r.role == role), None)
                self._negotiate(source.model_map, selected_device)
                # Same held handles checked immediately before exact route reservation.
                source.check()
                runtime.check()
                plan = self.nav.governor.reserve(mode="manual",role=role,route_name=route,
                                                  workload=self.nav.workload,expected_plan_sha256=expected_plan)
                if plan["status"] != "RESERVED_PLAN_ONLY":
                    return receipt(plan["status"], reason=plan, selection_origin=selection)
                reserved = plan["lease"]
                self.plan = plan
                self.binding = _lease_binding(plan,self.session)
                self.source,self.runtime = source,runtime
                self.stack = stack.pop_all()
                self.state = "RESERVED_SIMULATED"
                reserved = None
                return receipt("RESERVED_SIMULATED", role=role, route=route, selection_origin=selection,
                               source_sha256=model.source_sha256,map_sha256=model.map_sha256,
                               runtime_sha256=runtime.sha256, engine_budget="SYNTHETIC_ONLY",
                               held_handles=True, lifecycle=self.state)
            except (ValueError,OSError,TypeError,KeyError,RuntimeError) as exc:
                return receipt("HOLD_PREPARE", reason=str(exc) if isinstance(exc,ValueError) else type(exc).__name__)
            finally:
                if reserved is not None:
                    self.nav.governor.release(reserved,confirmed_unloaded=True)
                stack.close()

    def load(self):
        with self.lock:
            if self.state != "RESERVED_SIMULATED":
                return receipt("HOLD_LOAD_STATE", lifecycle=self.state)
            try:
                self._negotiate(self.source.model_map,self.plan["device"])
                self.source.check(full=True)
                self.runtime.check(full=True)
                fit = self.nav.governor.revalidate_active(self.plan,self.nav.workload)
                if fit["status"] != "ACTIVE_FIT_ONLY":
                    return receipt(fit["status"], reason=fit, lifecycle=self.state)
                h.require(self._state_matches(self.adapter.state(),False), "HOLD_BACKEND_NOT_EMPTY")
            except Exception:
                return receipt("HOLD_PRE_LOAD", lifecycle=self.state)
            # Once an effect is requested, uncertain outcome blocks any second lease or retry.
            self.state = "UNKNOWN_HOLD"
            try:
                if not self._state_matches(self.adapter.simulate_load(self.binding),True):
                    return receipt("HOLD_LOAD_UNKNOWN",lifecycle=self.state)
                self.state = "LOADED_SIMULATED"
                return receipt("LOADED_SIMULATED", lifecycle=self.state, held_handles=True)
            except Exception:
                return receipt("HOLD_LOAD_UNKNOWN", lifecycle=self.state)

    def unload(self):
        with self.lock:
            if self.state not in ("RESERVED_SIMULATED","LOADED_SIMULATED"):
                return receipt("HOLD_UNLOAD_STATE",lifecycle=self.state)
            previous = self.state
            self.state = "UNKNOWN_HOLD"
            try:
                self._negotiate()
                if previous == "LOADED_SIMULATED":
                    h.require(self._state_matches(self.adapter.state(),True), "HOLD_BACKEND_BINDING")
                    state = self.adapter.simulate_unload(self.binding)
                else:
                    state = self.adapter.state()
                if not self._state_matches(state,False):
                    return receipt("HOLD_UNLOAD_UNKNOWN",lifecycle=self.state)
                released = self.nav.governor.release(self.plan["lease"],confirmed_unloaded=True)
                if released["status"] != "RELEASED_LOGICAL":
                    return receipt("HOLD_UNLOAD_UNKNOWN",lifecycle=self.state)
                self.stack.close()
                self.stack,self.plan,self.binding = None,None,None
                self.state = "IDLE"
                return receipt("RELEASED_SIMULATED",lifecycle=self.state,held_handles=False)
            except Exception:
                return receipt("HOLD_UNLOAD_UNKNOWN",lifecycle=self.state)

    def reconcile_empty(self):
        """Explicit metadata-only recovery; no retry/load/unload, exact empty proof required."""
        with self.lock:
            if self.state != "UNKNOWN_HOLD":
                return receipt("HOLD_RECONCILE_STATE",lifecycle=self.state)
            try:
                self._negotiate()
                if not self._state_matches(self.adapter.state(),False):
                    return receipt("HOLD_BACKEND_NOT_EMPTY",lifecycle=self.state)
                if self.nav.governor.release(self.plan["lease"],confirmed_unloaded=True)["status"] != "RELEASED_LOGICAL":
                    return receipt("HOLD_UNLOAD_UNKNOWN",lifecycle=self.state)
                self.stack.close()
                self.stack,self.plan,self.binding = None,None,None
                self.state = "IDLE"
                return receipt("RECONCILED_SIMULATED_EMPTY",lifecycle=self.state,held_handles=False)
            except Exception:
                return receipt("HOLD_RECONCILE_UNKNOWN",lifecycle=self.state)

    def generate(self):
        return receipt("HOLD_REAL_EXECUTION",lifecycle=self.state)


class OwnedLocalBridge:
    """Production boundary for the one qualified-scope CPU provider.
    The legacy LocalBridge remains simulation-only and is never selected here.
    """
    def generate(self, archive, model, work_dir, *, request, cancel, policy_dir=None, emit=None, phase=None, activity=None):
        # Lazy import avoids the existing pilot -> HeldFile dependency cycle.
        import alpha_pilot
        return alpha_pilot.run_pilot(archive,model,work_dir,authorize=True,
                     request=request,cancel=cancel,policy_dir=policy_dir,emit=emit,phase=phase,activity=activity)



def metadata_probe(path, full_hash=False):
    m = mm.build_map(path,full_hash=full_hash)
    return receipt("METADATA_ONLY",fingerprint_status=m["fingerprint_status"],source_sha256=m["source_sha256"],
                   map_sha256=m["map_sha256"],architecture=m["architecture"],topology_status=m["topology_status"],
                   tensor_count=len(m["tensors"]),backend_admission="NOT_ADMITTED")


def runtime_probe(path, expected_sha256, provider):
    """Metadata-only comparison with an owner-supplied runtime artifact digest."""
    h.require(provider in CATALOG and h.digest(expected_sha256), "HOLD_RUNTIME_IDENTITY")
    with HeldFile(path) as runtime:
        h.require(runtime.sha256 == expected_sha256, "HOLD_RUNTIME_IDENTITY")
        return receipt("METADATA_RUNTIME_MATCH",provider=provider,runtime_sha256=runtime.sha256,
                       artifact_bytes=runtime.initial[2],backend_admission="NOT_ADMITTED",
                       provider_status=CATALOG[provider]["status"])


def demo(folder):
    with tempfile.TemporaryDirectory(prefix="bce-ann-bridge-") as temp:
        paths = n.fixture_paths(temp)
        artifact = Path(temp)/"runtime.json"
        artifact.write_bytes(canonical(["ANN-SYNTHETIC-V1"]))
        bridge = LocalBridge(paths,folder,artifact,n.RT,provider=SYNTHETIC)
        prepared = bridge.prepare(mode="auto",complexity="simple")
        h.require(prepared["status"] == "RESERVED_SIMULATED","HOLD_DEMO_PREPARE")
        loaded = bridge.load()
        h.require(loaded["status"] == "LOADED_SIMULATED","HOLD_DEMO_LOAD")
        blocked = bridge.prepare(mode="manual",role="Complex",route="Complex-CPU")
        executed = bridge.generate()
        unloaded = bridge.unload()
        h.require(blocked["status"] == "HOLD_BRIDGE_OCCUPIED" and executed["status"] == "HOLD_REAL_EXECUTION"
                  and unloaded["status"] == "RELEASED_SIMULATED","HOLD_DEMO_LIFECYCLE")
        return receipt("SYNTHETIC_BRIDGE_COMPLETE",prepared=prepared,loaded=loaded,
                       second_model=blocked,generation=executed,unloaded=unloaded)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("catalog","probe","probe-runtime","demo"))
    parser.add_argument("--provider",choices=tuple(CATALOG))
    parser.add_argument("--model",type=Path)
    parser.add_argument("--full-hash",action="store_true")
    parser.add_argument("--runtime-artifact",type=Path)
    parser.add_argument("--expected-runtime-sha256")
    parser.add_argument("--store-dir",type=Path)
    parser.add_argument("--synthetic",action="store_true")
    a=parser.parse_args(argv)
    try:
        if a.command=="catalog":
            h.require(not any((a.provider,a.model,a.full_hash,a.store_dir,a.synthetic,a.runtime_artifact,a.expected_runtime_sha256)),"invalid catalog arguments")
            r=catalog()
        elif a.command=="probe":
            h.require(a.model is not None and not any((a.provider,a.store_dir,a.synthetic,a.runtime_artifact,a.expected_runtime_sha256)),"invalid metadata probe")
            r=metadata_probe(a.model,a.full_hash)
        elif a.command=="probe-runtime":
            h.require(a.runtime_artifact is not None and a.expected_runtime_sha256 is not None
                      and a.provider is not None and not any((a.model,a.full_hash,a.store_dir,a.synthetic)),
                      "invalid runtime probe")
            r=runtime_probe(a.runtime_artifact,a.expected_runtime_sha256,a.provider)
        else:
            h.require(a.synthetic and a.provider==SYNTHETIC and a.store_dir is not None
                      and not any((a.model,a.full_hash,a.runtime_artifact,a.expected_runtime_sha256)),"HOLD_REAL_PROVIDER_NOT_QUALIFIED")
            r=demo(a.store_dir)
        print(json.dumps(r,sort_keys=True,ensure_ascii=True,allow_nan=False))
        return 0
    except (ValueError,OSError,TypeError,KeyError) as exc:
        print(json.dumps(receipt("HOLD_BRIDGE",reason=str(exc) if isinstance(exc,ValueError) else type(exc).__name__)))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
