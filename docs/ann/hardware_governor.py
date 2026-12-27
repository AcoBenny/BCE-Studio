"""ANN v1 exact hardware planning and logical single-residency guard, no dispatch."""
from dataclasses import dataclass
from pathlib import Path
import re
import sys
import threading
import uuid

_RACA = Path(__file__).resolve().parents[2] / "research/bce-executable-memory/BCE-RACA"
sys.path.insert(0, str(_RACA))
try:
    from cog004_resources import Backend, Router, margins, integer, number, GIB, MIB
    from cognitive_frames import identity
finally:
    sys.path.pop(0)
from model_map import SCHEMA

ROLES = ("Rapid", "Mediu", "Complex")
COMPLEXITY = {"simple": "Rapid", "medium": "Mediu", "complex": "Complex"}
MAX_CACHE = 16 * MIB
MAX_PREFETCH = 8 * MIB
PLAN_SCHEMA = "BCE-ANN-HARDWARE-1"
SCOPE_FIELDS = ("model_sha256", "map_sha256", "runtime_sha256", "hardware_sha256",
                "volume_sha256", "workload_id")
ROUTE_FIELDS = ("route", "scope", "device", "schedule", "need_bytes", "resident_bytes",
                "io_policy", "cache_bytes", "prefetch_bytes", "planned_moves")


def plan_contract_sha256(plan):
    """Same execution-relevant binding as persistent policy, excluding origin/lease."""
    return identity({k: plan[k] for k in SCOPE_FIELDS + ROUTE_FIELDS +
                     ("role", "prompt_tokens", "output_tokens")})


def route_allowlist(value):
    require(type(value) in (tuple, list) and 1 <= len(value) <= 16
            and all(type(x) is str and 0 < len(x) <= 128 for x in value)
            and len(set(value)) == len(value), "invalid hybrid route allowlist")
    return frozenset(value)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None


@dataclass(frozen=True)
class Model:
    source_sha256: str
    map_sha256: str
    file_bytes: int
    operators: tuple
    # Binding scope, not a claim that the original model is executable.
    @classmethod
    def from_map(cls, model_map):
        require(model_map.get("schema") == SCHEMA
                and model_map.get("fingerprint_status") == "FULL_SHA256"
                and model_map.get("topology_status") == "STRUCTURAL_TEMPLATE"
                and model_map.get("runtime_status") == "NOT_ADMITTED", "HOLD_MODEL_MAP")
        body = dict(model_map)
        sha = body.pop("map_sha256", None)
        require(digest(sha) and digest(body.get("source_sha256"))
                and identity(body) == sha, "HOLD_MAP_IDENTITY")
        require(integer(body["file_bytes"]) and body["file_bytes"] > 0, "HOLD_FILE_SIZE")
        seen, refs, operators = set(), set(), []
        for n in body["macro"]:
            require(type(n["id"]) is str and n["id"] not in seen
                    and set(n["depends_on"]) <= seen, "HOLD_DEPENDENCY_COVERAGE")
            require(set(n["tensors"]) <= body["tensors"].keys(), "HOLD_TENSOR_COVERAGE")
            seen.add(n["id"])
            refs.update(n["tensors"])
            operators.append(n["id"])
        require(operators and refs == body["tensors"].keys(), "HOLD_TENSOR_COVERAGE")
        return cls(body["source_sha256"], sha, body["file_bytes"], tuple(operators))


@dataclass(frozen=True)
class Workload:
    # Explicit caller-supplied workload identity; no prompt or speculative classifier.
    id: str
    prompt_tokens: int
    output_tokens: int

    def valid(self):
        return (digest(self.id) and integer(self.prompt_tokens) and self.prompt_tokens > 0
                and integer(self.output_tokens) and self.output_tokens > 0)


