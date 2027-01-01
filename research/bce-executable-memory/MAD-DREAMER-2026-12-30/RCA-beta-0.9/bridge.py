"""Experimental single-owner RCA/AEGIS research bridge; no execution or host hooks.

Requires the real installed AEGIS modules, existing owner ACE/APM journal and
Alpha checkpoint. All authorization and evidence receipts are caller-reviewed
metadata, not authenticated proof. One trusted writer; no atomic cross-store
commit. A lost/partial reservation is HOLD, never replay/refund.
"""
from __future__ import annotations
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREFIX = "rca-beta-09:"
FILES = ("ace", "apm", "akg", "ppe", "strategy", "control")
ROOT = Path(os.environ["AEGIS_SCRIPTS"]).resolve()
manifest = json.loads((HERE / "interface-pins.json").read_text())
for name in FILES:
    if hashlib.sha256((ROOT / (name + ".py")).read_bytes()).hexdigest() != manifest["sha256"][name]:
        raise RuntimeError("HOLD: AEGIS interface version drift: " + name)
sys.path.insert(0, str(ROOT))
for name in FILES:
    mod = importlib.import_module(name)
    if Path(mod.__file__).resolve() != ROOT / (name + ".py"):
        raise RuntimeError("HOLD: shadowed AEGIS module: " + name)
import ace, apm, akg, ppe, strategy, control
sys.path.insert(0, str(HERE.parent / "RCA-alpha-0.2"))
import adaptive as alpha
if Path(alpha.__file__).resolve() != HERE.parent / "RCA-alpha-0.2" / "adaptive.py":
    raise RuntimeError("HOLD: shadowed Alpha")
if hashlib.sha256(Path(alpha.__file__).read_bytes()).hexdigest() != manifest["alpha_sha256"]:
    raise RuntimeError("HOLD: Alpha source drift")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


