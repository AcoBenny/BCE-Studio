"""Read-only diagnostic feedback and exact, host-reviewed source contracts."""

import re
import shutil
import tempfile
import time
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from types import MappingProxyType

from common import B, C, S, P, ENGINE_SHA256, VERIFIER, QUERY_BUDGET, FixedRuntime
from common import canonical, digest, file_sha, millis, require, sha
from catalog import CATALOG, fact_fields
from coordinator import (Coordinator, ENGINE_ERRORS, MAX_ADMISSIONS, MAX_GAPS, MAX_MODEL_CALLS,
                         quarantine, valid_goal, verify_spec)
from normalizer import MAX_RAW, VERSION, normalize
from protocol import strict, valid_sha
from native_registry import require_new_cell

POLICY = "mb5-reviewed-overlay-v1"
SCOPE = "owner-authorized synthetic MB5 lab fixtures"
CURRENT_TEXT = "În circuitul mb5_stream, curentul este de 750 mA."
OHM_TEXT = "For a DC circuit with positive resistance, current equals voltage divided by resistance."
OHM = dict(CATALOG["ohm-v1"].proposal())
MILLIAMP = re.compile(r"În circuitul (mb5_[a-z0-9_]{1,28}), curentul este de ([+-]?[0-9]{1,12}) mA\.")
EDGE = re.compile(r"Directed edge from (mb5_[a-z0-9_]{1,28}) to (mb5_[a-z0-9_]{1,28})\.")


@dataclass(frozen=True)
class Reviewed:
    id: str
    text: str
    profile: str
    dependencies: tuple = ()

    def body(self):
        require(re.fullmatch(r"mb5-[a-z0-9-]{1,40}", self.id) is not None, "Overlay source identity")
        require(0 < len(self.text.encode()) <= 1024, "Source byte cap")
        if self.profile == "milliamp":
            match = MILLIAMP.fullmatch(self.text)
            require(match is not None, "Strict reviewed current syntax")
            return S.clean_fact(["current", match[1], str(Fraction(int(match[2]), 1000))])
        if self.profile == "edge":
            match = EDGE.fullmatch(self.text)
            require(match is not None, "Strict reviewed graph syntax")
            return S.clean_fact(["edge", match[1], match[2]])
        require(self.profile == "ohm" and self.text == OHM_TEXT, "Rule outside the reviewed language")
        # Compare the complete frozen guard and two premises modulo alpha renaming.
        def alpha(body):
            names = {}

            def walk(value):
                if isinstance(value, list):
                    return [walk(item) for item in value]
                if isinstance(value, str) and value.startswith("?"):
                    return names.setdefault(value, f"?v{len(names)}")
                return value

            return [body["kind"], *(walk(body[key]) for key in ("head", "body", "guards"))]

        compiled = C.compile_proposal(OHM)
        require(alpha(compiled) == alpha(S.RULES["ohm-current"]), "No complete reviewed rule equivalence")
        return compiled

    def record(self):
        body = self.body()
        require(len(self.dependencies) <= 8 and tuple(sorted(set(self.dependencies))) == self.dependencies
                and all(valid_sha(item) for item in self.dependencies), "Exact source dependency IDs")
        data = {"id": self.id, "text": self.text, "source_sha256": sha(self.text.encode()),
                "scope": SCOPE, "profile": self.profile, "schema": digest(S.SC),
                "allowed_predicate": (body.get("atom") or body["head"])[0], "body": body,
                "dependencies": list(self.dependencies), "engine": ENGINE_SHA256,
                "verifier": VERIFIER, "normalizer": VERSION, "authority": POLICY}
        return {**data, "contract_sha256": digest(data)}


def expected_goal(body):
    if body["kind"] == "fact":
        predicate, entity, value = body["atom"]
        return [predicate, entity, value if predicate == "edge" else "?v"]
    return None


