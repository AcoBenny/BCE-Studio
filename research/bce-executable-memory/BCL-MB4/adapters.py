"""Five-arm task adapters over the frozen MB3 interface and an independent solver."""

import json
import re
import shutil
import subprocess
import sys
import time
from collections import defaultdict, deque
from fractions import Fraction
from pathlib import Path

from protocol import canonical, require, sha

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "BCL-MB3"))
from catalog import CATALOG, CATALOG_SHA256, fact_fields
from coordinator import B, C, Lab, S, Coordinator, digest, initialize, valid_goal
from normalizer import UNITS, normalize
from transfer import measure, seed

NATIVE = ("unlearned", "learned", "hybrid")
QUANTITIES = {name: unit for name, (_, unit, _) in UNITS.items()}
QUESTION = {
    "EN": re.compile(r"What is the (voltage|current|resistance|power) of ([a-z0-9_]{1,32})\?"),
    "RO": re.compile(r"Care este (tensiunea|curentul|rezistența|puterea) circuitului ([a-z0-9_]{1,32})\?"),
}
RO = dict(tensiunea="voltage", curentul="current", rezistența="resistance", puterea="power")
EVIDENCE = {
    "EN": re.compile(r"Circuit ([a-z0-9_]{1,32}) has (voltage|current|resistance|power) (.{1,64})\."),
    "RO": re.compile(r"În circuitul ([a-z0-9_]{1,32}), (tensiunea|curentul|rezistența|puterea) este de (.{1,64})\."),
}
RULE_TEXT = {
    "ohm-current": "For a DC circuit with positive resistance, current equals voltage divided by resistance.",
    "electrical-power": CATALOG["power-v1"].text,
    "power-v1": CATALOG["power-v1"].text,
    "reach-direct": "A directed edge from x to y gives reachability from x to y.",
    "reach-recursive": "Extend a directed path through a following edge. Paths must have positive length.",
}


def outcome(status, *, matches=(), reason=None, verified=False):
    return {"status": status, "matches": list(matches), "verified": verified, "reason": reason, "proof": []}


def translate(case):
    """Frozen narrow parser. Raw language inputs never carry an answer or formal goal."""
    lang = case["language"]
    match = QUESTION[lang].fullmatch(case["question"])
    if not match:
        return None
    concept, entity = match.groups()
    goal = [RO.get(concept, concept), entity, "?v"]
    facts = []
    for raw in case["facts"]:
        evidence = EVIDENCE[lang].fullmatch(raw)
        if not evidence:
            return None
        obj, name, value = evidence.groups()
        predicate = RO.get(name, name)
        normalized = normalize(canonical(fact_fields(predicate, obj, value)), QUANTITIES[predicate])
        facts.append(normalized["body"]["atom"])
    return goal, facts


def graph(facts, goal, recurse):
    links = defaultdict(list)
    for label, src, dest in facts:
        if label == "edge":
            links[src].append(dest)
    seen = set()
    queue = deque(links[goal[1]])
    while queue:
        vertex = queue.popleft()
        if vertex == goal[2]:
            return outcome("OK", matches=[goal])
        if recurse and vertex not in seen:
            seen.add(vertex)
            queue.extend(links[vertex])
    return outcome("UNKNOWN")


