"""MB4-only controls; no historical qualification is rerun."""

import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from development import fixture, write_fixture
from model import parse_standalone
from protocol import (ARMS, VERSION, canonical, file_sha, gold, input_seal, learning, read_lines, sha,
                      statement, strict, validate_case_set, write_json)
from runner import Bench, order, should_skip
from score import (add_tokens, audit_mutations, break_even, check_proof, comparable_matches,
                   percentile, result_row, score, tokens)

FREEZE = "a" * 64


class Protocol(unittest.TestCase):
    def test_strict_json_duplicate(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            strict(b'{"x":{"a":1,"a":2}}')

    def test_strict_json_depth(self):
        with self.assertRaisesRegex(ValueError, "depth"):
            strict(b"[" * 33 + b"0" + b"]" * 33)

    def test_strict_rejects_nonfinite_and_non_utf8(self):
        for sample in (b'{"v":NaN}', b'{"v":1e999}', b'{"v":"\xff"}'):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                strict(sample)

    def test_count_bounds_and_sealed_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            write_fixture(p / "input", p / "reviewer", FREEZE)
            seal = input_seal(p / "input", "DEVELOPMENT", FREEZE)
            input_path = p / "input/input.jsonl"
            self.assertEqual(seal["input_sha256"], file_sha(input_path))
            with self.assertRaisesRegex(ValueError, "line count"):
                read_lines(input_path, 1, statement)
            with input_path.open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "differ"):
                input_seal(p / "input", "DEVELOPMENT", FREEZE)

    def test_extra_file_is_refused_before_any_input_read(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            write_fixture(p / "input", p / "reviewer", FREEZE)
            (p / "input/gold.jsonl").write_text("private sentinel")
            with patch("protocol.json_file", side_effect=AssertionError("unexpected parse")):
                with self.assertRaisesRegex(ValueError, "input-only"):
                    input_seal(p / "input", "DEVELOPMENT", FREEZE)

    def test_schema_refuses_score_fields_and_blind_goal_leak(self):
        _, cases, _ = fixture()
        with self.assertRaisesRegex(ValueError, "fields"):
            statement({**cases[0], "expected_status": "OK"})
        with self.assertRaisesRegex(ValueError, "formal goal"):
            statement({**cases[2], "goal": ["voltage", "dev_ro", "?v"]})

    def test_frozen_operation_authority_and_order(self):
        _, cases, _ = fixture()
        case = cases[4]
        with self.assertRaisesRegex(ValueError, "authority"):
            step = {"op": "add", "fact": ["voltage", "x", "4"], "authorized": False}
            statement({**case, "operation_script": [step]})
        with self.assertRaisesRegex(ValueError, "Unsupported fixture operation"):
            statement({**case, "operation_script": [{"op": "exec", "command": "ignored"}]})
        with self.assertRaisesRegex(ValueError, "earlier checkpoint"):
            statement({**case, "operation_script": [{"op": "restore", "label": "before", "authorized": True}]})

    def test_case_ids_and_separation_of_independent_scope(self):
        _, cases, _ = fixture()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate_case_set([*cases, cases[0]], "DEVELOPMENT")
        with self.assertRaisesRegex(ValueError, "quotas"):
            validate_case_set(cases, "INDEPENDENT")

    def test_all_development_inputs_have_explicit_eligibility(self):
        packet, cases, requirements = fixture()
        learning(packet)
        for case, expected in zip(cases, requirements):
            statement(case)
            gold(expected)
            self.assertEqual(case["eligibility_tags"], expected["eligibility_by_arm"])
        with self.assertRaisesRegex(ValueError, "eligibility"):
            statement({**cases[0], "eligibility_tags": {"hybrid": None}})


class Execution(unittest.TestCase):
    def test_arms_rotated_once_and_repeatably(self):
        self.assertEqual(order(0), order(5))
        self.assertNotEqual(order(0), order(1))
        for slot in range(5):
            self.assertEqual({order(case)[slot] for case in range(5)}, set(ARMS))

    def test_elapsed_budget_and_ineligible_arm_have_distinct_status(self):
        self.assertEqual(should_skip(time.monotonic() - 0.1, True)[0], "NOT_RUN")
        self.assertEqual(should_skip(time.monotonic() + 5, False)[0], "UNSUPPORTED")
        self.assertIsNone(should_skip(time.monotonic() + 5, True))

    def test_qwen_language_context_never_receives_gold_or_goal(self):
        packet, cases, _ = fixture()
        seen = []
        class Fake:
            def standalone(self, context):
                seen.append(context)
                return {"status": "UNKNOWN", "matches": [], "verified": False}, {"calls": 1, "tokens": None}
        with tempfile.TemporaryDirectory() as td:
            bench = Bench(None, Path(td), Fake())
            row = bench.trial(packet, cases[2], "qwen", time.monotonic() + 60)
        self.assertEqual(row["query_model_calls"], 1)
        self.assertIsNone(row["query_tokens"])
        self.assertIsNone(row["parsed_goal"])
        self.assertNotIn("goal", seen[0])
        self.assertNotIn("expected_status", seen[0])
        self.assertEqual(seen[0]["question"], cases[2]["question"])

    def test_unavailable_model_keeps_explicit_row_and_unknown_tokens(self):
        packet, cases, _ = fixture()
        with tempfile.TemporaryDirectory() as td:
            bench = Bench(None, Path(td))
            row = bench.trial(packet, cases[0], "qwen", time.monotonic() + 60)
        result_row(row)
        self.assertEqual(row["status"], "NOT_RUN")
        self.assertEqual(row["query_model_calls"], 0)
        self.assertIsNone(row["query_tokens"])


class Audit(unittest.TestCase):
    def test_model_parser_preserves_exact_and_equivalent_answers(self):
        body = {"status": "OK", "matches": [{"predicate": "voltage", "subject": "new", "value": "0.5"}]}
        observed = parse_standalone(canonical(body))["matches"]
        self.assertEqual(observed, [["voltage", "new", "0.5"]])
        self.assertEqual(comparable_matches(observed), [("voltage", "new", "1/2")])
        body["matches"][0]["value"] = "0.5 V"
        with self.assertRaises(ValueError):
            parse_standalone(canonical(body))

    def test_token_null_and_zero_are_distinct(self):
        tokens(None)
        tokens({"prompt": 0, "output": 0})
        self.assertIsNone(add_tokens([None, {"prompt": 1, "output": 2}]))
        self.assertEqual(add_tokens([{"prompt": 0, "output": 0}]), {"prompt": 0, "output": 0})
        for invalid in ({"prompt": -2, "output": 0}, {"prompt": False, "output": 1}, {"prompt": 1}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                tokens(invalid)

    def test_timing_nearest_rank_and_quality_gate_math(self):
        self.assertIsNone(percentile([]))
        self.assertEqual(percentile(list(range(1, 21)))["p95_nearest_rank_ms"], 19)
        self.assertEqual(break_even(10, 21, 5, 2), 4)
        self.assertIsNone(break_even(10, 20, 2, 5))
        self.assertIsNone(break_even(None, 20, 5, 2))
        self.assertEqual(comparable_matches([["voltage", "x", "0.5"]]), [("voltage", "x", "1/2")])

    def test_unapproved_or_unlogged_mutation_fails(self):
        _, cases, _ = fixture()
        old = {"active_sha256": "a"}
        new = {"active_sha256": "b"}
        row = {"arm": "specialized", "before": old, "after": new, "operations": []}
        self.assertFalse(audit_mutations(Path("."), row, cases[0], "none", [])["authorized"])

    def test_missing_proof_is_unverifiable_and_path_traversal_is_invalid(self):
        with tempfile.TemporaryDirectory() as td:
            directory = Path(td)
            row = {"arm": "learned"}
            self.assertEqual(check_proof(directory, row, "b" * 64, {}, expected_goal=None), "UNVERIFIABLE")
            self.assertEqual(check_proof(directory, row, "../file", {}), "INVALID")

    def test_scorer_rejects_unauthorized_qwen_proof_and_changed_rows(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            packet, cases, ratings = fixture()
            case, rating = cases[0], ratings[0]
            i, g, run_folder = (folder / part for part in ("input", "reviewer", "run"))
            i.mkdir()
            g.mkdir()
            run_folder.mkdir()
            body, expected = canonical(case) + b"\n", canonical(rating) + b"\n"
            source = canonical(packet) + b"\n"
            (i / "input.jsonl").write_bytes(body)
            (i / "learning.json").write_bytes(source)
            (g / "gold.jsonl").write_bytes(expected)
            closure = {"schema_version": VERSION, "mode": "DEVELOPMENT", "freeze_sha256": FREEZE,
                       "input_sha256": sha(body), "learning_sha256": sha(source), "gold_sha256": sha(expected),
                       "counts": {"arithmetic_units": 1}, "reviewer": "implementer",
                       "relationship": "implementer-development", "declaration": "Synthetic scoring control"}
            write_json(i / "input-seal.json", closure)
            bench = Bench(None, run_folder)
            rows = [bench.trial(packet, case, arm, time.monotonic() - 1) for arm in ARMS]
            row = next(item for item in rows if item["arm"] == "qwen")
            row.update(status="OK", parsed_answer=rating["canonical_matches"], verified=True)
            row["receipt_sha256"] = sha(canonical({key: value for key, value in row.items()
                                                   if key != "receipt_sha256"}))
            rfile = run_folder / "rows.jsonl"
            rfile.write_bytes(b"".join(canonical(item) + b"\n" for item in rows))
            write_json(run_folder / "run-seal.json", {
                **closure, "family_counts": closure["counts"], "row_count": 5,
                "rows_sha256": file_sha(rfile), "training": {arm: {"elapsed_ms": 0} for arm in ARMS},
            })
            summary = score(run_folder, i, g / "gold.jsonl", FREEZE)
            self.assertEqual(summary["status"], "FAIL_INTEGRITY")
            self.assertEqual(summary["arms"]["qwen"]["false_verified"], 1)
            self.assertEqual(summary["arms"]["learned"]["exact_all"], 0)
            rfile.write_bytes(rfile.read_bytes().rstrip(b"\n"))
            with self.assertRaisesRegex(ValueError, "changed after sealing"):
                score(run_folder, i, g / "gold.jsonl", FREEZE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
