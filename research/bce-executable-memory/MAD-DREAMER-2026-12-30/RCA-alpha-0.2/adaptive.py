"""RCA Alpha 0.2: opt-in, single-writer, guided cycle accounting.

No model calls, host interception, independent verifier, or ACE/APM journal.
The original Governor owns reservation/monotonic accounting and retention.
"""
from __future__ import annotations

import hashlib
import types
import json
import os
import re
import tempfile
from pathlib import Path

LEGACY_SHA256 = "4047b31605c6aabf7cd86cc00f0c3abbc40bb324d8490222af405277ccb3acbf"
legacy_path = Path(__file__).resolve().parent.parent / "RCA-experimental-0.1.1" / "governor.py"
_legacy_source = legacy_path.read_bytes()
if hashlib.sha256(_legacy_source).hexdigest() != LEGACY_SHA256:
    raise RuntimeError("legacy governor identity mismatch")
_legacy = types.ModuleType("_rca_legacy_governor")
exec(compile(_legacy_source, str(legacy_path), "exec"), _legacy.__dict__)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def clone(value):
    return json.loads(canonical(value))


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def ident(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,95}", value):
        raise ValueError("use a reviewed canonical issue/strategy identifier")
    return value


def refs(values):
    if not isinstance(values, list) or not values or any(
        not isinstance(v, str) or not v.strip() or v != v.strip() for v in values
    ) or len(values) != len(set(values)):
        raise ValueError("distinct nonempty evidence references required")
    return sorted(values)


def normalize_mode(mode=None, auto_cap=5):
    if type(auto_cap) is not int or not 1 <= auto_cap <= 10:
        raise ValueError("AUTO cap must be in 1..10")
    if mode is None:
        mode = 3
    if isinstance(mode, str):
        mode = mode.upper()
        if mode.startswith("RCA-"):
            mode = mode[4:]
        if mode == "OFF":
            mode = 0
        elif mode == "AUTO":
            return "AUTO", auto_cap
        elif mode in tuple(str(n) for n in range(11)):
            mode = int(mode)
    if type(mode) is not int or not 0 <= mode <= 10:
        raise ValueError("mode must be OFF, AUTO or integer 0..10")
    return str(mode), mode


def make_contract(scope, revision, verifier_id, mandatory, optional=None,
                  mode=None, auto_cap=5, uncertainty=False):
    for value in (scope, revision, verifier_id):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("nonempty owner scope, revision and verifier ID required")
    if type(uncertainty) is not bool:
        raise ValueError("uncertainty must be an observed boolean")
    mode_name, cap = normalize_mode(mode, auto_cap)
    if not isinstance(mandatory, dict) or not mandatory:
        raise ValueError("freeze at least one mandatory issue")
    if optional is None:
        optional = {}
    if not isinstance(optional, dict) or set(mandatory) & set(optional):
        raise ValueError("duplicate issue")
    issues = {}
    for required, mapping in ((True, mandatory), (False, optional)):
        for name, deps in mapping.items():
            ident(name)
            if not isinstance(deps, list) or len(deps) != len(set(deps)):
                raise ValueError("invalid dependencies")
            issues[name] = {"mandatory": required, "deps": sorted(ident(d) for d in deps),
                            "depth": 0, "parent": None}
    for name, issue in issues.items():
        for dep in issue["deps"]:
            if dep not in issues or (issue["mandatory"] and not issues[dep]["mandatory"]):
                raise ValueError("unknown dependency or mandatory depends on optional")
    def visit(name, path):
        if name in path:
            raise ValueError("dependency cycle")
        for dep in issues[name]["deps"]:
            visit(dep, path | {name})
    for name in issues:
        visit(name, set())
    count = len(mandatory)
    complexity = "complex" if uncertainty or count >= 4 else (
        "moderate" if count > 1 or any(mandatory.values()) else "simple")
    initial = min(cap, max(min(count, cap),
                          {"simple": 1, "moderate": 3, "complex": 5}[complexity]))
    return {"scope": scope, "revision": revision, "verifier_id": verifier_id,
            "mode": mode_name, "cap": cap, "initial": initial if mode_name == "AUTO" else cap,
            "uncertainty": uncertainty, "complexity": complexity, "issues": issues}