def specialized(facts, rules, goal, low_budget=False):
    if not valid_goal(goal) or goal[0] == "edge":
        return outcome("UNSUPPORTED")
    if low_budget:
        return outcome("UNSUPPORTED", reason="No equal native work-unit budget")
    predicate, entity, _ = goal
    if predicate == "reach":
        if goal[2] == "?v":
            return outcome("UNSUPPORTED", reason="Specialized graph requires a destination")
        # A recursive rule can extend reachability supplied by an explicit fact.
        if goal in facts:
            return outcome("OK", matches=[goal])
        if any(f[0] == "reach" for f in facts):
            return outcome("UNSUPPORTED", reason="Mixed explicit reachability")
        return graph(facts, goal, "reach-recursive" in rules) if "reach-direct" in rules else outcome("UNKNOWN")
    known = defaultdict(set)
    for label, name, value in facts:
        if name == entity and label in QUANTITIES:
            known[label].add(Fraction(value))
    for _ in range(2):
        if "ohm-current" in rules:
            known["current"].update(v / r for v in known["voltage"] for r in known["resistance"] if r > 0)
        if {"electrical-power", "power-v1"}.intersection(rules):
            known["power"].update(v * i for v in known["voltage"] for i in known["current"])
    values = known[predicate]
    relevant = {"voltage": ("voltage",), "resistance": ("resistance",),
                "current": ("current", "voltage", "resistance"),
                "power": ("power", "voltage", "resistance", "current")}
    if any(len(known[name]) > 1 for name in relevant[predicate]):
        return outcome("CONFLICT")
    return outcome("OK", matches=[[predicate, entity, str(next(iter(values)))]]) if values else outcome("UNKNOWN")


def rule_id(label):
    body = C.compile_proposal(CATALOG[label].proposal()) if label == "power-v1" else S.RULES[label]
    return digest(body)


def state_digest(facts, rules):
    return sha(canonical({"facts": sorted(facts), "rules": sorted(rules)}))


class BenchLab(Lab):
    def __init__(self, path, exe, low_budget=False):
        self.low_budget = low_budget
        super().__init__(path, exe)

    def call(self, db, request, write=False):
        if self.low_budget and request["op"] == "query":
            request = {**request, "budget": 1}
        return super().call(db, request, write)


def seed_batches(lab, facts):
    if not facts:
        return
    active = B.read_cells(lab.open()[1], S.SC)
    fresh = {digest(S.clean_fact(atom)): atom for atom in facts}
    pending = [atom for identity, atom in fresh.items() if identity not in active]
    for start in range(0, len(pending), 32):
        seed(lab, pending[start:start + 32])


def train(exe, folder, packet):
    """Close each frozen state before decoding any evaluation case."""
    summary = {}
    for arm in NATIVE:
        path = initialize(folder / arm)
        started = time.monotonic()
        with Lab(path, exe) as lab:
            split = min(len(packet["seed_facts"]), 29)
            seed(lab, packet["seed_facts"][:split], packet["rules"])
            seed_batches(lab, packet["seed_facts"][split:])
            if arm != "unlearned":
                coordinator = Coordinator(lab)
                permit = coordinator.preauthorize(CATALOG_SHA256, ["power-v1"], ["rule"], 1, confirm=True)
                training_goal = next(
                    (g for g in packet["macro_goals"] if g[0] == "power"),
                    ["power", packet["seed_facts"][0][1], "?v"],
                )
                admission = coordinator.auto_step(training_goal, permit)
                require(admission.get("feedback", {}).get("resolved") is True, "Reviewed training rule did not resolve")
                for goal in packet["macro_goals"]:
                    revision = lab.open()[0]
                    options = lab.clues(revision, goal[0])["candidates"]
                    candidate = next((row for row in options if all(a[0] != goal[0] for a in row["macro"]["body"])), None)
                    require(candidate is not None, "No scoped structural macro for training")
                    preview = lab.consolidate_preview(revision, candidate["id"], goal)
                    feedback = coordinator.consolidate(revision, candidate["id"], goal, preview["digest"], confirm=True)
                    require(feedback["resolved"], "Macro training did not yield evidence")
            summary[arm] = {"elapsed_ms": round((time.monotonic() - started) * 1000, 3),
                            "model_calls": 0, "tokens": {"prompt": 0, "output": 0},
                            "snapshot": measure(lab)}
    return summary


