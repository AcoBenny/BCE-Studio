"""Approval-bound orchestration of the existing native store in an MB3 lab."""

import hashlib
import os
import secrets
import shutil
import sys
import tempfile
import time
from fractions import Fraction
from pathlib import Path

from catalog import CATALOG, CATALOG_SHA256, SCOPE
from normalizer import C, MAX_RAW, VERSION, normalize

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "BCL-MB2"))
from native_registry import B, FORMAT, MAX_RECORDS, S, FixedRuntime, Store, require_new_cell
from native_registry import P

ENGINE_SHA256 = "e705dd71898e18f2469b4b1479d35e385ab91e5fb2801660a71c2356633d6b10"
MARKER = b"BCL-MB3\n"
VERIFIER = "bcl-mb3-verifier-v1"
MAX_ADMISSIONS, MAX_GAPS, MAX_MODEL_CALLS = 8, 12, 4
QUERY_BUDGET = 20000
need = S.need
digest = S.digest
ENGINE_ERRORS = (OSError, ValueError, S.Hold)


def engine_sha(exe):
    with Path(exe).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def initialize(path):
    path = Path(path).resolve()
    installed = Path.home() / "AppData" / "Local" / "BCEStudio"
    need(not path.exists() and not path.is_relative_to(installed.resolve()), "New isolated lab required")
    path.mkdir(parents=True)
    (path / "BCL-LAB").write_bytes(MARKER)
    return path


class Lab(Store):
    def __init__(self, path, exe):
        need(exe is not None, "Qualified MB2 engine required")
        path, exe = Path(path).resolve(), Path(exe).resolve()
        installed = Path.home() / "AppData" / "Local" / "BCEStudio"
        need(not path.is_relative_to(installed.resolve()), "Use a separate MB3 lab")
        marker = path / "BCL-LAB"
        need(marker.is_file() and not marker.is_symlink() and marker.read_bytes() == MARKER,
             "Explicit MB3 lab workspace required")
        need(exe.is_file() and engine_sha(exe) == ENGINE_SHA256, "Qualified MB2 engine required")
        self.native_exe = exe
        S.Store.__init__(self, path, exe)

    def call(self, db, req, write=False):
        if req["op"] == "query":
            budget = req.get("budget", QUERY_BUDGET)
            need(type(budget) is int and 1 <= budget <= QUERY_BUDGET, "MB3 query budget")
            req = {**req, "budget": budget}
        return super().call(db, req, write)


def valid_goal(goal):
    return (type(goal) is list and len(goal) == 3 and all(type(part) is str for part in goal)
            and goal[0] in S.SC and S.ID.fullmatch(goal[1]) is not None
            and (goal[2] == "?v" or S.SC[goal[0]][1] == "obj" and S.ID.fullmatch(goal[2]) is not None))


def classify(result):
    """Translate actual solver receipts into policy actions, never into truth."""
    status = result.get("status")
    if status == "OK":
        return "DIRECT" if result.get("verified") is True else "PROOF_UNVERIFIED"
    if status == "REFUTED":
        return "EXPLICIT_CONTRARY"
    if status == "CONFLICT":
        return "CONFLICT_RECONCILE"
    if status == "UNKNOWN":
        return "LOOKUP_CATALOG"
    reason = str(result.get("reason", "")).casefold()
    if "budget" in reason:
        return "WORK_BUDGET"
    if "unsupported" in reason:
        return "UNSUPPORTED_CONCEPT"
    return "TRANSPORT_OR_OTHER_HOLD"


def quarantine(folder, spec, raw, db, origin):
    """Retain the BCE-013 receipt structure for the explicit MB3 catalog."""
    if spec.id in C.SOURCES:
        _, packet = C.quarantine(folder, spec.id, raw.decode("utf-8"), db, origin)
        return packet
    data = C.canon({**spec.record(), "raw": raw.decode("utf-8"),
                    "origin": origin, "base_sha256": C.sha(B.file_state(db))}).encode()
    packet = C.sha(data)
    folder.mkdir(exist_ok=True)
    path = folder / (packet + ".json")
    try:
        with path.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError:
        need(path.read_bytes() == data, "Quarantine packet collision")
    return packet


