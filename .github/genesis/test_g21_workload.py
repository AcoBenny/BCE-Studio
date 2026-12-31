"""Authored in-memory projections. No product, model, Job or independent reviewer."""
import copy
import unittest
import g21_workload as w
import g21_evidence as v


class Plan(unittest.TestCase):
    def test_published_receipt(self):
        plan = w.workload()
        receipt = w.summary(plan)
        path = w.CONTRACT.with_name("G21-CLOUD-WORKLOAD.json")
        self.assertEqual(receipt, w.parse(path.read_bytes()))
        self.assertEqual(receipt["per_arm"], dict(transactions=240, classes=dict(E=96, N=96, M=48),
                                                  neural_slots=120))
        self.assertEqual(receipt["valid_pairs"], 0)

    def test_schedule(self):
        p = w.workload()
        self.assertEqual([x["b"] for x in p["calibration"]], list(range(100, 106)))
        rows = p["evaluation"]
        for i in range(0, 24, 2):
            self.assertEqual({rows[i]["b"], rows[i+1]["b"]}, {i, i+1})
        for row in rows:
            self.assertEqual(row["order"], "BA" if row["b"] % 2 else "AB")
            self.assertEqual([t["id"] for t in row["tasks"]], w.IDS)

    def test_repeats_and_state(self):
        for b in range(24):
            tasks = w.block(b)["tasks"]
            for i in (0, 4):
                self.assertEqual(tasks[i]["request"], tasks[i+1]["request"])
            d = tasks[0]["request"]["operators"]
            self.assertEqual(d["step"][d["rotate"][1]], (b+2) % 8)
            self.assertEqual(tasks[0]["expected"]["value"], (b+2) % 8)
            self.assertTrue(tasks[2]["transition"]["restore_after_query"])

    def test_collision_preserved(self):
        self.assertEqual(w.summary(w.workload())["collisions"], [[3, "N3"]])
        n = w.block(3)["tasks"][6]
        self.assertEqual(n["request"], [w.PREFIX+"13"]*2)
        self.assertEqual(v.check_output(n, ["13", "13"]), w.COLLISION)
        for bad in (["13"], ["13", "14"], ["+13", "13"]):
            with self.assertRaises(ValueError):
                v.check_output(n, bad)

    def test_cannot_rewrite_baseline(self):
        p = w.workload()
        p["evaluation"][0]["tasks"][0]["expected"]["value"] = False
        with self.assertRaises(ValueError):
            w.summary(p)

    def test_exact_oracles(self):
        t = w.block(1)["tasks"]
        for i in (0, 1, 2, 3):
            self.assertEqual(v.check_output(t[i], t[i]["expected"]), "ORACLE_MATCH")
            bad = copy.deepcopy(t[i]["expected"])
            if i == 3:
                bad["status"] = "HOLD"
            else:
                bad["origins"][0]["revision"] += 1
            with self.assertRaises(ValueError):
                v.check_output(t[i], bad)

    def test_strict_json(self):
        t = w.block(0)["tasks"][4]
        for s in ('{"x":true,"sum":17}', '{"x":10.0,"sum":17}', '{"x":10,"x":10,"sum":17}',
                  '{"x":10,"sum":17,"z":0}', '{"x":10,"sum":NaN}', '10 17', '[]'):
            with self.assertRaises(ValueError):
                v.check_output(t, [s])

    def test_semantics_never_self_certified(self):
        t = w.block(0)["tasks"]
        self.assertEqual(v.check_output(t[7], ["wrong"]), v.REVIEW)
        self.assertEqual(v.check_output(t[8], dict(exact=t[0]["expected"], text="wrong")), v.REVIEW)
        with self.assertRaises(ValueError):
            v.check_output(t[9], dict(conflict=t[2]["expected"], absent={"status":"OK"}, text="wrong"))