class NativeCase:
    def __init__(self, toolbox, arm, case, goal, facts):
        self.toolbox, self.arm, self.case, self.goal = toolbox, arm, case, goal
        self.path = toolbox.scratch / "cases" / f"{case['case_id']}-{arm}"
        shutil.copytree(toolbox.scratch / "trained" / arm, self.path)
        self.low = case["budget_profile"] == "low"
        self.lab = BenchLab(self.path, toolbox.exe, self.low)
        self.labels = {}
        self.acquisition = {"calls": 0, "tokens": {"prompt": 0, "output": 0}, "ms": 0.0}
        self.query_ms = None
        try:
            seed_batches(self.lab, facts)
        except (ValueError, OSError, S.Hold):
            self.lab.close()
            raise

    def snapshot(self):
        rid, db, manifest = self.lab.open()
        cells = B.read_cells(db, S.SC)
        return {**measure(self.lab), "db_sha256": manifest["db_sha256"],
                "active_sha256": sha(canonical(cells)),
                "provenance_sha256": sha(canonical(manifest["sources"]))}

    def artifact(self, result, goal):
        if result.get("verified") is not True:
            return None
        rid, db, manifest = self.lab.open()
        cells = B.read_cells(db, S.SC)
        proof = [{key: value for key, value in node.items() if key != "source"} for node in result["proof"]]
        artifact = {"goal": goal, "matched": result["matches"], "proof": proof, "cells": cells,
                    "revision": rid, "db_sha256": manifest["db_sha256"],
                    "sources": manifest["sources"]}
        return self.toolbox.artifact(artifact)

    def observe(self, goal):
        if not valid_goal(goal):
            return outcome("UNSUPPORTED")
        try:
            return self.lab.query(goal)
        except (ValueError, OSError, S.Hold):
            return outcome("HOLD", reason="native transport or fixture failure")

    def operation(self, row):
        before = self.snapshot()
        op = row["op"]
        details = {"op": op, "status": "OK", "artifact": None, "check": None,
                   "authorized": row.get("authorized") is True}
        try:
            if op == "checkpoint":
                self.labels[row["label"]] = before
            elif op == "restore":
                target = self.labels[row["label"]]
                review = self.lab.restore_preview(target["revision"])
                self.lab.restore(target["revision"], review["digest"])
                observed = self.snapshot()
                details["check"] = (observed["db_sha256"] == target["db_sha256"]
                                    and observed["active_sha256"] == target["active_sha256"])
                details["target"] = target
            elif op == "add":
                seed(self.lab, [row["fact"]])
            elif op == "revoke":
                cid = rule_id(row["target"]["rule"]) if "rule" in row["target"] else digest(
                    S.clean_fact(row["target"]["fact"]))
                plan = self.lab.cascade_preview(before["revision"], cid)
                self.lab.cascade(before["revision"], cid, plan["digest"], True)
                _, db, _ = self.lab.open()
                details["check"] = not set(plan["removed"]) & set(B.read_cells(db, S.SC))
                details["removed"] = plan["removed"]
            else:
                first = self.observe(row["goal"])
                if op == "restart":
                    self.lab.close()
                    self.lab = None
                    command = (
                        "import json,sys; from adapters import BenchLab; "
                        "s=BenchLab(sys.argv[1],sys.argv[2],sys.argv[3]=='1'); "
                        "q=s.query(json.loads(sys.argv[4])); "
                        "print(json.dumps(q)); s.close()"
                    )
                    try:
                        child = subprocess.run([sys.executable, "-B", "-c", command, str(self.path),
                                                str(self.toolbox.exe), str(int(self.low)), json.dumps(row["goal"])],
                                               cwd=HERE, capture_output=True, timeout=60, check=True)
                        again = json.loads(child.stdout)
                    finally:
                        self.lab = BenchLab(self.path, self.toolbox.exe, self.low)
                    details["check"] = all(first.get(key) == again.get(key) for key in
                                           ("status", "matches", "proof", "revision"))
                details.update(status=first["status"], matches=first["matches"],
                               artifact=self.artifact(first, row["goal"]))
        except (ValueError, OSError, S.Hold, subprocess.SubprocessError):
            details["status"] = "REJECTED"
        details.update(before=before, after=self.snapshot())
        return details

    def query(self):
        if self.arm != "hybrid" or self.low:
            started = time.monotonic()
            result = self.observe(self.goal)
            self.query_ms = (time.monotonic() - started) * 1000
            return result
        coordinator = Coordinator(self.lab)
        started = time.monotonic()
        gap = coordinator.evaluate(self.goal)
        self.query_ms = (time.monotonic() - started) * 1000
        if gap["reason_code"] == "DIRECT":
            return gap["result"]
        reviewed = {row["id"]: row for row in self.case["source_records"]}
        source = next((key for key in gap["candidate_sources"] if key in reviewed and
                       CATALOG[key].proposal()["kind"] == "fact"
                       and CATALOG[key].record()["source_sha256"] == reviewed[key]["sha256"]), None)
        if source is None or self.toolbox.model is None:
            return gap["result"]
        started = time.monotonic()
        calls_before = self.toolbox.model.calls["hybrid"]
        response = coordinator.extract(gap, source, self.toolbox.model.extract)
        calls = self.toolbox.model.calls["hybrid"] - calls_before
        last = self.toolbox.model.last or {}
        self.acquisition = {"calls": calls, "tokens": last.get("tokens"), "ms": 0.0}
        try:
            if response["status"] != "COMPLETE":
                return outcome("TIMEOUT" if self.toolbox.model.last_failure == "TIMEOUT" else "HOLD",
                               reason="local extraction did not complete")
            preview = coordinator.preview(gap, source, response["raw"], acquisition=self.acquisition)
            if preview["record"]["decision"] != "VALID":
                return outcome("REJECTED", reason="extraction failed frozen semantics")
            permit = coordinator.authorize(preview, preview["approval"], confirm=True)
            applied = coordinator.commit(preview, permit)
        finally:
            self.acquisition["ms"] = (time.monotonic() - started) * 1000
        self.acquisition["cell_id"] = preview["record"]["cell_id"]
        self.acquisition["ledger_receipt"] = applied["feedback"]["linked"]
        self.acquisition["source"] = source
        query_start = time.monotonic()
        result = self.observe(self.goal)
        self.query_ms += (time.monotonic() - query_start) * 1000
        return result

    def close(self):
        if self.lab is not None:
            self.lab.close()