class AdaptiveController:
    """Evidence records are assertions from a trusted caller, not authenticated proof.

    Baseline is outside the refinement count. Every dispatch consumes one cycle,
    including failures. A single legacy Governor is shared across the issue tree.
    """
    schema = "rca-alpha-0.2/1"

    def __init__(self, contract, path=None):
        # Reconstruct the frozen contract; refuse caller-edited derived fields.
        c = clone(contract)
        rebuilt = make_contract(c["scope"], c["revision"], c["verifier_id"],
                                {k: v["deps"] for k, v in c["issues"].items() if v["mandatory"]},
                                {k: v["deps"] for k, v in c["issues"].items() if not v["mandatory"]},
                                c["mode"], c["cap"] if c["mode"] == "AUTO" else 5,
                                c["uncertainty"])
        if c != rebuilt:
            raise ValueError("invalid frozen contract")
        self._contract = c
        self._issues = clone(c["issues"])
        self._g = _legacy.Governor(c["cap"])
        self._window = c["initial"]
        self._events = []
        self._active = None
        self._baseline = False
        self._blocked = {}
        self._optional_done = set()
        self._attempts = {}
        self._retry = {}
        self._expanded = set()
        self._used_refs = set()
        self._proof_refs = set()
        self._optional_stalls = {}
        self._last_gain = False
        self._halt = None
        self._resumed_pending = False
        self._fault = False
        self._path = Path(path) if path is not None else None
        self._disk_digest = None
        if self._path is not None:
            if self._path.exists():
                raise FileExistsError("use resume; never replace existing checkpoint")
            self._save(create=True)

    @property
    def contract(self):
        return clone(self._contract)

    @property
    def spent(self):
        return self._g.spent

    @property
    def best(self):
        return None if self._g.best is None else clone(self._g.best[1])

    @property
    def checkpoint_digest(self):
        return digest(self._payload())

    def _passed(self):
        return set(self.best["proof"]["passed"]) if self.best else set()

    def _unfinished(self):
        return {k for k, i in self._issues.items() if i["mandatory"]} - self._passed()

    def _blocked_by(self, issue):
        # Discovery's parent link establishes lineage, not a gate dependency.
        pending = [issue]
        seen = set()
        while pending:
            key = pending.pop()
            if key in seen:
                continue
            seen.add(key)
            if key in self._blocked and key not in self._passed():
                return True
            pending.extend(self._issues[key]["deps"])
        return False

    def _ready(self, issue):
        rec = self._issues[issue]
        if issue in self._passed() or issue in self._optional_done or self._blocked_by(issue):
            return False
        if not set(rec["deps"]) <= (self._passed() | self._optional_done):
            return False
        return not self._attempts.get(issue) or issue in self._retry

    def _family(self, issue):
        while self._issues[issue]["parent"] is not None:
            issue = self._issues[issue]["parent"]
        return issue

    def _optional_admissible(self, issue):
        # Owner-declared optional roots are independent work, not repeated
        # exploration. A specifically reviewed retry also reopens its route.
        if self._issues[issue]["parent"] is None or issue in self._retry:
            return True
        family = self._family(issue)
        return self._optional_stalls.get(family, 0) < 2 and (
            self.spent < self._window or self._last_gain)

    def decision(self):
        def result(status, issue=None, extend=False):
            return {"status": status, "issue": issue, "extend": extend,
                    "spent": self.spent, "window": self._window, "cap": self._contract["cap"],
                    "remaining_mandatory": sorted(self._unfinished()),
                    "blocked": sorted(k for k in self._unfinished() if self._blocked_by(k))}
        if self._fault:
            return result("HOLD_CHECKPOINT")
        if self._halt:
            return result(self._halt)
        if self._active is not None:
            return result("HOLD_PENDING" if self._resumed_pending else "PENDING")
        if not self._baseline:
            return result("BASELINE_REQUIRED")
        unfinished = self._unfinished()
        if not unfinished:
            return result("COMPLETE")
        if self.spent >= self._contract["cap"]:
            return result("OFF" if self._contract["cap"] == 0 else "LIMIT")
        mandatory = sorted(k for k in unfinished if self._ready(k))
        # Reserve one cycle per unresolved, non-blocked mandatory issue. This
        # deliberately over-reserves when dependency paths are still unresolved.
        reserve = sum(not self._blocked_by(k) for k in unfinished)
        optional = sorted(k for k, i in self._issues.items()
                          if not i["mandatory"] and self._ready(k))
        if mandatory:
            return result("CONTINUE", mandatory[0], self.spent >= self._window)
        admissible = [k for k in optional if self._optional_admissible(k)]
        if admissible and self._contract["cap"] - self.spent > reserve:
            return result("CONTINUE", admissible[0], self.spent >= self._window)
        # A hold is not a permanent termination: new reviewed evidence may reopen
        # an exhausted issue. No host action or retry is implicit.
        if optional and not admissible and any(
            self._optional_stalls.get(self._family(k), 0) >= 2 for k in optional
        ):
            return result("HOLD_OPTIONAL_STAGNATION")
        return result("HOLD_UNRESOLVED")

    def _proof(self, candidate, proof):
        p = clone(proof)
        fields = {"verifier_id", "candidate_digest", "issue", "verified", "score", "passed", "refs", "resolved"}
        if not isinstance(p, dict) or set(p) != fields:
            raise ValueError("invalid proof shape")
        expected_issue = self._active["issue"] if self._active is not None else "baseline"
        if p["issue"] != expected_issue or p["verifier_id"] != self._contract["verifier_id"] or p["candidate_digest"] != digest(candidate):
            raise ValueError("proof identity mismatch")
        if type(p["verified"]) is not bool or type(p["resolved"]) is not bool or type(p["score"]) is not int:
            raise ValueError("proof requires boolean verdict and integer score")
        if not isinstance(p["passed"], list) or len(p["passed"]) != len(set(p["passed"])):
            raise ValueError("invalid passed gates")
        mandatory = {k for k, i in self._issues.items() if i["mandatory"]}
        if not set(p["passed"]) <= mandatory or (not p["verified"] and (p["passed"] or p["resolved"])):
            raise ValueError("invalid gate claims")
        for gate in p["passed"]:
            if not set(self._issues[gate]["deps"]) <= set(p["passed"]):
                raise ValueError("evidence missing prerequisite gate")
        p["passed"] = sorted(p["passed"])
        p["refs"] = refs(p["refs"])
        return p

    def _record(self, kind, **data):
        if self._fault:
            raise RuntimeError("checkpoint failed; reconcile before continuing")
        # pre-validate serialization before state transitions
        event = clone({"kind": kind, **data})
        self._apply(event)
        self._events.append(event)
        try:
            self._save()
        except Exception:
            self._fault = True
            raise

    def baseline(self, candidate, verifier):
        self._guard_live()
        if self._baseline or self._active or self._halt:
            raise RuntimeError("baseline already fixed or controller stopped")
        c = clone(candidate)
        self._record("baseline", candidate=c, proof=self._proof(c, verifier(clone(c))))

    def _guard_live(self):
        if self._fault or self._halt or self._resumed_pending:
            raise RuntimeError("controller not available")

    def reserve(self, issue, strategy="initial"):
        self._guard_live()
        self._record("reserve", issue=issue, strategy=strategy)
        return self._active["ticket"]

    def finish(self, ticket, candidate, verifier):
        self._guard_live()
        if self._active is None or type(ticket) is not int or ticket != self._active["ticket"]:
            raise RuntimeError("invalid ticket")
        c = clone(candidate)
        self._record("finish", ticket=ticket, candidate=c, proof=self._proof(c, verifier(clone(c))))
        return self._last_gain

    def discover(self, ticket, children, evidence):
        self._guard_live()
        self._record("discover", ticket=ticket, children=children, evidence=evidence)

    def reconsider(self, issue, strategy, change_ref):
        self._guard_live()
        self._record("retry", issue=issue, strategy=strategy, evidence=change_ref)

    def block(self, ticket, evidence):
        self._guard_live()
        self._record("block", ticket=ticket, evidence=evidence)

    def reconcile_abandoned(self, ticket, evidence):
        if not self._resumed_pending or self._halt or self._fault:
            raise RuntimeError("only a resumed pending cycle may be reconciled")
        self._record("block", ticket=ticket, evidence=evidence)
        self._resumed_pending = False

    def cancel(self):
        if self._fault or self._halt:
            raise RuntimeError("controller not available")
        self._record("cancel")

    def owner_hold(self, evidence):
        if self._fault or self._halt:
            raise RuntimeError("controller not available")
        self._record("owner_hold", evidence=evidence)

    def _apply(self, event):
        kind = event["kind"]
        shapes = {"baseline": {"candidate", "proof"}, "reserve": {"issue", "strategy"},
                  "finish": {"ticket", "candidate", "proof"}, "block": {"ticket", "evidence"},
                  "discover": {"ticket", "children", "evidence"}, "retry": {"issue", "strategy", "evidence"},
                  "cancel": set(), "owner_hold": {"evidence"}}
        if kind not in shapes or set(event) != shapes[kind] | {"kind"}:
            raise ValueError("invalid event shape")
        if self._halt:
            raise RuntimeError("terminal controller")
        if kind == "baseline":
            if self._baseline or self._active:
                raise RuntimeError("duplicate baseline")
            proof = self._proof(event["candidate"], event["proof"])
            self._baseline = True
            self._used_refs.update(proof["refs"])
            self._proof_refs.update(proof["refs"])
            if proof["verified"]:
                self._g.best = (0, {"candidate": clone(event["candidate"]), "proof": proof})
        elif kind == "reserve":
            name, strategy = ident(event["issue"]), ident(event["strategy"])
            d = self.decision()
            if d["status"] != "CONTINUE" or name not in self._issues or not self._ready(name):
                raise RuntimeError("cycle not eligible")
            # Permit independent mandatory issues in any order, but never let
            # optional work jump the mandatory validation reserve.
            if not self._issues[name]["mandatory"] and (
                self._issues[d["issue"]]["mandatory"] or not self._optional_admissible(name)
            ):
                raise RuntimeError("mandatory priority or optional route parked")
            attempts = self._attempts.get(name, [])
            if attempts and self._retry.get(name) != strategy:
                raise RuntimeError("retry requires reviewed changed evidence")
            token = canonical([name, strategy]).decode("ascii")
            ticket = self._g.reserve(token, self._issues[name]["depth"])
            if d["extend"]:
                self._window = min(self._contract["cap"], self._window + 1)
            self._attempts.setdefault(name, []).append(strategy)
            self._retry.pop(name, None)
            self._active = {"ticket": ticket, "issue": name, "strategy": strategy}
        elif kind in ("finish", "block", "discover"):
            if self._active is None or type(event["ticket"]) is not int or event["ticket"] != self._active["ticket"]:
                raise RuntimeError("invalid ticket")
            name = self._active["issue"]
            if kind == "discover":
                children = event["children"]
                evidence = refs(event["evidence"])
                depth = self._issues[name]["depth"] + 1
                if depth > 2 or name in self._expanded or not isinstance(children, list) or not 1 <= len(children) <= 2:
                    raise ValueError("branch/depth limit")
                clean = [ident(c) for c in children]
                if len(set(clean)) != len(clean) or set(clean) & set(self._issues):
                    raise ValueError("duplicate issue discovery")
                if not set(evidence) - self._used_refs:
                    raise ValueError("discovery needs new, inspected evidence reference")
                for child in clean:
                    self._issues[child] = {"mandatory": False, "deps": [], "depth": depth,
                                           "parent": name}
                self._expanded.add(name)
                self._used_refs.update(evidence)
                return
            if kind == "block":
                self._blocked[name] = refs(event["evidence"])
                self._used_refs.update(self._blocked[name])
                record, improved = None, False
            else:
                p = self._proof(event["candidate"], event["proof"])
                b = self.best
                # Provenance may also be used as evidence in a verification.
                # Only scored proof reuse is disallowed as a new proof delta.
                new = bool(set(p["refs"]) - self._proof_refs)
                nonregression = b is None or (
                    set(b["proof"]["passed"]) <= set(p["passed"]) and p["score"] >= b["proof"]["score"])
                delta = b is None or (
                    set(p["passed"]) > set(b["proof"]["passed"]) or (
                        p["score"] > b["proof"]["score"] and p["candidate_digest"] != b["proof"]["candidate_digest"]))
                improved = p["verified"] and new and nonregression and delta
                record = {"candidate": clone(event["candidate"]), "proof": p}
                self._used_refs.update(p["refs"])
                self._proof_refs.update(p["refs"])
                if improved and p["resolved"] and not self._issues[name]["mandatory"]:
                    self._optional_done.add(name)
            rank = self._g.best[0] if self._g.best is not None else -1
            self._g.finish(event["ticket"], record, rank + 1 if improved else rank,
                           lambda _c, _s: improved)
            # Original global stagnation cannot terminate independent mandatory work.
            # The original reserve still enforces the immutable hard cap.
            if self._g.stop in ("LIMIT", "NO_PROGRESS"):
                self._g.stop = None
            self._last_gain = improved
            if not self._issues[name]["mandatory"]:
                family = self._family(name)
                self._optional_stalls[family] = 0 if improved else self._optional_stalls.get(family, 0) + 1
            self._active = None
        elif kind == "retry":
            issue, strategy = ident(event["issue"]), ident(event["strategy"])
            evidence = refs(event["evidence"])
            attempts = self._attempts.get(issue, [])
            if self._active or not self._baseline or not self._unfinished() or self.spent >= self._contract["cap"] or issue not in self._issues or issue in self._passed() or issue in self._optional_done or len(attempts) != 1 or issue in self._retry or strategy in attempts or not set(evidence) - self._used_refs:
                raise ValueError("retry needs one prior attempt, changed strategy and new evidence")
            self._retry[issue] = strategy
            self._blocked.pop(issue, None)
            self._used_refs.update(evidence)
        elif kind == "cancel":
            self._g.cancel()
            self._halt = "CANCELLED"
        elif kind == "owner_hold":
            refs(event["evidence"])
            self._halt = "HOLD_OWNER_AUTHORITY"
        else:
            raise ValueError("unknown checkpoint event")

    def _payload(self):
        return {"schema": self.schema, "contract": self._contract, "events": self._events,
                "spent": self.spent}

    def _save(self, create=False):
        if self._path is None:
            return
        if not create:
            observed = _read_envelope(self._path)
            if observed["digest"] != self._disk_digest:
                raise RuntimeError("checkpoint changed; reconcile")
        payload = self._payload()
        checksum = digest(payload)
        data = canonical({"payload": payload, "digest": checksum})
        fd, tmp = tempfile.mkstemp(dir=self._path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            if create:
                # Atomic create-if-absent on filesystems supporting hard links.
                os.link(tmp, self._path)
            else:
                os.replace(tmp, self._path)
            self._disk_digest = checksum
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    @classmethod
    def resume(cls, path, contract, *, expected_digest=None, min_spent=None):
        # Local integrity is not freshness. Caller may retain an external digest
        # or floor independently. Joint rollback remains outside the trust model.
        envelope = _read_envelope(Path(path))
        p = envelope["payload"]
        if set(p) != {"schema", "contract", "events", "spent"} or p["schema"] != cls.schema or clone(contract) != p["contract"]:
            raise ValueError("checkpoint schema/contract mismatch")
        if expected_digest is not None and envelope["digest"] != expected_digest:
            raise ValueError("retained checkpoint mismatch")
        if min_spent is not None and (type(min_spent) is not int or min_spent < 0 or p["spent"] < min_spent):
            raise ValueError("trusted spent floor mismatch")
        controller = cls(contract)
        if not isinstance(p["events"], list) or len(p["events"]) > 64:
            raise ValueError("invalid event history")
        for event in p["events"]:
            controller._record(event["kind"], **{k: v for k, v in event.items() if k != "kind"})
        if type(p["spent"]) is not int or controller.spent != p["spent"] or controller.checkpoint_digest != envelope["digest"]:
            raise ValueError("checkpoint replay mismatch")
        controller._path = Path(path)
        controller._disk_digest = envelope["digest"]
        controller._resumed_pending = controller._active is not None and not controller._halt
        return controller


def _read_envelope(path):
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict) or set(value) != {"payload", "digest"} or value["digest"] != digest(value["payload"]):
        raise ValueError("checkpoint integrity mismatch")
    return value
