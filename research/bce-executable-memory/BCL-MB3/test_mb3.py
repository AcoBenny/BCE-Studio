"""Observed MB3 scoped controls. Solver-policy fixtures are explicitly synthetic."""

import argparse
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from catalog import CATALOG, CATALOG_SHA256, fact_fields
from coordinator import (B, C, ENGINE_SHA256, Lab, MAX_RECORDS, S, Coordinator,
                         classify, digest, engine_sha, envelope, initialize)
from normalizer import normalize


def raw(fields):
    return json.dumps(fields, ensure_ascii=False).encode()


def proposal(predicate, value, **extra):
    return raw({**fact_fields(predicate, "c0", value), **extra})


def test_normalization(predicate, value, unit, expected, extra):
    def test(self):
        source = proposal(predicate, value, **extra)
        if expected is None:
            with self.assertRaises((ValueError, UnicodeError)):
                normalize(source, unit)
        else:
            result = normalize(source, unit)
            self.assertEqual(result["proposal"]["value"], expected)
            self.assertEqual(result["raw_sha256"], C.sha(source))
            self.assertEqual(set(result["proposal"]), set(C.FIELDS))
    return test


NORMALIZATION = (
    ("voltage", "24 V", None, "24", {}),
    ("voltage", "24000 mV", None, "24", {}),
    ("voltage", "  0.024 kV  ", None, "24", {}),
    ("voltage", "25 V", None, "25", {}),
    ("voltage", "24", "V", "24", {}),
    ("voltage", "24", None, "24", {"unit": "V"}),
    ("voltage", "-1/4 V", None, "-1/4", {}),
    ("voltage", "+0 V", None, "0", {}),
    ("current", "500 mA", None, "1/2", {}),
    ("current", "250 uA", None, "1/4000", {}),
    ("resistance", "2 kΩ", None, "2000", {}),
    ("resistance", "3 ohm", None, "3", {}),
    ("resistance", "1/2 Ohm", None, "1/2", {}),
    ("power", "1 kW", None, "1000", {}),
    ("power", "500 mW", None, "1/2", {}),
    ("voltage", "24 A", None, None, {}),
    ("power", "24 VA", None, None, {}),
    ("power", "24 var", None, None, {}),
    ("current", "24 a", None, None, {}),
    ("voltage", "24  V", None, None, {}),
    ("voltage", "24 V A", None, None, {}),
    ("voltage", "24 V", None, None, {"unit": "V"}),
    ("voltage", "24", None, None, {}),
    ("voltage", "24", "A", None, {}),
    ("voltage", "24\tV", None, None, {}),
    ("voltage", "２４ V", None, None, {}),
    ("voltage", "24\u00a0V", None, None, {}),
    ("voltage", "1e2 V", None, None, {}),
    ("voltage", "24,0 V", None, None, {}),
    ("voltage", "(12+12) V", None, None, {}),
    ("voltage", "24/0 V", None, None, {}),
    ("voltage", "1234567890123456789 V", None, None, {}),
    ("voltage", "1.1234567890 V", None, None, {}),
    ("voltage", "NaN V", None, None, {}),
    ("voltage", "Infinity V", None, None, {}),
    ("resistance", "0 Ω", None, None, {}),
    ("resistance", "-3 Ω", None, None, {}),
)