class Budget:
    def __init__(self):
        self.calls = 0
        self.attempts = set()

    def extract(self, model, contract, diagnostic):
        from model import EXTRACTION_PROMPT, SCHEMA

        require(self.calls < MAX_MODEL_CALLS and diagnostic["next_action"] == "REVIEW_EXACT_SOURCE"
                and diagnostic["candidate_source"] == contract["id"] and
                diagnostic["source_sha256"] == contract["source_sha256"], "Model scope or batch cap")
        key = diagnostic["key"]
        require(key not in self.attempts, "Repeated extraction without a material change")
        self.attempts.add(key)
        before = model.calls["hybrid"]
        receipt = model.request("hybrid", EXTRACTION_PROMPT, {"reviewed_source": contract["text"]},
                                SCHEMA, limit=256, timeout=90)
        self.calls += model.calls["hybrid"] - before
        return receipt


class Adaptive(Coordinator):
    def __init__(self, lab, reviewed=(), *, owner_fixture_scope=False):
        super().__init__(lab)
        require(not reviewed or owner_fixture_scope is True, "Explicit host fixture scope required")
        contracts = {item.id: canonical(item.record()) for item in reviewed}
        require(len(contracts) == len(reviewed) <= MAX_ADMISSIONS, "Unique bounded source allowlist")
        self.contracts = MappingProxyType(contracts)
        self.negative = {}

    def contract(self, source):
        require(type(source) is str and source in self.contracts, "Source outside host-reviewed allowlist")
        return strict(self.contracts[source])

    def diagnose(self, goal, source=None, *, budget=QUERY_BUDGET, revision=None):
        require(type(budget) is int and 1 <= budget <= QUERY_BUDGET, "Invalid native work budget")
        rid, db, _ = self.lab.open()
        contract = self.contract(source) if source is not None else None
        source_hash = contract["source_sha256"] if contract else None
        deps = contract["dependencies"] if contract else []
        key = digest([rid, goal, source_hash, contract and contract["contract_sha256"], POLICY, budget, VERIFIER])
        if (revision is None or revision == rid) and key in self.negative:
            previous = strict(self.negative[key])
            return {**previous, "next_action": "REPEAT_SUPPRESSED", "prior_action": previous["next_action"],
                    "query_model_calls": 0, "query_ms": None}
        started = time.monotonic()
        active = B.read_cells(db, S.SC)
        if revision is not None and revision != rid:
            status, reason, action, result = "HOLD", "stale revision", "STOP", {}
        elif self.evaluations >= MAX_GAPS:
            status, reason, action, result = "HOLD", "gap budget exhausted", "STOP", {}
        elif not valid_goal(goal):
            status, reason, action, result = "UNSUPPORTED", "formal grammar or predicate", "ABSTAIN", {}
        else:
            self.evaluations += 1
            try:
                # The optional narrower budget is passed through the same native Lab.query.
                self.lab.mb5_budget = budget
                result = self.lab.query(goal)
            except ENGINE_ERRORS:
                status, reason, action, result = "HOLD", "native transport unavailable", "STOP", {}
            finally:
                self.lab.mb5_budget = QUERY_BUDGET
            if result:
                status, reason = result["status"], result["reason"]
                action = {"OK": "DIRECT", "UNKNOWN": "REQUEST_REVIEWED_SOURCE", "CONFLICT": "RECONCILE",
                          "REFUTED": "EXPLICIT_CONTRARY", "HOLD": "STOP"}.get(status, "ABSTAIN")
                require(result["verified"] is (status == "OK"), "Unverified direct result")
        missing, competing = [], []
        candidate = None
        if status == "UNKNOWN":
            predicate, entity, _ = goal
            required = {"power": ("voltage", "current"), "current": ("voltage", "resistance")}.get(
                predicate, (predicate,))
            matching = {body["atom"][0] for body in active.values() if body["kind"] == "fact"
                        and body["atom"][1] == entity}
            missing = sorted(set(required) - matching)
            if contract and supports(contract["body"], goal) and set(deps) <= set(active):
                action, candidate = "REVIEW_EXACT_SOURCE", source
            elif contract and set(deps) - set(active):
                missing += sorted(set(deps) - active.keys())
        if status in ("CONFLICT", "REFUTED"):
            competing = competing_facts(active, goal, status)
        diagnostic = {"goal": goal, "revision": rid, "engine_sha256": ENGINE_SHA256, "verifier": VERIFIER,
                      "normalizer": VERSION, "policy": POLICY, "source_sha256": source_hash,
                      "contract_sha256": contract and contract["contract_sha256"], "dependency_ids": deps,
                      "status": status, "reason": reason, "work": result.get("work"), "budget": budget,
                      "next_action": action, "candidate_source": candidate, "missing": missing,
                      "competing_evidence": competing, "query_model_calls": 0, "query_ms": millis(started),
                      "key": key}
        if status in ("UNKNOWN", "UNSUPPORTED", "REFUTED", "CONFLICT"):
            if len(self.negative) >= MAX_GAPS:
                self.negative.pop(next(iter(self.negative)))
            self.negative[key] = canonical(diagnostic)
        return diagnostic

    def diagnose_domain(self, atom):
        """Check candidate syntax/domain independently of the query status."""
        rid, _, _ = self.lab.open()
        try:
            S.clean_fact(atom)
        except ValueError as err:
            return {"revision": rid, "status": "REJECTED", "reason": str(err), "next_action": "ABSTAIN",
                    "engine_sha256": ENGINE_SHA256, "verifier": VERIFIER, "normalizer": VERSION,
                    "work": None, "query_model_calls": 0}
        return {"revision": rid, "status": "KNOWN_SCHEMA", "reason": None, "next_action": "REVIEW_EXACT_SOURCE",
                "engine_sha256": ENGINE_SHA256, "verifier": VERIFIER, "normalizer": VERSION,
                "work": None, "query_model_calls": 0}

    def prepare(self, diagnostic, source, raw, *, acquisition=None):
        started = time.monotonic()
        contract = self.contract(source)
        rid, db, manifest = self.lab.open()
        key = diagnostic["key"]
        require(self.negative.get(key) == canonical(diagnostic) and diagnostic["revision"] == rid
                and diagnostic["next_action"] == "REVIEW_EXACT_SOURCE" and
                diagnostic["candidate_source"] == source and
                diagnostic["contract_sha256"] == contract["contract_sha256"], "Stale or unissued source diagnostic")
        require(supports(contract["body"], diagnostic["goal"]), "Source contract outside this goal")
        require(type(raw) is bytes and 0 < len(raw) <= MAX_RAW, "Proposal byte cap")
        active = P.validate_snapshot(db)
        require(set(contract["dependencies"]) <= active.keys(), "Dependency revoked")
        review = Reviewed(source, contract["text"], contract["profile"], tuple(contract["dependencies"]))
        packet = quarantine(self.lab.path / "quarantine", review, raw, db, "explicit MB5 candidate")
        if contract["profile"] == "edge":
            fields = strict(raw)
            require(type(fields) is dict and set(fields) == {"atom"}, "Typed graph proposal")
            body = S.clean_fact(fields["atom"])
        else:
            body = normalize(raw, "A" if contract["profile"] == "milliamp" else None)["body"]
        require(body == contract["body"], "Source text and candidate semantics disagree")
        cell = digest(body)
        require_new_cell(manifest, cell)
        conflicts = [item for item in active.values() if body["kind"] == "fact" and item["kind"] == "fact"
                     and item["atom"][0].lstrip("!") == body["atom"][0] and item["atom"][1] == body["atom"][1]]
        require(not conflicts, "Conflicting quantity or bounded graph source")
        if body["kind"] == "rule":
            witness = verify_spec(CATALOG["ohm-v1"], self.lab.native_exe, db, body)
            require(witness["cell_id"] == cell, "Scoped rule witness identity")
        else:
            witness = fact_witness(self.lab, db, diagnostic["goal"], body)
        return self._draft({"base_revision": rid, "source": source, "source_sha256": contract["source_sha256"],
                            "contract_sha256": contract["contract_sha256"], "overlay": contract,
                            "engine_sha256": ENGINE_SHA256, "verifier": VERIFIER, "normalizer": VERSION,
                            "scope": SCOPE, "raw_sha256": sha(raw), "quarantine_sha256": packet,
                            "goal": diagnostic["goal"], "gap": diagnostic, "decision": "VALID",
                            "cell_id": cell, "body": body, "validation": witness,
                            "acquisition": acquisition, "verification_ms": millis(started)})

    def commit_exact(self, preview, grant):
        record = preview["record"]
        try:
            require(grant in self.grants, "Unknown or consumed source grant")
            rid = self.lab.open()[0]
            require(record["base_revision"] == rid and record["overlay"] == self.contract(record["source"]),
                    "Stale or changed overlay publication")
            check_packet(self.lab, record)
            result = super().commit(preview, grant)
        except ENGINE_ERRORS:
            # A rejected request must not leave a usable token for a second attempt.
            self.grants.pop(grant, None)
            raise
        revalidate(self.lab)
        return result