def fixture():
    # Small arbitrary test units and tagged fixture hashes, never exported as evidence.
    digest = lambda x: w.digest(["fixture", x])
    plan = w.workload()
    p = dict(model=digest(1), archive=v.ARCHIVE, tokenizer=digest(2), host=digest(3),
             calibration=digest(4), oracle=digest(5), package_d=digest(6),
             peak_scope="host_commit_and_owned_tree_ws_lifetime", commit_limit=100,
             job_limit=50, disk_limit=70, ram_floor=20, disk_floor=10,
             profile=dict(device="CPU", role="Rapid", context=256, threads=2, max_output=64,
                          temperature=0, seed=1, cache_prompt=False, timeout_s=120))
    pairs = []
    for row in plan["evaluation"]:
        pair = []
        for arm in row["order"].replace("B", "D"):
            b = row["b"]
            tasks = []
            for t in row["tasks"]:
                k = t["id"]
                output = copy.deepcopy(t["expected"])
                count = 0
                if k.startswith("M"):
                    output.pop("review")
                    output["text"] = "fixture"
                if k.startswith("N"):
                    count = len(t["request"])
                    output = (["fixture"] if k == "N4" else [str(i) for i in output] if k == "N3"
                              else [w.canonical(output).decode()])
                tasks.append(dict(id=k, input_sha256=w.digest(t), output=output, output_sha256=w.digest(output),
                                  evidence_sha256=digest([b, arm, k]), revision=digest([b, k == "E3"]),
                                  elapsed_ns=10, state="cold" if count else "exact", attempts=count,
                                  ttft_ns=[1]*count, effect="VALIDATED", retries=0))
            pair.append(dict(arm=arm, block_sha256=w.digest(row), controls_sha256=w.digest(p),
                             package=v.ALPHA if arm == "A" else p["package_d"], session=digest([b,arm]),
                             state_before=digest(b), owner=digest("owner"), tasks=tasks,
                             setup_ns=1, cleanup_ns=1, elapsed_ns=102,
                             resources=dict(host_commit=70, owned_ws=30, job_commit=40, ram_free_min=30,
                                            disk_free_min=20, disk_peak=10, logical_read=1, logical_write=1,
                                            volume_match=True, medium="SSD", release="OWNED_JOB_EXIT", cleanup=True)))
        pairs.append(pair)
    return dict(schema="BCE-G00-CPU-PROJECTION-1", plan_sha256=w.digest(plan), controls=p, pairs=pairs, scores=None)


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fixture()

    def screen(self, d):
        return v.screen(d, w.digest(self.data["controls"]), w.digest(d))

    def test_complete_still_hold(self):
        self.assertEqual(self.screen(self.data)["qualification"], "HOLD")

    def test_incomplete(self):
        with self.assertRaisesRegex(ValueError, "INCOMPLETE"):
            self.screen(dict(self.data, pairs=self.data["pairs"][:-1]))

    def test_pin(self):
        with self.assertRaisesRegex(ValueError, "INTEGRITY"):
            v.screen(self.data, w.digest(self.data["controls"]), "0"*64)

    def test_profile(self):
        with self.assertRaises(ValueError):
            self.screen(dict(self.data, controls=dict(self.data["controls"], model="a"*64)))

    def test_negative_projections(self):
        for key, bad in [("arm","X"), ("elapsed_ns",101), ("state_before","f"*64), ("owner","f"*64),
                         ("tasks.1.revision","b"*64), ("tasks.6.attempts",1), ("tasks.1.retries",True),
                         ("tasks.4.ttft_ns",[None]), ("tasks.0.output_sha256","b"*64),
                         ("tasks.7.effect","UNKNOWN"), ("tasks.4.state","warm"),
                         ("resources.medium","UNKNOWN"), ("resources.volume_match",1),
                         ("resources.cleanup",False), ("resources.owned_ws",None),
                         ("resources.release","UNCERTAIN"), ("resources.job_commit",51)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                d = copy.deepcopy(self.data)
                x = d["pairs"][0][0]
                *path, last = key.split(".")
                for i in path:
                    x = x[int(i) if i.isdigit() else i]
                x[last] = bad
                self.screen(d)

    def test_replay_and_order(self):
        d = copy.deepcopy(self.data)
        first = d["pairs"][0]
        first.reverse()
        with self.assertRaises(ValueError):
            self.screen(d)
        first.reverse()
        first[1]["session"] = first[0]["session"]
        with self.assertRaisesRegex(ValueError, "SESSION_REUSE"):
            self.screen(d)

    def test_unscored(self):
        self.assertEqual(self.screen(self.data)["rubric"], "HOLD_UNSCORED")

    def test_blind_score_arithmetic(self):
        pairs = self.data["pairs"]
        scores = {t["evidence_sha256"]:dict(output_sha256=t["output_sha256"], rubric=[2]*4,
                                               critical_failure=False)
                  for pair in pairs for arm in pair for t in arm["tasks"][7:]}
        self.assertEqual(v.rubric_screen(pairs, scores), "ARITHMETIC_ONLY")
        for pair in pairs:
            for arm in pair:
                if arm["arm"] == "D":
                    scores[arm["tasks"][7]["evidence_sha256"]]["rubric"][1] = 1
        with self.assertRaisesRegex(ValueError, "FAMILY_SCORE"):
            v.rubric_screen(pairs, scores)
        scores.pop(next(iter(scores)))
        with self.assertRaises(ValueError):
            v.rubric_screen(pairs, scores)

    def test_latency_boundary(self):
        pairs = copy.deepcopy(self.data["pairs"])
        for delta in (50_000_000, 1):
            for pair in pairs:
                for arm in pair:
                    if arm["arm"] == "D":
                        for t in arm["tasks"]:
                            t["elapsed_ns"] += delta
            if delta == 1:
                with self.assertRaisesRegex(ValueError, "P95"):
                    v.timing_screen(pairs)
            else:
                self.assertEqual(v.timing_screen(pairs), "SCREENED")

    def test_peak(self):
        d = copy.deepcopy(self.data)
        for row in d["pairs"][0]:
            if row["arm"] == "D":
                row["resources"]["owned_ws"] += 64*1024**2 + 1
        with self.assertRaisesRegex(ValueError, "PEAK_REGRESSION"):
            self.screen(d)


if __name__ == "__main__":
    unittest.main()