def verify_spec(spec, exe, db, body):
    if spec.id != "ohm-v1":
        return C.exercise(C.Backend(exe), db, body)
    # The frozen compiler oracle for power is left intact. This independently
    # specified, guarded Ohm rule gets its own finite U/R witness.
    raw = B.file_state(db)
    with tempfile.TemporaryDirectory() as td:
        stage = Path(td) / "ohm.db"
        stage.write_bytes(raw)
        runtime = FixedRuntime(exe, stage, S.SC)
        before = B.read_cells(stage, S.SC)
        cell = runtime.add(body)
        need(cell not in before and B.read_cells(stage, S.SC) == {**before, cell: body},
             "Independent oracle observed an unexpected rule delta")
        cases = [(7, 2), (-9, 2), (0, 3), (24, 5), (1, 8), (3, 2)]
        observed = []
        for i, (voltage, resistance) in enumerate(cases):
            entity = f"mb3_ohm_{i}"
            runtime.add(C.fact("voltage", entity, str(voltage)))
            runtime.add(C.fact("resistance", entity, str(resistance)))
            goal = ["current", entity, "?v"]
            answer = runtime.query(goal)
            B.verify(answer, goal, B.read_cells(stage, S.SC))
            expected = str(Fraction(voltage, resistance))
            need(answer["status"] == "OK" and answer["matches"] == [["current", entity, expected]]
                 and any(row["cell"] == cell for row in answer["proof"]), "Ohm oracle mismatch")
            observed.append({"expected": expected, "actual": answer["matches"][0][2]})
        missing_goal = ["current", "mb3_ohm_missing", "?v"]
        missing = runtime.query(missing_goal)
        need(missing["status"] == "UNKNOWN" and not missing["proof"], "Missing premise produced a proof")
    need(B.file_state(db) == raw, "Oracle changed the source revision")
    return {"cell_id": cell, "checks": observed, "missing_premise": "UNKNOWN"}


def envelope(row, approval):
    stored = {**row, "format": FORMAT, "authorization_digest": approval}
    # MB2's ledger uses the four historical statuses. MB3 keeps HOLD or
    # feedback as typed auxiliary decisions inside non-executable records.
    stored["status"] = row["decision"] if row["decision"] in ("VALID", "INVALID", "INSUFICIENT") else "INSUFICIENT"
    return {**stored, "id": digest(stored)}