@dataclass(frozen=True)
class Route:
    name: str
    role: str
    model: Model
    runtime_sha256: str
    hardware_sha256: str
    volume_sha256: str
    scope: str
    workload: Workload
    device: str
    # Complete ordered macro schedule, one device per node; no pruning.
    schedule: tuple
    # Incremental worst-case RAM, commit, VRAM, new storage. Cold residency only.
    need: tuple
    # RAM, VRAM, existing source storage placement (not additional disk allocation).
    resident: tuple
    io_policy: str
    cache_bytes: int
    prefetch_bytes: int
    compute_ms: float | None
    verify_ms: float | None
    moves: tuple
    admitted: bool
    sample: object

    def validate(self):
        require(type(self.name) is str and 0 < len(self.name) <= 128 and self.role in ROLES
                and type(self.model) is Model and digest(self.model.source_sha256)
                and digest(self.model.map_sha256) and integer(self.model.file_bytes)
                and self.model.file_bytes > 0 and self.model.operators
                and len(set(self.model.operators)) == len(self.model.operators)
                and all(type(n) is str for n in self.model.operators)
                and all(digest(x) for x in (self.runtime_sha256, self.hardware_sha256, self.volume_sha256))
                and type(self.scope) is str and 0 < len(self.scope) <= 256
                and type(self.workload) is Workload and self.workload.valid()
                and self.device in ("CPU", "GPU", "HYBRID")
                and type(self.admitted) is bool and callable(self.sample), "invalid route descriptor")
        require(type(self.schedule) is tuple and all(type(x) is tuple and len(x) == 2 for x in self.schedule)
                and tuple(x[0] for x in self.schedule) == self.model.operators
                and {x[1] for x in self.schedule} == ({"CPU", "GPU"} if self.device == "HYBRID" else {self.device}),
                "HOLD_DEPENDENCY_COVERAGE")
        require(type(self.need) is tuple and len(self.need) == 4 and type(self.resident) is tuple
                and len(self.resident) == 3 and all(integer(x) for x in self.need + self.resident),
                "invalid allocation descriptor")
        ram, commit, vram, _ = self.need
        rram, rvram, source = self.resident
        require(ram >= rram and commit >= ram and vram >= rvram and source >= self.model.file_bytes
                and ram > 0 and (vram == rvram == 0 if self.device == "CPU" else vram > 0 and rvram > 0),
                "HOLD_COLD_RESIDENCY_ACCOUNTING")
        require(self.io_policy in ("DIRECT_SLICES", "RESIDENT") and integer(self.cache_bytes)
                and integer(self.prefetch_bytes) and self.cache_bytes <= MAX_CACHE
                and self.prefetch_bytes <= MAX_PREFETCH
                and rram + self.cache_bytes + self.prefetch_bytes <= ram
                and (self.io_policy == "DIRECT_SLICES" or (self.prefetch_bytes == 0
                     and rram + rvram >= self.model.file_bytes)),
                "HOLD_ELRAM_BUDGET")
        require(type(self.moves) is tuple and all(type(x) is tuple and len(x) == 5 for x in self.moves),
                "invalid transfer descriptor")
        self.backend(lambda: {}).estimate()

    def backend(self, sample):
        # COG004 fit/estimate reused; any accidental invoke is refused.
        def blocked():
            raise RuntimeError("planning only")
        return Backend(self.name, "model", identity([self.model.source_sha256,
                       self.model.map_sha256, self.runtime_sha256]), self.scope, self.device,
                       dict(zip(("ram", "commit", "vram", "storage"), self.need)),
                       dict(zip(("RAM", "VRAM", "STORAGE"), self.resident)),
                       self.compute_ms, self.verify_ms, self.moves, self.admitted, blocked, sample)


def fit_route(route, hardware_sha256):
    """One coherent sample, then COG004 reserve/freshness/engine-scope checks."""
    if not route.admitted:
        return False, "NOT_ADMITTED", None
    try:
        s = dict(route.sample())
        if s.get("hardware_sha256") != hardware_sha256 or s.get("volume_sha256") != route.volume_sha256:
            return False, "HOLD_HARDWARE_OR_VOLUME_SCOPE", None
        if (not integer(s.get("ram_total")) or s["ram_total"] <= 0
                or not integer(s.get("ram")) or s["ram"] > s["ram_total"]
                or (s.get("storage_medium") not in ("SSD", "HDD")
                    and not (s.get("storage_medium")=="UNKNOWN" and route.device=="CPU"
                             and re.fullmatch(r"llama\.cpp-b13667-Windows-CPU-job-product-v3/(256|512|1024|2048|4096)/[1-8]/[a-f0-9]{64}",route.scope)
                             and route.io_policy=="RESIDENT" and route.need[3]==0
                             and route.cache_bytes==route.prefetch_bytes==0))):
            return False, "HOLD_RAM_OR_STORAGE_UNKNOWN", None
        if route.device != "CPU" and (not integer(s.get("vram_total"))
                or s["vram_total"] <= 0 or not integer(s.get("vram"))
                or s["vram"] > s["vram_total"]):
            return False, "HOLD_VRAM_TOTAL_UNKNOWN", None
        if route.device != "CPU" and s.get("vram_memory_kind") != "DEDICATED":
            return False, "HOLD_SHARED_OR_UNKNOWN_GPU_MEMORY", None
        b = route.backend(lambda: s)
        fit, reason, _ = Router((b,)).fit(b)
        return fit, reason, s
    except Exception as exc:  # trusted sample failure is a HOLD, never a fallback after selection
        reason=str(exc)
        return False, reason if reason in ("HOLD_VOLUME_CHANGED","HOLD_WORK_STORAGE","HOLD_HOST_MEMORY") else "HOLD_INVALID_SAMPLE", None