def supports(body, goal):
    if body["kind"] == "rule":
        return goal[0] == body["head"][0]
    reference = expected_goal(body)
    return goal == reference or body["atom"][0] == "edge" and goal == [*reference[:2], "?v"]


def competing_facts(active, goal, status):
    facts = {tuple(body["atom"]): cell for cell, body in active.items() if body["kind"] == "fact"}
    if status == "REFUTED":
        return [facts[("!" + goal[0], *goal[1:])]] if ("!" + goal[0], *goal[1:]) in facts else []
    quantities = {}
    opposing = set()
    for (predicate, subject, value), cell in facts.items():
        if predicate in ("voltage", "resistance", "current", "power"):
            quantities.setdefault((predicate, subject), []).append(cell)
        if not predicate.startswith("!") and ("!" + predicate, subject, value) in facts:
            opposing.update((cell, facts[("!" + predicate, subject, value)]))
    for cells in quantities.values():
        if len(cells) > 1:
            opposing.update(cells)
    return sorted(opposing)


def fact_witness(lab, db, goal, body):
    before = B.read_cells(db, S.SC)
    original = file_sha(db)
    with tempfile.TemporaryDirectory(dir=lab.path) as temporary:
        stage = Path(temporary) / "check.db"
        shutil.copyfile(db, stage)
        runtime = FixedRuntime(lab.native_exe, stage, S.SC)
        cell = runtime.add(body)
        after = P.validate_snapshot(stage)
        require(after == {**before, cell: body}, "Nonlocal candidate delta")
        answer = runtime.request({"op": "query", "goal": goal, "budget": QUERY_BUDGET})
        B.verify(answer, goal, after)
        require(answer["status"] == "OK" and answer["matches"] == [body["atom"]]
                and any(node["cell"] == cell for node in answer["proof"]), "Native fact witness disagrees")
    require(file_sha(db) == original, "Witness changed source revision")
    return {"cell_id": cell, "proof_sha256": digest(answer["proof"]), "base_db_sha256": original}