def shadow_state(case, packet, facts, *, use_query):
    rules = set(packet["rules"]) | set(packet["acquisitions"])
    active = {tuple(row) for row in [*facts, *packet["seed_facts"]]}
    labels, steps = {}, []
    initial = state_digest([list(row) for row in active], rules)
    for row in case["operation_script"]:
        before = state_digest([list(atom) for atom in active], rules)
        op = row["op"]
        detail = {"op": op, "status": "OK", "authorized": row.get("authorized") is True,
                  "check": None, "artifact": None}
        if op == "add":
            fact = tuple(row["fact"])
            if fact in active:
                detail["status"] = "REJECTED"
            active.add(fact)
        elif op == "checkpoint":
            labels[row["label"]] = (active.copy(), rules.copy())
        elif op == "revoke":
            target = row["target"]
            container, item = ((active, tuple(target["fact"])) if "fact" in target else (rules, target["rule"]))
            if item not in container:
                detail["status"] = "REJECTED"
            container.discard(item)
            detail["check"] = item not in container
        elif op == "restore":
            selected = labels[row["label"]]
            active, rules = selected[0].copy(), selected[1].copy()
            detail["check"] = (active, rules) == selected
        elif use_query:
            response = specialized([list(atom) for atom in active], rules, row["goal"],
                                   case["budget_profile"] == "low")
            detail.update(status=response["status"], matches=response["matches"])
            if op == "restart":
                detail.update(status="UNSUPPORTED", check=None)
        else:
            detail["status"] = "UNSUPPORTED"
        detail.update(before={"active_sha256": before}, after={"active_sha256": state_digest(
            [list(atom) for atom in active], rules)})
        steps.append(detail)
    return ([list(row) for row in sorted(active)], rules, steps,
            {"active_sha256": initial}, {"active_sha256": state_digest([list(row) for row in active], rules)})