class Governor:
    """Trusted in-process routes only. Single-process logical reservation, not allocator."""
    def __init__(self, models, routes, hardware_sha256, *, partial=False):
        require(type(partial) is bool and digest(hardware_sha256)
                and (bool(models) and set(models) <= set(ROLES) if partial else set(models) == set(ROLES))
                and all(type(m) is Model for m in models.values()), "invalid role configuration")
        self._models = dict(models)
        self._hardware = hardware_sha256
        self._routes = tuple(routes)
        require(len(self._routes) <= 16 and all(type(r) is Route for r in self._routes)
                and len({r.name for r in self._routes}) == len(self._routes), "invalid route roster")
        for r in self._routes:
            r.validate()
            require(r.role in self._models and r.model == self._models[r.role] and r.hardware_sha256 == self._hardware,
                    "HOLD_ROUTE_BINDING")
        self._lock = threading.Lock()
        self._active = None

    def _fit(self, route):
        return fit_route(route, self._hardware)

    @staticmethod
    def _hold(status, **extra):
        return dict(schema=PLAN_SCHEMA, status=status, dispatches=0, **extra)

    def _candidates(self, role, workload, route_name=None, allowed=None):
        rejected, fitted = {}, []
        for r in self._routes:
            if r.role != role or r.workload != workload or (route_name is not None and r.name != route_name):
                continue
            if allowed is not None and r.name not in allowed:
                continue
            ok, reason, sample = self._fit(r)
            if ok:
                fitted.append((r, r.backend(lambda: {}).estimate(), sample))
            else:
                rejected[r.name] = reason
        return fitted, rejected

    @staticmethod
    def _choice(fitted):
        known = [x for x in fitted if x[1] is not None]
        return min(known, key=lambda x: (x[1], x[0].name)) if known else (
            fitted[0] if len(fitted) == 1 else None)

    def _plan(self, r, score, sample, fitted, rejected, mode, lease):
        workload = r.workload
        b = r.backend(lambda: {})
        return dict(schema=PLAN_SCHEMA, status="RESERVED_PLAN_ONLY" if lease else "CANDIDATE_PLAN_ONLY",
                    dispatches=0, mode=mode, role=r.role, route=r.name, lease=lease, device=r.device,
                    model_sha256=r.model.source_sha256, map_sha256=r.model.map_sha256,
                    runtime_sha256=r.runtime_sha256, hardware_sha256=r.hardware_sha256,
                    volume_sha256=r.volume_sha256, scope=r.scope, workload_id=workload.id,
                    prompt_tokens=workload.prompt_tokens, output_tokens=workload.output_tokens,
                    schedule=r.schedule, need_bytes=b.need_bytes, resident_bytes=b.resident_bytes,
                    io_policy=r.io_policy, planned_moves=r.moves,
                    cache_bytes=r.cache_bytes, prefetch_bytes=r.prefetch_bytes,
                    estimate_ms=score, estimate_origin="DECLARED_NOT_MEASURED",
                    candidate_estimates={x.name: v for x, v, _ in fitted},
                    sample_at=sample["at"], margins=margins(sample, True)[0], rejected=rejected,
                    runtime_status="NOT_DISPATCHED", physical_residency="NOT_VERIFIED")

    def preview(self, *, complexity, workload, allowed_routes=None):
        """Read-only auto candidates; no logical reservation or lease is created."""
        require(type(workload) is Workload and workload.valid() and complexity in COMPLEXITY,
                "invalid preview request")
        role = COMPLEXITY[complexity]
        allowed = None if allowed_routes is None else route_allowlist(allowed_routes)
        with self._lock:
            if self._active is not None:
                return self._hold("HOLD_RESIDENT_ACTIVE", active_role=self._active[1])
            fitted, rejected = self._candidates(role, workload, allowed=allowed)
            if not fitted:
                return self._hold("HOLD_NO_ROUTE", role=role, rejected=rejected)
            if len({r.runtime_sha256 for r, _, _ in fitted}) != 1:
                return self._hold("HOLD_RUNTIME_AMBIGUOUS", role=role, rejected=rejected)
            baseline = self._choice(fitted)
            return dict(schema=PLAN_SCHEMA, status="CANDIDATES_ONLY", dispatches=0, role=role,
                        baseline_route=baseline[0].name if baseline else None, rejected=rejected,
                        candidates=[self._plan(r, score, sample, fitted, rejected, "hybrid" if allowed else "auto", None)
                                    for r, score, sample in fitted])

    def reserve(self, *, mode, workload, role=None, route_name=None, complexity=None, expected_plan_sha256=None):
        """Select then recheck once; reservation blocks another model until trusted release."""
        require(type(workload) is Workload and workload.valid(), "invalid workload")
        require(mode in ("manual", "auto"), "invalid mode")
        require(expected_plan_sha256 is None or (mode == "manual" and digest(expected_plan_sha256)),
                "invalid expected plan binding")
        if mode == "manual":
            require(role in ROLES and type(route_name) is str and complexity is None,
                    "manual requires exact role and route")
        else:
            require(complexity in COMPLEXITY and role is None and route_name is None,
                    "auto requires explicit caller complexity, no implicit fallback")
            role = COMPLEXITY[complexity]
        with self._lock:
            if self._active is not None:
                return self._hold("HOLD_RESIDENT_ACTIVE", active_role=self._active[1])
            fitted, rejected = self._candidates(role, workload, route_name)
            if not fitted:
                return self._hold("HOLD_NO_ROUTE", role=role, rejected=rejected)
            if len({r.runtime_sha256 for r, _, _ in fitted}) != 1:
                return self._hold("HOLD_RUNTIME_AMBIGUOUS", role=role, rejected=rejected)
            chosen = self._choice(fitted)
            if chosen is None:
                return self._hold("HOLD_NO_COMPARABLE_ROUTE", role=role, rejected=rejected)
            r, score, _ = chosen
            ok, reason, sample = self._fit(r)
            if not ok:
                return self._hold("HOLD_PRE_RESERVATION", role=role, route=r.name, reason=reason,
                                  rejected=rejected)
            candidate = self._plan(r, score, sample, fitted, rejected, mode, None)
            if expected_plan_sha256 is not None and plan_contract_sha256(candidate) != expected_plan_sha256:
                return self._hold("HOLD_STRATEGY_CHANGED", role=role, route=r.name, rejected=rejected)
            lease = uuid.uuid4().hex
            result = dict(candidate, status="RESERVED_PLAN_ONLY", lease=lease)
            self._active = (lease, role, plan_contract_sha256(result))
            return result

    def revalidate_active(self, plan, workload):
        """Current exact logical lease and fresh same-route engine-budget fit; no dispatch."""
        with self._lock:
            if (self._active is None or plan.get("status") != "RESERVED_PLAN_ONLY"
                    or plan.get("lease") != self._active[0]
                    or plan_contract_sha256(plan) != self._active[2]):
                return self._hold("HOLD_ACTIVE_BINDING")
            route = next((r for r in self._routes if r.name == plan["route"]
                          and r.role == plan["role"] and r.workload == workload), None)
            if route is None:
                return self._hold("HOLD_ACTIVE_BINDING")
            ok, reason, sample = self._fit(route)
            if not ok:
                return self._hold("HOLD_ACTIVE_BUDGET", reason=reason)
            candidate = self._plan(route, route.backend(lambda: {}).estimate(), sample,
                                   [], {}, plan["mode"], None)
            if plan_contract_sha256(candidate) != self._active[2]:
                return self._hold("HOLD_ACTIVE_BINDING")
            return dict(schema=PLAN_SCHEMA, status="ACTIVE_FIT_ONLY", dispatches=0)

    def release(self, lease, *, confirmed_unloaded):
        """Caller is trusted host; simulation acknowledgement only, not a physical probe."""
        with self._lock:
            if self._active is None or self._active[0] != lease or confirmed_unloaded is not True:
                return self._hold("HOLD_RELEASE_UNCONFIRMED")
            self._active = None
            return dict(schema=PLAN_SCHEMA, status="RELEASED_LOGICAL", dispatches=0)