class Coordinator:
    def __init__(self, lab):
        need(isinstance(lab, Lab), "MB3 lab required")
        self.lab = lab
        self.evaluations = self.admissions = self.model_calls = 0
        self.attempts = {}
        self.gaps = set()
        self.drafts = {}
        self.grants = {}
        self.permits = {}
        self.blocked = False

    def evaluate(self, goal):
        gap = self._evaluate(goal)
        if gap["candidate_sources"]:
            self.gaps.add(digest(gap))
        return gap

    def _evaluate(self, goal):
        rid, db, _ = self.lab.open()
        if self.evaluations >= MAX_GAPS:
            return {"revision": rid, "goal": goal, "reason_code": "GAP_BUDGET", "candidate_sources": []}
        self.evaluations += 1
        if valid_goal(goal):
            try:
                result = self.lab.query(goal)
            except ENGINE_ERRORS:
                result = {"status": "HOLD", "verified": False, "reason": "native transport unavailable"}
        else:
            result = {"status": "HOLD", "verified": False, "reason": "unsupported formal goal"}
        route = classify(result)
        gap = {"revision": rid, "goal": goal, "reason_code": route,
               "solver_status": result["status"], "result": result, "query_model_calls": 0,
               "candidate_sources": [], "missing_evidence": [], "dependency_ids": [], "work_budget": QUERY_BUDGET}
        if route != "LOOKUP_CATALOG":
            return gap
        cells = B.read_cells(db, S.SC)
        predicate, entity, _ = goal
        facts, rules = [], []
        for key, spec in CATALOG.items():
            proposal = spec.proposal()
            if proposal["predicate"] != predicate:
                continue
            if proposal["kind"] == "fact" and proposal["entity"] == entity:
                facts.append(key)
            if proposal["kind"] == "rule":
                body = C.compile_proposal(proposal)
                if digest(body) not in cells and body not in cells.values():
                    rules.append((key, spec))
        if facts:
            return {**gap, "reason_code": "REVIEWED_FACT_SOURCE", "candidate_sources": facts}
        for key, spec in rules:
            deps = set()
            missing = []
            if key == "power-v1":
                reviewed_ohm = (S.RULES["ohm-current"], C.compile_proposal(CATALOG["ohm-v1"].proposal()))
                oracle_rules = sorted(cell for cell, body in cells.items() if body in reviewed_ohm)
                if oracle_rules:
                    deps.add(oracle_rules[0])
                else:
                    # The frozen verifier constructs fresh voltage/resistance
                    # examples. An explicit current for this goal cannot
                    # establish their independently derived current.
                    missing.append("reviewed_ohm_current_rule")
            try:
                for premise in spec.premises:
                    check = self.lab.query([premise, entity, "?v"])
                    if check["status"] not in ("OK", "UNKNOWN", "REFUTED"):
                        return {**gap, "reason_code": classify(check)}
                    if check.get("verified") is True:
                        deps.update(node["cell"] for node in check["proof"])
                    else:
                        missing.append(premise)
            except ENGINE_ERRORS:
                return {**gap, "reason_code": "TRANSPORT_OR_OTHER_HOLD"}
            if not missing:
                return {**gap, "reason_code": "REVIEWED_RULE_SOURCE", "candidate_sources": [key],
                        "dependency_ids": sorted(deps)}
            gap["missing_evidence"].extend(missing)
        missing = gap["missing_evidence"]
        return {**gap, "reason_code": "MISSING_EVIDENCE" if missing else "NO_REVIEWED_SOURCE",
                "missing_evidence": missing or [predicate], "next_action": "REQUEST_REVIEWED_SOURCE"}

    def extract(self, gap, source, request, *, corrected=False):
        """One local request per gap, with one changed request if it truncated."""
        self._check_gap(gap, source)
        meta = CATALOG[source].record()
        key = digest([gap["goal"], gap["revision"], meta["source_sha256"], VERSION])
        previous, prior_hash = self.attempts.get(key, (None, None))
        if self.model_calls >= MAX_MODEL_CALLS:
            return {"status": "HOLD", "reason": "MODEL_BUDGET"}
        if previous is not None and not (corrected and previous == "TRUNCATED"):
            return {"status": "HOLD", "reason": "REPEATED_GAP"}
        if corrected and previous != "TRUNCATED":
            return {"status": "HOLD", "reason": "CORRECTION_NOT_AUTHORIZED"}
        self.attempts[key] = ("IN_FLIGHT", None)
        self.model_calls += 1
        try:
            response = request(meta, limit=512 if corrected else 256, timeout=90)
            status = response.get("status")
            if status not in ("COMPLETE", "TRUNCATED"):
                return {"status": "HOLD", "reason": "MODEL_UNAVAILABLE"}
            raw = response.get("raw")
            raw_hash = C.sha(raw) if type(raw) is bytes and 0 < len(raw) <= MAX_RAW else None
            if status == "COMPLETE":
                if type(raw) is not bytes or not 0 < len(raw) <= MAX_RAW:
                    return {"status": "HOLD", "reason": "MODEL_RESPONSE_BOUNDS"}
            if corrected and prior_hash is not None and raw_hash == prior_hash:
                return {"status": "HOLD", "reason": "REPEATED_PROPOSAL"}
            self.attempts[key] = ("CORRECTION_USED" if corrected else status, raw_hash)
            return response
        except (OSError, ValueError):
            return {"status": "HOLD", "reason": "MODEL_UNAVAILABLE"}
        finally:
            if self.attempts[key][0] == "IN_FLIGHT":
                self.attempts[key] = ("HOLD", None)

    def _check_gap(self, gap, source):
        rid = self.lab.open()[0]
        need(not self.blocked and gap["revision"] == rid, "Stale or blocked gap")
        need(digest(gap) in self.gaps, "Gap receipt was not issued by this run")
        need(gap["solver_status"] == "UNKNOWN" and source in gap["candidate_sources"] and source in CATALOG,
             "No applicable reviewed source")

    def preview(self, gap, source, raw=None, *, acquisition=None):
        started = time.monotonic()
        self._check_gap(gap, source)
        spec = CATALOG[source]
        meta = spec.record()
        origin = "trusted synthetic catalog" if raw is None else "explicit extraction"
        raw = C.canon(spec.proposal()).encode() if raw is None else raw
        need(type(raw) is bytes and 0 < len(raw) <= MAX_RAW, "Proposal byte cap")
        rid, db, manifest = self.lab.open()
        cost = acquisition if acquisition is not None else {
            "calls": 0 if origin == "trusted synthetic catalog" else None,
            "tokens": 0 if origin == "trusted synthetic catalog" else None,
        }
        row = {"base_revision": rid, "source": source, "source_sha256": meta["source_sha256"],
               "contract_sha256": meta["contract_sha256"], "catalog_sha256": CATALOG_SHA256,
               "engine_sha256": ENGINE_SHA256, "verifier": VERIFIER, "normalizer": VERSION,
               "scope": SCOPE, "reviewed_unit": spec.unit, "raw_sha256": C.sha(raw),
               "goal": gap["goal"], "gap": {key: gap[key] for key in
                                           ("reason_code", "missing_evidence", "dependency_ids", "work_budget")},
               "acquisition": cost, "decision": "INSUFICIENT", "cell_id": None}
        try:
            row["quarantine_sha256"] = quarantine(self.lab.path / "quarantine", spec, raw, db, origin)
            normalized = normalize(raw, spec.unit, expected_raw_sha=row["raw_sha256"])
        except (UnicodeError, ValueError) as err:
            row["reason"] = str(err)
        else:
            row["normalized"] = {k: v for k, v in normalized.items() if k != "body"}
            if normalized["proposal"] != spec.proposal():
                row.update(decision="INVALID", reason="Reviewed semantics differ")
            else:
                body = normalized["body"]
                cell = digest(body)
                try:
                    require_new_cell(manifest, cell)
                    active = B.read_cells(db, S.SC)
                    need(set(gap["dependency_ids"]) <= set(active), "Verified dependencies changed")
                    proof = verify_spec(spec, self.lab.native_exe, db, body)
                    need(proof["cell_id"] == cell, "Native cell identity disagreement")
                    row.update(decision="VALID", reason="Exact reviewed contract and native witness",
                               cell_id=cell, body=body, validation=proof)
                except ENGINE_ERRORS as err:
                    row.update(decision="HOLD", reason=str(err))
        row["verification_ms"] = round((time.monotonic() - started) * 1000, 3)
        return self._draft(row)

    def review_failure(self, gap, source, *, corrected_attempt=False):
        self._check_gap(gap, source)
        meta = CATALOG[source].record()
        key = digest([gap["goal"], gap["revision"], meta["source_sha256"], VERSION])
        status, raw_sha = self.attempts.get(key, (None, None))
        need(status in ("HOLD", "TRUNCATED"), "An unavailable or incomplete attempt must be observed")
        return self._draft({
            "base_revision": gap["revision"], "source": source, "source_sha256": meta["source_sha256"],
            "contract_sha256": meta["contract_sha256"], "catalog_sha256": CATALOG_SHA256,
            "engine_sha256": ENGINE_SHA256, "verifier": VERIFIER, "normalizer": VERSION,
            "scope": SCOPE, "reviewed_unit": CATALOG[source].unit, "raw_sha256": raw_sha,
            "goal": gap["goal"], "decision": "HOLD", "reason": status, "cell_id": None,
            "acquisition": {"calls": None, "tokens": None, "correction_requested": corrected_attempt is True},
        })

    def _draft(self, row):
        approval = digest(row)
        self.drafts[approval] = C.canon(row)
        return {"record": row, "approval": approval}

    def authorize(self, preview, approval, *, confirm):
        row = preview["record"]
        need(confirm is True and approval == preview["approval"] == digest(row),
             "Explicit exact approval required")
        need(self.drafts.get(approval) == C.canon(row), "Preview was not issued by this run")
        need(row["base_revision"] == self.lab.open()[0] and not self.blocked, "Stale or blocked approval")
        token = secrets.token_hex(24)
        self.grants[token] = (approval, C.canon(row))
        return token

    def preauthorize(self, catalog_sha, sources, kinds, limit, *, confirm):
        need(confirm is True and catalog_sha == CATALOG_SHA256 and type(limit) is int
             and 1 <= limit <= MAX_ADMISSIONS and sources and set(sources) <= set(CATALOG)
             and kinds and set(kinds) <= {"fact", "rule"}, "Exact bounded synthetic owner permit required")
        token = secrets.token_hex(24)
        self.permits[token] = (frozenset(sources), frozenset(kinds), limit)
        return token

    def auto_step(self, goal, permit, *, raw=None, acquisition=None):
        gap = self.evaluate(goal)
        if not gap["candidate_sources"]:
            return {"gap": gap, "action": "NO_ADMISSION"}
        need(permit in self.permits, "Unknown owner permit")
        sources, kinds, left = self.permits[permit]
        source = next((name for name in gap["candidate_sources"] if name in sources), None)
        need(source is not None and CATALOG[source].proposal()["kind"] in kinds and left > 0,
             "Owner permit scope or limit")
        preview = self.preview(gap, source, raw, acquisition=acquisition)
        grant = self.authorize(preview, preview["approval"], confirm=True)
        self.permits[permit] = (sources, kinds, left - 1)
        return self.commit(preview, grant)

    def commit(self, preview, grant):
        saved = self.grants.pop(grant, None)
        row, approval = preview["record"], preview["approval"]
        need(saved == (approval, C.canon(row)), "Stale, changed or consumed grant")
        self.drafts.pop(approval, None)
        rid, db, manifest = self.lab.open()
        need(not self.blocked and rid == row["base_revision"], "Stale or blocked publication")
        need(engine_sha(self.lab.native_exe) == row["engine_sha256"] == ENGINE_SHA256,
             "Engine identity changed")
        valid = row["decision"] == "VALID"
        need(len(manifest["learning"]) + (2 if valid else 1) <= MAX_RECORDS, "Ledger capacity reached")
        sources = dict(manifest["sources"])
        stored = envelope(row, approval)
        with tempfile.TemporaryDirectory(dir=self.lab.path) as td:
            stage = Path(td) / "store.db"
            shutil.copyfile(db, stage)
            before = B.file_state(db)
            if valid:
                need(self.admissions < MAX_ADMISSIONS, "Admission budget reached")
                self.lab._require_free_slot()
                cell, body = row["cell_id"], row["body"]
                require_new_cell(manifest, cell)
                old = P.validate_snapshot(db)
                need(set(row["gap"]["dependency_ids"]) <= set(old), "Verified dependencies changed")
                if body["kind"] == "fact":
                    atom = body["atom"]
                    conflicts = [v for v in old.values() if v["kind"] == "fact"
                                 and v["atom"][:2] == atom[:2]]
                    need(not conflicts, "Conflicting quantity; no publication")
                need(FixedRuntime(self.lab.native_exe, stage, S.SC).add(body) == cell,
                     "Native admission disagrees")
                need(P.validate_snapshot(stage) == {**old, cell: body}, "Unexpected staged cell delta")
                sources[cell] = f"MB3 reviewed {row['source']}; {row['source_sha256']}"
            else:
                need(B.file_state(stage) == before, "Negative decision changed DB bytes")
            revision, reconciled = self._publish(stage, sources, rid, manifest, stored)
        if not valid:
            return {"revision": revision, "decision": row["decision"], "reconciled": reconciled}
        self.admissions += 1
        return {"revision": revision, "decision": "VALID", "reconciled": reconciled,
                "feedback": self._feedback(revision, row["goal"], stored["id"])}

    def _publish(self, db, sources, rid, manifest, stored):
        try:
            return self.lab.publish(db, sources, rid, [*manifest["learning"], stored]), False
        except ENGINE_ERRORS:
            self.blocked = True
            after = self.lab.registry()
            if after["revision"] != rid and any(r["id"] == stored["id"] for r in after["records"]):
                return after["revision"], True
            raise

    def _feedback(self, revision, goal, linked):
        rid, db, manifest = self.lab.open()
        need(rid == revision, "Stale feedback revision")
        start = time.monotonic()
        try:
            result = self.lab.query(goal)
        except ENGINE_ERRORS:
            result = {"status": "HOLD", "verified": False}
        row = {"decision": "FEEDBACK", "base_revision": rid, "goal": goal, "linked": linked,
               "source": "native-requery", "solver_status": result["status"],
               "resolved": classify(result) == "DIRECT", "query_model_calls": 0, "query_tokens": 0,
               "query_ms": round((time.monotonic() - start) * 1000, 3),
               "proof_sha256": digest(result.get("proof", [])),
               "next_action": "COMPLETE" if classify(result) == "DIRECT" else "REVIEW_EVIDENCE"}
        # A reconciled uncertain write closes the run. Its readback still
        # includes post-admission feedback without attempting another write.
        if not self.blocked:
            self._publish(db, manifest["sources"], rid, manifest, envelope(row, linked))
        return row

    def consolidate(self, revision, candidate, goal, approval, *, confirm):
        need(confirm is True and not self.blocked and self.admissions < MAX_ADMISSIONS,
             "Explicit macro approval and admission budget required")
        _, _, manifest = self.lab.open()
        need(len(manifest["learning"]) + 2 <= MAX_RECORDS, "Ledger capacity reached")
        try:
            new = self.lab.consolidate(revision, candidate, goal, approval, True)
        except ENGINE_ERRORS:
            self.blocked = True
            after = self.lab.registry()
            if not (after["revision"] != revision and any(
                row.get("cell_id") == candidate and row.get("authorization_digest") == approval
                for row in after["records"]
            )):
                raise
            new = after["revision"]
        self.admissions += 1
        return self._feedback(new, goal, candidate)