class Normalization(unittest.TestCase):
    def test_duplicate_key(self):
        bad = proposal("voltage", "24 V").replace(b'"kind":', b'"kind":"fact","kind":')
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            normalize(bad)

    def test_receipt_digest(self):
        with self.assertRaisesRegex(ValueError, "Raw digest mismatch"):
            normalize(proposal("voltage", "24 V"), expected_raw_sha="0" * 64)

    def test_bounds_and_injection(self):
        for sample in (b" " * 65537, b"\xff", b'{"value":"24","shell":"cmd /c echo test"}'):
            with self.subTest(sample=sample[:10]), self.assertRaises((ValueError, UnicodeError)):
                normalize(sample)

    def test_rules(self):
        source = CATALOG["power-v1"].proposal()
        self.assertEqual(normalize(raw(source))["proposal"], source)
        for change in ({"unit": "W"}, {"value": "24"}, {"op": "eval"}, {"predicate": "invented"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                normalize(raw({**source, **change}))

    def test_equivalent_encoding_digests(self):
        left, right = (normalize(proposal("voltage", text)) for text in ("24 V", "24000 mV"))
        self.assertNotEqual(left["raw_sha256"], right["raw_sha256"])
        self.assertEqual(left["canonical_sha256"], right["canonical_sha256"])


for index, case in enumerate(NORMALIZATION, 1):
    setattr(Normalization, f"test_control_{index:02}", test_normalization(*case))


class Policy(unittest.TestCase):
    def test_solver_receipts(self):
        # This table probes routing policy, including states the Studio UI
        # cannot expose through a typed positive query in this pilot.
        cases = [
            ("OK", True, "", "DIRECT"), ("OK", False, "", "PROOF_UNVERIFIED"),
            ("REFUTED", False, "", "EXPLICIT_CONTRARY"), ("UNKNOWN", False, "", "LOOKUP_CATALOG"),
            ("CONFLICT", False, "", "CONFLICT_RECONCILE"), ("HOLD", False, "work budget", "WORK_BUDGET"),
            ("HOLD", False, "unsupported concept", "UNSUPPORTED_CONCEPT"),
            ("HOLD", False, "engine exit", "TRANSPORT_OR_OTHER_HOLD"),
        ]
        for status, verified, reason, want in cases:
            with self.subTest(status=status, reason=reason):
                self.assertEqual(classify(dict(status=status, verified=verified, reason=reason)), want)


class NativeCase(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.path = initialize(Path(scratch.name) / "lab")
        self.lab = Lab(self.path, EXE)
        self.addCleanup(lambda: self.lab and self.lab.close())
        self.co = Coordinator(self.lab)

    def seed(self, facts, rules=()):
        data = {"source": "owned synthetic MB3 fixture", "facts": facts, "rules": list(rules)}
        return self.lab.commit(data, self.lab.preview(data)["digest"])

    def fact_preview(self, text="24 V", **extra):
        gap = self.co.evaluate(["voltage", "c0", "?v"])
        return self.co.preview(gap, "voltage-c0", proposal("voltage", text, **extra))

    def commit(self, preview):
        return self.co.commit(preview, self.co.authorize(preview, preview["approval"], confirm=True))

    def fingerprint(self):
        rid, db, _ = self.lab.open()
        return rid, C.sha(B.file_state(db))


class Routing(NativeCase):
    def test_native_query_receives_pilot_budget(self):
        from coordinator import FixedRuntime
        self.seed([["voltage", "c0", "24"]])
        request = FixedRuntime.request
        observed = []
        def capture(runtime, body, write=False):
            if body["op"] == "query":
                observed.append((body.get("budget"), write))
            return request(runtime, body, write)
        with patch.object(FixedRuntime, "request", capture):
            self.assertTrue(self.lab.query(["voltage", "c0", "?v"])["verified"])
        self.assertEqual(observed, [(20000, False)])

    def test_direct_has_zero_model_calls(self):
        self.seed([["voltage", "c0", "24"]])
        gap = self.co.evaluate(["voltage", "c0", "?v"])
        self.assertEqual((gap["reason_code"], gap["query_model_calls"], self.co.model_calls), ("DIRECT", 0, 0))

    def test_no_source_abstains(self):
        self.assertEqual(self.co.auto_step(["voltage", "nobody", "?v"], "")["action"], "NO_ADMISSION")

    def test_missing_premise(self):
        self.seed([["voltage", "c1", "12"]], ["ohm-current"])
        gap = self.co.evaluate(["power", "c1", "?v"])
        self.assertEqual(gap["missing_evidence"], ["current"])
        self.assertEqual(gap["candidate_sources"], [])

    def test_explicit_current_does_not_replace_held_out_power_oracle_premise(self):
        self.seed([["voltage", "c1", "12"], ["current", "c1", "4"]])
        before = self.fingerprint()
        gap = self.co.evaluate(["power", "c1", "?v"])
        self.assertEqual(gap["reason_code"], "MISSING_EVIDENCE")
        self.assertEqual(gap["missing_evidence"], ["reviewed_ohm_current_rule"])
        self.assertEqual(gap["candidate_sources"], [])
        self.assertEqual(self.fingerprint(), before)

    def test_unsupported_schema_exits_before_solver(self):
        with patch.object(self.lab, "query", side_effect=AssertionError("solver ran")):
            self.assertEqual(self.co.evaluate(["power_va", "c0", "?v"])["reason_code"], "UNSUPPORTED_CONCEPT")

    def test_real_conflict_refused(self):
        self.seed([["voltage", "c0", "24"], ["voltage", "c0", "25"]])
        before = self.fingerprint()
        gap = self.co.evaluate(["voltage", "c0", "?v"])
        self.assertEqual(gap["reason_code"], "CONFLICT_RECONCILE")
        self.assertFalse(gap["result"]["verified"])
        self.assertEqual(self.fingerprint(), before)

    def test_transport_failure_refused(self):
        before = self.fingerprint()
        with patch.object(self.lab, "query", side_effect=OSError("test failure")):
            gap = self.co.evaluate(["voltage", "c0", "?v"])
        self.assertEqual(gap["solver_status"], "HOLD")
        self.assertEqual(self.fingerprint(), before)

    def test_stale_gap_and_forged_gap(self):
        gap = self.co.evaluate(["voltage", "c0", "?v"])
        with self.assertRaisesRegex(ValueError, "not issued"):
            self.co.preview({**gap, "goal": ["voltage", "forged", "?v"]}, "voltage-c0")
        self.seed([["edge", "a", "b"]])
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.co.preview(gap, "voltage-c0")

    def test_timeout_once_and_persisted_hold(self):
        gap = self.co.evaluate(["voltage", "c0", "?v"])
        def request(meta, *, limit, timeout):
            self.assertEqual((limit, timeout), (256, 90))
            raise TimeoutError("test timeout")
        self.assertEqual(self.co.extract(gap, "voltage-c0", request)["reason"], "MODEL_UNAVAILABLE")
        self.assertEqual(self.co.extract(gap, "voltage-c0", request)["reason"], "REPEATED_GAP")
        before = self.fingerprint()[1]
        self.commit(self.co.review_failure(gap, "voltage-c0"))
        self.assertEqual(self.lab.registry()["records"][-1]["decision"], "HOLD")
        self.assertEqual(self.fingerprint()[1], before)

    def test_truncated_correction_uses_changed_cap(self):
        gap = self.co.evaluate(["voltage", "c0", "?v"])
        calls = []
        def request(meta, *, limit, timeout):
            calls.append(limit)
            return {"status": "TRUNCATED", "raw": b'{"value":'}
        self.co.extract(gap, "voltage-c0", request)
        self.co.extract(gap, "voltage-c0", request, corrected=True)
        self.assertEqual(self.co.extract(gap, "voltage-c0", request)["reason"], "REPEATED_GAP")
        self.assertEqual(calls, [256, 512])

    def test_repeated_corrected_proposal_rejected(self):
        gap = self.co.evaluate(["voltage", "c0", "?v"])
        self.co.extract(gap, "voltage-c0", lambda *_a, **_kw: {"status": "TRUNCATED", "raw": b"same"})
        repeated = self.co.extract(gap, "voltage-c0", lambda *_a, **_kw: {"status": "COMPLETE", "raw": b"same"},
                                   corrected=True)
        self.assertEqual(repeated["reason"], "REPEATED_PROPOSAL")

    def test_global_model_budget(self):
        goals = [("voltage", "c0"), ("voltage", "c_lab"), ("resistance", "c_lab"),
                 ("current", "c_aux"), ("power", "c_aux")]
        results = []
        for predicate, entity in goals:
            gap = self.co.evaluate([predicate, entity, "?v"])
            results.append(self.co.extract(gap, gap["candidate_sources"][0],
                lambda *_a, **_kw: {"status": "COMPLETE", "raw": b"{}"}))
        self.assertEqual(self.co.model_calls, 4)
        self.assertEqual(results[-1]["reason"], "MODEL_BUDGET")

    def test_local_gap_budget(self):
        for _ in range(12):
            self.co.evaluate(["unsupported", "c0", "?v"])
        self.assertEqual(self.co.evaluate(["voltage", "c0", "?v"])["reason_code"], "GAP_BUDGET")

    def test_manual_approval_and_forged_draft(self):
        before = self.fingerprint()
        preview = self.fact_preview()
        self.assertEqual(preview["record"]["decision"], "VALID")
        self.assertEqual(self.fingerprint(), before)
        with self.assertRaisesRegex(ValueError, "Explicit"):
            self.co.authorize(preview, preview["approval"], confirm=False)
        row = {**preview["record"], "source": "forged"}
        with self.assertRaisesRegex(ValueError, "not issued"):
            self.co.authorize({"record": row, "approval": digest(row)}, digest(row), confirm=True)

    def test_permit_scope_and_exact_catalog(self):
        with self.assertRaisesRegex(ValueError, "permit"):
            self.co.preauthorize("0" * 64, ["voltage-c0"], ["fact"], 1, confirm=True)
        permit = self.co.preauthorize(CATALOG_SHA256, ["ro-voltage-fixture"], ["fact"], 1, confirm=True)
        before = self.fingerprint()
        with self.assertRaisesRegex(ValueError, "scope"):
            self.co.auto_step(["voltage", "c0", "?v"], permit)
        self.assertEqual(self.fingerprint(), before)


class Lifecycle(NativeCase):
    def test_wrong_magnitude_persists_without_db_write(self):
        before = self.fingerprint()[1]
        self.assertEqual(self.commit(self.fact_preview("25 V"))["decision"], "INVALID")
        self.assertEqual(self.fingerprint()[1], before)
        self.assertFalse(self.lab.query(["voltage", "c0", "?v"])["verified"])

    def test_wrong_entity_and_wrong_unit_never_admitted(self):
        before = self.fingerprint()[1]
        self.assertEqual(self.commit(self.fact_preview("24 V", entity="wrong"))["decision"], "INVALID")
        self.assertEqual(self.commit(self.fact_preview("24 A"))["decision"], "INSUFICIENT")
        self.assertEqual(self.fingerprint()[1], before)

    def test_approval_is_single_use_and_stale_grant_fails(self):
        preview = self.fact_preview()
        grant = self.co.authorize(preview, preview["approval"], confirm=True)
        self.seed([["edge", "a", "b"]])
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.co.commit(preview, grant)
        with self.assertRaisesRegex(ValueError, "consumed"):
            self.co.commit(preview, grant)

    def test_competing_writer_refused(self):
        with self.assertRaises(FileExistsError):
            Lab(self.path, EXE)
        self.assertEqual(self.lab.state()["total"], 0)

    def test_uncertain_publication_reconciles_once(self):
        preview = self.fact_preview()
        original = self.lab.publish
        def published_then_failed(*args):
            original(*args)
            raise OSError("test after CURRENT")
        with patch.object(self.lab, "publish", side_effect=published_then_failed) as publish:
            result = self.commit(preview)
        self.assertTrue(result["reconciled"])
        self.assertTrue(result["feedback"]["resolved"])
        self.assertEqual(publish.call_count, 1)
        self.assertTrue(self.co.blocked)
        self.assertEqual(len(self.lab.registry()["records"]), 1)

    def test_unpublished_failure_blocks_replay(self):
        before = self.fingerprint()
        preview = self.fact_preview()
        with patch.object(self.lab, "publish", side_effect=OSError("test before CURRENT")) as publish:
            with self.assertRaisesRegex(OSError, "before CURRENT"):
                self.commit(preview)
        self.assertEqual(publish.call_count, 1)
        self.assertEqual(self.fingerprint(), before)
        self.assertTrue(self.co.blocked)

    def test_ledger_exhaustion_preserves_db(self):
        rid, db, manifest = self.lab.open()
        rows = [envelope({"decision": "INSUFICIENT", "source": f"fixture-{i}"}, "test")
                for i in range(MAX_RECORDS)]
        self.lab.publish(db, manifest["sources"], rid, rows)
        before = self.fingerprint()
        with self.assertRaisesRegex(ValueError, "Ledger capacity"):
            self.commit(self.fact_preview())
        self.assertEqual(self.fingerprint(), before)

    def test_admission_cap_refuses_additional_approved_write(self):
        preview = self.fact_preview()
        before = self.fingerprint()
        self.co.admissions = 8
        with self.assertRaisesRegex(ValueError, "Admission budget"):
            self.commit(preview)
        self.assertEqual(self.fingerprint(), before)

    def test_provenance_tamper_fails_closed(self):
        self.commit(self.fact_preview())
        rid, db, manifest = self.lab.open()
        file = db.with_name("manifest.json")
        saved = file.read_bytes()
        manifest["learning"][0]["source_sha256"] = "0" * 64
        file.write_bytes(S.encode(manifest))
        with self.assertRaisesRegex(ValueError, "Revision integrity"):
            self.lab.registry()
        file.write_bytes(saved)
        self.assertEqual(self.lab.open()[0], rid)

    def test_fresh_process_and_cascade_restore_macro(self):
        self.seed([["voltage", "c1", "12"], ["resistance", "c1", "3"]], ["ohm-current"])
        goal = ["power", "c1", "?v"]
        grant = self.co.preauthorize(CATALOG_SHA256, ["power-v1"], ["rule"], 1, confirm=True)
        result = self.co.auto_step(goal, grant)
        self.assertTrue(result["feedback"]["resolved"])
        self.assertEqual(self.co.auto_step(goal, grant)["action"], "NO_ADMISSION")
        base = self.lab.open()[0]
        cid = self.lab.clues(base, "power")["candidates"][0]["id"]
        preview = self.lab.consolidate_preview(base, cid, goal)
        self.co.consolidate(base, cid, goal, preview["digest"], confirm=True)
        admitted = self.lab.open()[0]
        witness = self.lab.reuse(admitted, cid, goal)
        self.assertTrue(witness["verified"])
        self.assertEqual(witness["matches"], [["power", "c1", "48"]])
        self.lab.close()
        self.lab = None
        command = """import json,sys
from coordinator import Lab
with Lab(sys.argv[1],sys.argv[2]) as lab:
    rid=lab.open()[0]
    print(json.dumps(lab.reuse(rid,sys.argv[3],['power','c1','?v'])))
"""
        child = subprocess.run([sys.executable, "-B", "-c", command, str(self.path), str(EXE), cid],
                               cwd=Path(__file__).parent, capture_output=True, check=True, timeout=90)
        fresh = json.loads(child.stdout)
        self.assertEqual(fresh["revision"], admitted)
        self.assertEqual(fresh["proof"], witness["proof"])
        self.lab = Lab(self.path, EXE)
        dependency = preview["dependencies"][1]
        cascade = self.lab.cascade_preview(admitted, dependency)
        revoked = self.lab.cascade(admitted, dependency, cascade["digest"], True)
        self.assertFalse(self.lab.query(goal)["verified"])
        self.assertIn("REVOKED", [r["effective_status"] for r in self.lab.registry()["records"]])
        restored = self.lab.restore(admitted, self.lab.restore_preview(admitted)["digest"])
        self.assertEqual(self.lab.reuse(restored, cid, goal)["proof"], witness["proof"])
        self.assertIn(revoked, [row["revision"] for row in self.lab.history()])

    def test_ohm_rule_exact_scope(self):
        self.seed([["voltage", "new", "-7"], ["resistance", "new", "2"]])
        goal = ["current", "new", "?v"]
        permit = self.co.preauthorize(CATALOG_SHA256, ["ohm-v1"], ["rule"], 1, confirm=True)
        result = self.co.auto_step(goal, permit)
        self.assertTrue(result["feedback"]["resolved"])
        self.assertEqual(self.lab.query(goal)["matches"], [["current", "new", "-7/2"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("tests", nargs="*")
    args = parser.parse_args()
    EXE = args.exe.resolve()
    if engine_sha(EXE) != ENGINE_SHA256:
        parser.error("Exact MB2 native engine required")
    unittest.main(argv=[sys.argv[0], *args.tests], verbosity=2)