def check_packet(lab, row):
    packet = row["quarantine_sha256"]
    require(valid_sha(packet), "Quarantine receipt identity")
    path = lab.path / "quarantine" / (packet + ".json")
    require(path.is_file() and not path.is_symlink() and file_sha(path) == packet, "Quarantine bytes changed")
    data = strict(path.read_bytes(), 512 * 1024)
    _, base = lab.revision(row["base_revision"])
    require(data["source_sha256"] == row["source_sha256"] and data["contract_sha256"] == row["contract_sha256"]
            and sha(data["raw"].encode()) == row["raw_sha256"]
            and data["base_sha256"] == base["db_sha256"], "Unbound retained source evidence")


def revalidate(lab):
    _, db, manifest = lab.open()
    active = B.read_cells(db, S.SC)
    bound = []
    for row in manifest["learning"]:
        overlay = row.get("overlay")
        if not overlay:
            continue
        spec = Reviewed(overlay["id"], overlay["text"], overlay["profile"], tuple(overlay["dependencies"]))
        require(spec.record() == overlay and digest(row["body"]) == row["cell_id"] and
                row["body"] == overlay["body"], "Retained reviewed contract differs")
        check_packet(lab, row)
        cell = row["cell_id"]
        if cell in active:
            require(set(overlay["dependencies"]) <= active.keys(), "Active overlay has revoked authority dependency")
        bound.append({"cell_id": cell, "active": cell in active, "source_sha256": overlay["source_sha256"]})
    return bound


def raw_current(value="750", unit="mA", entity="mb5_stream", predicate="current"):
    return canonical({**fact_fields(predicate, entity, value), "unit": unit})
