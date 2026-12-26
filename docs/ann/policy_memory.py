"""Bounded local SSD-first policy observations. Advisory metadata, never dispatch authority."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import time

from hardware_governor import (PLAN_SCHEMA, ROLES, SCOPE_FIELDS, ROUTE_FIELDS, digest, identity,
                               margins, integer, number)
from cog004_resources import MAX_RECORD
from cognitive_frames import canonical

SCHEMA = "BCE-ANN-POLICY-1"
MAX_ENTRIES = 64
MAX_SAMPLES = 8
ORIGINS = ("SYNTHETIC", "MEASURED")
METRICS = ("wall_us", "read_bytes", "peak_ram_bytes", "peak_vram_bytes")



def require(ok, message):
    if not ok:
        raise ValueError(message)


def scope_binding(fields, origin):
    """Exact prospective scope, not an observation or admission authority."""
    require(origin in ORIGINS and fields.get("role") in ROLES
            and all(digest(fields.get(k)) for k in SCOPE_FIELDS)
            and all(integer(fields.get(k)) and fields[k] > 0
                    for k in ("prompt_tokens", "output_tokens")), "invalid policy scope")
    scope = {k: fields[k] for k in SCOPE_FIELDS}
    scope.update(role=fields["role"], prompt_tokens=fields["prompt_tokens"],
                 output_tokens=fields["output_tokens"], origin=origin)
    return scope


def binding(plan, origin):
    """Trusted Governor plan input only; no raw prompts, names, scopes or leases persisted."""
    require(origin in ORIGINS and plan.get("schema") == PLAN_SCHEMA
            and plan.get("status") in ("RESERVED_PLAN_ONLY", "CANDIDATE_PLAN_ONLY") and plan.get("dispatches") == 0
            and plan.get("role") in ROLES and all(digest(plan.get(k)) for k in SCOPE_FIELDS)
            and all(integer(plan.get(k)) and plan[k] > 0 for k in ("prompt_tokens", "output_tokens"))
            and ((plan["status"] == "RESERVED_PLAN_ONLY" and type(plan.get("lease")) is str
                  and len(plan["lease"]) == 32) or (plan["status"] == "CANDIDATE_PLAN_ONLY"
                  and plan.get("lease") is None))
            and all(k in plan for k in ROUTE_FIELDS), "invalid trusted plan binding")
    scope = scope_binding(plan, origin)
    route_sha = identity({k: plan[k] for k in ROUTE_FIELDS})
    key = identity([scope, route_sha])
    return scope, route_sha, key


def _metrics(value):
    return (set(value) == set(METRICS) and integer(value["wall_us"]) and value["wall_us"] > 0
            and all(value[k] is None or integer(value[k]) for k in METRICS[1:]))


def _ordinary(st):
    return stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and not (getattr(st, "st_file_attributes", 0) & 0x400)


def _signature(st):
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def _empty():
    return {"schema": SCHEMA, "sequence": 0, "records": {}}


def _encode(body):
    return canonical({"body": body, "sha256": identity(body)})


def _decode(raw):
    require(0 < len(raw) <= MAX_RECORD, "HOLD_STORE_SIZE")
    try:
        envelope = json.loads(raw)
        body = envelope["body"]
        require(_encode(body) == raw and envelope["sha256"] == identity(body), "HOLD_STORE_DIGEST")
        require(set(body) == {"schema", "sequence", "records"} and body["schema"] == SCHEMA
                and integer(body["sequence"]) and type(body["records"]) is dict
                and len(body["records"]) <= MAX_ENTRIES, "HOLD_STORE_SCHEMA")
        seen = set()
        for key, r in body["records"].items():
            scope = r["scope"]
            require(set(r) == {"scope", "route_sha256", "updated", "samples"}
                    and set(scope) == set(SCOPE_FIELDS) | {"role", "prompt_tokens", "output_tokens", "origin"}
                    and all(digest(scope[k]) for k in SCOPE_FIELDS)
                    and scope["role"] in ROLES and scope["origin"] in ORIGINS
                    and all(integer(scope[k]) and scope[k] > 0 for k in ("prompt_tokens", "output_tokens"))
                    and digest(r["route_sha256"]) and key == identity([scope, r["route_sha256"]])
                    and integer(r["updated"]) and 0 < r["updated"] <= body["sequence"]
                    and r["updated"] not in seen and type(r["samples"]) is list
                    and 1 <= len(r["samples"]) <= MAX_SAMPLES, "HOLD_RECORD_SCHEMA")
            seen.add(r["updated"])
            events = set()
            for item in r["samples"]:
                require(set(item) == {"event_sha256", "metrics"} and digest(item["event_sha256"])
                        and item["event_sha256"] not in events and _metrics(item["metrics"]), "HOLD_SAMPLE_SCHEMA")
                events.add(item["event_sha256"])
        return body
    except (KeyError, TypeError, UnicodeError, RecursionError, OverflowError) as exc:
        raise ValueError("HOLD_STORE_SCHEMA") from exc


class PolicyMemory:
    """One canonical bounded snapshot, disposable RAM front, private owner directory.

    Advisory cooperating-writer lock. Not a hostile-filesystem security boundary.
    No model/prompt/tensor data, and no new DB or project ledger.
    """
    def __init__(self, folder, store_volume_sha256, *, cache_cap=MAX_RECORD):
        p = Path(folder)
        require(p.is_dir() and not p.is_symlink() and not getattr(p, "is_junction", lambda: False)()
                and digest(store_volume_sha256) and integer(cache_cap) and cache_cap <= MAX_RECORD,
                "invalid private store configuration")
        self.folder = p.resolve()
        self.volume = store_volume_sha256
        self.cache_cap = cache_cap
        self.path = self.folder / "ann-policy.json"
        self.stage = self.folder / "ann-policy.stage"
        self.lock_path = self.folder / "ann-policy.lock"
        self._hot = None

    def _budget(self, snapshot, write=False):
        require(snapshot.get("storage_medium") == "SSD" and snapshot.get("volume_sha256") == self.volume
                and number(snapshot.get("at")) and 0 <= time.monotonic() - snapshot["at"] <= 2,
                "HOLD_STORE_SCOPE")
        margin, floors = margins(snapshot)
        if margin["ram"] is None or margin["ram"] < MAX_RECORD * 4:
            self._hot = None
            raise ValueError("HOLD_STORE_RAM")
        if write:
            require(margin["storage"] is not None and snapshot["storage"] >= floors["storage"] + 2 * MAX_RECORD,
                    "HOLD_STORE_DISK")
        return min(self.cache_cap, margin["ram"])

    @contextmanager
    def _locked(self):
        flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        fd = os.open(self.lock_path, flags, 0o600)
        locked = False
        try:
            require(_ordinary(os.fstat(fd)) and _signature(os.fstat(fd)) == _signature(self.lock_path.lstat())
                    and os.fstat(fd).st_size <= 1, "HOLD_LOCK_FILE")
            if os.name == "nt":
                import msvcrt
                if os.fstat(fd).st_size == 0:
                    os.write(fd, b"0")
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            locked = True
            # A stage is never promoted after interruption. Only the committed file is authoritative.
            try:
                st = self.stage.lstat()
            except FileNotFoundError:
                pass
            else:
                require(_ordinary(st), "HOLD_STAGE_FILE")
                self.stage.unlink()
            yield
        finally:
            if locked:
                if os.name == "nt":
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    def _read(self, cap):
        try:
            st = self.path.lstat()
        except FileNotFoundError:
            self._hot = None
            return _empty(), "EMPTY", 0
        require(_ordinary(st) and 0 < st.st_size <= MAX_RECORD, "HOLD_STORE_FILE")
        sig = _signature(st)
        if self._hot and self._hot[0] == sig and len(self._hot[1]) <= cap:
            raw = self._hot[1]
            return _decode(raw), "RAM", 0
        self._hot = None
        fd = os.open(self.path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
        with os.fdopen(fd, "rb") as f:
            require(_signature(os.fstat(f.fileno())) == sig, "HOLD_STORE_CHANGED")
            raw = f.read(MAX_RECORD + 1)
            require(_signature(os.fstat(f.fileno())) == sig == _signature(self.path.lstat())
                    and len(raw) == st.st_size, "HOLD_STORE_CHANGED")
        body = _decode(raw)
        if len(raw) <= cap:
            self._hot = (sig, raw)
        return body, "STORAGE", len(raw)

    def _write(self, body):
        raw = _encode(body)
        require(len(raw) <= MAX_RECORD, "HOLD_STORE_SIZE")
        _decode(raw)
        self._hot = None
        fd = os.open(self.stage, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.replace(self.stage, self.path)
        if os.name != "nt":
            fd = os.open(self.folder, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        # Read next time from the committed snapshot rather than treating in-memory write as a cold read.
        return len(raw)

    def _current_scope(self, plan, snapshot):
        require(plan["hardware_sha256"] == snapshot.get("hardware_sha256")
                and plan["volume_sha256"] == snapshot.get("volume_sha256") == self.volume,
                "HOLD_POLICY_HARDWARE_OR_VOLUME_CHANGED")

    def lookup(self, plan, origin, snapshot):
        self._current_scope(plan, snapshot)
        _, _, key = binding(plan, origin)
        cap = self._budget(snapshot)
        with self._locked():
            body, tier, reads = self._read(cap)
        item = body["records"].get(key)
        return {"status": "HIT" if item else "MISS", "strategy_sha256": key,
                "entry": item, "tier": tier, "storage_read_bytes": reads,
                "ram_cached_bytes": len(self._hot[1]) if self._hot else 0, "authority": False}

    def observe(self, plan, receipt, snapshot):
        """Explicit completed/equivalent trusted receipt; reservation alone never an observation."""
        require(type(receipt) is dict and set(receipt) == {"lease", "strategy_sha256", "origin",
                "status", "exact_equivalent", "metrics"}, "invalid observation fields")
        scope, route_sha, key = binding(plan, receipt["origin"])
        require(plan["status"] == "RESERVED_PLAN_ONLY" and receipt["status"] == "COMPLETE"
                and receipt["exact_equivalent"] is True
                and receipt["lease"] == plan["lease"] and receipt["strategy_sha256"] == key
                and _metrics(receipt["metrics"]), "HOLD_OBSERVATION")
        self._current_scope(plan, snapshot)
        event = identity([plan["lease"], key])
        cap = self._budget(snapshot, True)
        with self._locked():
            body, _, _ = self._read(cap)
            records = body["records"]
            r = records.get(key, {"scope": scope, "route_sha256": route_sha, "updated": 0, "samples": []})
            if any(x["event_sha256"] == event for x in r["samples"]):
                return {"status": "DUPLICATE_RETAINED_EVENT", "strategy_sha256": key, "authority": False}
            body["sequence"] += 1
            r["updated"] = body["sequence"]
            r["samples"] = (r["samples"] + [{"event_sha256": event, "metrics": dict(receipt["metrics"])}])[-MAX_SAMPLES:]
            records[key] = r
            evicted = 0
            while len(records) > MAX_ENTRIES or len(_encode(body)) > MAX_RECORD:
                oldest = min(records, key=lambda k: records[k]["updated"])
                require(oldest != key, "HOLD_ENTRY_TOO_LARGE")
                del records[oldest]
                evicted += 1
            written = self._write(body)
        return {"status": "OBSERVED", "strategy_sha256": key, "samples": len(r["samples"]),
                "evicted": evicted, "store_bytes": written, "authority": False}

    def invalidate(self, plan, origin, snapshot, *, whole_scope=False):
        """Explicit stale exact strategy or exact former scope only; unrelated entries retained."""
        require(type(whole_scope) is bool, "invalid invalidation mode")
        scope, _, key = binding(plan, origin)
        cap = self._budget(snapshot, True)
        with self._locked():
            body, _, _ = self._read(cap)
            keys = [k for k, r in body["records"].items() if
                    (r["scope"] == scope if whole_scope else k == key)]
            for k in keys:
                del body["records"][k]
            if keys:
                self._write(body)
        return {"status": "INVALIDATED" if keys else "MISS", "removed": len(keys), "authority": False}

    def recommend(self, plans, origin, snapshot):
        """Compare all candidate strategies only with >=2 equivalent observations each."""
        plans = tuple(plans)
        require(1 <= len(plans) <= 16, "candidate limit")
        for plan in plans:
            self._current_scope(plan, snapshot)
        bindings = [binding(p, origin) for p in plans]
        require(all(x[0] == bindings[0][0] for x in bindings) and len({x[2] for x in bindings}) == len(bindings),
                "HOLD_INCOMPARABLE_SCOPE")
        cap = self._budget(snapshot)
        with self._locked():
            body, tier, reads = self._read(cap)
        scores = {}
        for _, _, key in bindings:
            r = body["records"].get(key)
            if r is None or len(r["samples"]) < 2:
                return {"status": "HOLD_INSUFFICIENT_OBSERVATIONS", "authority": False,
                        "tier": tier, "storage_read_bytes": reads}
            walls = sorted(x["metrics"]["wall_us"] for x in r["samples"])
            # Integer median-low, deterministic, no extrapolation/cross-workload comparison.
            scores[key] = walls[(len(walls) - 1) // 2]
        winner = min(scores, key=lambda k: (scores[k], k))
        return {"status": "ADVISORY_POLICY", "strategy_sha256": winner, "median_low_wall_us": scores,
                "tier": tier, "storage_read_bytes": reads, "authority": False}