class Bridge:
    """Only ACE-anchored research cycles. Ordinary AEGIS work stays outside RCA.
    No new ACE/APM store, automatic memory writes, prompt activation, or new
    authority. Dynamic recursive discovery must first be reviewed in ACE;
    a changed frontier requires a separately reviewed handoff (not a reset).
    """
    def __init__(self, journal, contract, scope, checkpoint, *, verifier_id,
                 mode="RCA-AUTO", auto_cap=3, dependencies=(), expected_digest=None):
        require(isinstance(journal, ace.Convergence), "existing ACE journal required")
        root = ace.contract_fields(contract)
        require(apm.scope_ok(scope) and scope["project"] == root["project"]
                and scope["version"] == root["revision"], "scope/revision mismatch")
        require(isinstance(dependencies, (tuple, list)) and all(isinstance(d,str) and d for d in dependencies)
                and len(set(dependencies)) == len(dependencies), "invalid dependency view")
        self.journal, self.contract, self.scope = journal, alpha.clone(contract), alpha.clone(scope)
        self.dependencies = sorted(dependencies)
        state = journal.snapshot(self.contract)
        self.plan_id = state["plan_id"]
        # Required existing canonical questions only. Optional ACE research can
        # run via the original coordinator, but cannot create new RCA authority.
        self.questions = {q["id"]: q for q in state["questions"].values() if q["required"]}
        self.initial_snapshot = alpha.digest(state["initial_questions"])
        self.binding = alpha.digest([root, contract["contract_id"], self.plan_id, self.scope,
                                     self.dependencies, self.initial_snapshot])
        rca_contract = alpha.make_contract(self.binding, root["revision"], verifier_id,
                                           {q: [] for q in self.questions}, mode=mode, auto_cap=auto_cap)
        self.identity = alpha.digest(rca_contract)
        self.marker = PREFIX + self.identity + ":"
        # Confirm ACE frontier and historical usage before creating any checkpoint.
        attempts = self._bridge_attempts(state)
        path = Path(checkpoint)
        if path.exists():
            require(expected_digest is not None, "retained checkpoint digest required on resume")
            self.rca = alpha.AdaptiveController.resume(path, rca_contract,
                                                        expected_digest=expected_digest, min_spent=len(attempts))
        else:
            require(not attempts and expected_digest is None, "HOLD: missing retained RCA checkpoint")
            require(not state["resolved"], "HOLD: existing resolutions need reviewed handoff")
            self.rca = alpha.AdaptiveController(rca_contract, path)
        self.active = None
        self.fault = False

    def _bridge_attempts(self, state):
        rows = [a for a in state["attempts"] if a["strategy"].startswith(PREFIX)]
        require(all(a["strategy"].startswith(self.marker) for a in rows),
                "HOLD: previous RCA binding differs; no reset")
        return rows

    def _observe(self):
        root = ace.contract_fields(self.contract)
        require(self.binding == alpha.digest([root, self.contract["contract_id"], self.plan_id, self.scope,
                                             self.dependencies, self.initial_snapshot]), "HOLD: bound context drift")
        state = self.journal.snapshot(self.contract)
        require(state["plan_id"] == self.plan_id and alpha.digest(state["initial_questions"]) == self.initial_snapshot,
                "HOLD: ACE plan drift")
        require({q["id"]:q for q in state["questions"].values() if q["required"]} == self.questions,
                "HOLD: required frontier drift")
        attempts = self._bridge_attempts(state)
        require(len(attempts) == self.rca.spent, "HOLD: unmatched cross-store reservation")
        return state

    def _passed(self):
        return set(self.rca.best["proof"]["passed"]) if self.rca.best else set()

    def baseline(self, candidate, verifier):
        self._observe()
        proof = verifier(alpha.clone(candidate))
        require(set(proof["passed"]) == set(self.journal.status(self.contract)["resolved"]),
                "baseline must match existing ACE resolutions")
        self.rca.baseline(candidate, lambda _: proof)

    def context(self):
        """Actual AEGIS compiler + AKG projection over existing APM/ACE.
        Returned memory/graph hints are data, never prompt authority.
        """
        self._observe()
        return control.prepare(self.journal, self.contract, self.scope["phase"], self.scope,
                               current_dependencies=self.dependencies)

    def status(self):
        try:
            self._observe()
            a = self.journal.status(self.contract)
            r = self.rca.decision()
            if self.fault or a["pending"] or r["status"] in ("PENDING", "HOLD_PENDING", "HOLD_CHECKPOINT"):
                decision = "HOLD_RECONCILE"
            elif r["status"] in ("CANCELLED", "HOLD_OWNER_AUTHORITY"):
                decision = r["status"]
            elif set(a["resolved"]) & set(self.questions) != self._passed():
                decision = "HOLD_EVIDENCE_DIVERGENCE"
            elif a["decision"] in ("REFOCUS", "HANDOFF_SEALED"):
                decision = "HOLD_AEGIS"
            elif not a["missing_required"] and r["status"] == "COMPLETE":
                decision = "READY_FOR_AEGIS_REVIEW"
            elif a["remaining_units"] == 0:
                decision = "HOLD_ACE_LIMIT"
            else:
                decision = r["status"]
            return {"decision": decision, "ace": a, "rca": r,
                    "checkpoint": self.rca.checkpoint_digest, "final_acceptance": False,
                    "assurance": "LOCAL_GUIDED_METADATA_ONLY"}
        except (ValueError, RuntimeError, OSError):
            return {"decision":"HOLD_RECONCILE", "final_acceptance":False,
                    "assurance":"LOCAL_GUIDED_METADATA_ONLY"}

    def _authorization(self, question, route, auth):
        expected = {"owner_lock": self.contract["owner_lock"], "contract_id": self.contract["contract_id"],
                    "plan_id": self.plan_id, "scope": self.scope, "question": question,
                    "strategy": route, "action": "research"}
        require(isinstance(auth, dict) and set(auth) == set(expected) | {"receipt", "cognitive_control"}
                and all(auth[k] == v for k,v in expected.items()), "owner authorization binding mismatch")
        require(isinstance(auth["receipt"], str) and bool(auth["receipt"].strip()), "owner receipt required")
        c = auth["cognitive_control"]
        require(isinstance(c, dict) and set(c) == {"provider", "control", "decision", "ref"}
                and c["provider"] == "AI-Psychiatry" and c["decision"] == "CONTINUE"
                and all(isinstance(c[k],str) and c[k].strip() for k in ("control","ref")),
                "one reviewed AI-Psychiatry control required; hold overrides RCA")
        # No recursive invocation or authority grant; attestation only.
        require("research" in self.contract["locked"]["allowed"], "research not authorized in frozen owner contract")

    def reserve(self, question, route, auth, *, changed_evidence=None):
        require(self.active is None and not self.fault, "HOLD: active/uncertain reservation")
        alpha.ident(route)
        self._authorization(question, route, auth)
        state = self._observe()
        s = self.status()
        require(s["decision"] == "CONTINUE" or (s["decision"] == "HOLD_UNRESOLVED"
                and changed_evidence is not None), "HOLD: controller or coordinator not ready")
        require(question in self.questions and question not in self._passed(), "unknown/resolved required question")
        q = self.questions[question]
        rule = next(r for r in self.contract["rules"] if r["id"] == q["obligation"])
        require(rule["trigger"] == self.scope["phase"] or self.scope["phase"] == "accept",
                "question is outside current phase")
        require(rule["resource"] not in self.contract["missing"]
                and rule["id"] not in s["ace"]["blocked_obligations"],
                "HOLD: affected obligation only")
        require(self.contract["status"] in ("READY_GUIDED","PARTIAL_HOLD"), "AEGIS conflict")
        # Preview Alpha on a replayed in-memory controller before ACE reserves.
        # This is a read of the frozen Alpha event schema, never an Alpha edit.
        preview = alpha.AdaptiveController(self.rca.contract)
        for event in self.rca._payload()["events"]:
            preview._record(event["kind"], **{k:v for k,v in event.items() if k != "kind"})
        if changed_evidence is not None:
            require(isinstance(changed_evidence,list), "reviewed evidence list required")
            preview.reconsider(question,route,changed_evidence)
        preview.reserve(question,route)
        # ACE first: its pending reservation is a durable fence if Alpha fails.
        c_ref = alpha.digest(changed_evidence) if changed_evidence is not None else None
        reserved = self.journal.begin(self.contract, question, self.marker + route,
                                      change_ref=c_ref, relevance_reviewed=True, ppe_depth=0)
        try:
            if changed_evidence is not None:
                self.rca.reconsider(question, route, changed_evidence)
            ticket = self.rca.reserve(question,route)
        except Exception:
            self.fault = True
            raise
        self.active = {"attempt":reserved["attempt_id"], "ticket":ticket, "question":question,
                       "route":route, "authorization_ref":auth["receipt"]}
        return {"reservation":alpha.clone(self.active), "ace_remaining":reserved["remaining"],
                "rca_spent":self.rca.spent, "checkpoint":self.rca.checkpoint_digest,
                "dispatch":"CALLER_ONLY", "host_activation":"NOT_VERIFIED"}

    def finish(self, reservation, candidate, verifier, *, receipt, findings):
        require(not self.fault and self.active is not None and reservation == self.active,
                "reservation identity mismatch")
        self._observe()
        proof = verifier(alpha.clone(candidate))
        prior = self._passed()
        question = self.active["question"]
        require(set(proof["passed"]) <= prior | {question}, "unreserved mandatory gate claim")
        require(receipt in proof["refs"], "proof must bind inspected ACE receipt")
        require(isinstance(findings,list), "findings required")
        # Neither store can be rolled back across the other; failure after this
        # point leaves a durable ACE pending effect and requires reconciliation.
        try:
            gain = self.rca.finish(self.active["ticket"], candidate, lambda _: proof)
            resolved = question in self._passed() and question not in prior
            self.journal.finish(self.contract,self.active["attempt"],outcome="INSPECTED",
                                receipt=receipt,findings=findings,resolved=resolved,
                                recoverable=not resolved)
        except Exception:
            self.fault = True
            raise
        self.active = None
        return {"gain":gain, "resolved":resolved, **self.status()}

    def block(self, reservation, receipt):
        require(not self.fault and self.active is not None and reservation == self.active,
                "reservation identity mismatch")
        self._observe()
        try:
            self.rca.block(self.active["ticket"], [receipt])
            self.journal.finish(self.contract,self.active["attempt"],outcome="BLOCKED",receipt=receipt)
        except Exception:
            self.fault = True
            raise
        self.active = None
        return self.status()

    def cancel(self):
        # If an effect may be pending, keep the ACE fence intact.
        self.rca.cancel()
        return self.status()

    def propose_ppe(self, attempt_id, observation, guidance):
        """Actual ACE evidence-linked PPE draft; never activate or recurse."""
        require(not self.fault and self.active is None, "HOLD: pending beta action")
        self._observe()
        require(self.status()["decision"] not in ("HOLD_RECONCILE","HOLD_AEGIS","CANCELLED","HOLD_OWNER_AUTHORITY"),
                "HOLD: coordinator not ready for review")
        require(observation["phase"] == self.scope["phase"], "PPE phase mismatch")
        return self.journal.propose_candidate(self.contract, attempt_id, observation, guidance)
