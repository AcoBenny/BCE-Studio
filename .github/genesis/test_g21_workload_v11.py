import unittest
import g21_workload_v11 as v
from g21_workload import workload, digest, canonical, parse, CONTRACT, PREFIX
from test_g21_workload import fixture


class Revision(unittest.TestCase):
    def test_exact_delta(self):
        old, new = workload(), v.workload()
        self.assertEqual(digest(old), new.pop("parent_sha256"))
        new["schema"] = old["schema"]
        row, = [r for r in new["evaluation"] if r["b"] == 3]
        task = row["tasks"][6]
        self.assertEqual(task["request"], [PREFIX+"13", PREFIX+"14"])
        self.assertEqual(task["expected"], [13, 14])
        self.assertEqual(task["request_sha256"], digest(task["request"]))
        self.assertEqual(task["gate"], "GENERATED")
        task["expected"][1] = 13
        task["request"][1] = PREFIX+"13"
        task.update(gate="HOLD_CONTRACT_COLLISION", request_sha256=digest(task["request"]))
        self.assertEqual(canonical(old), canonical(new))

    def test_receipt(self):
        plan = v.workload()
        record = v.summary(plan)
        self.assertEqual(parse(CONTRACT.with_name("G21-CLOUD-WORKLOAD-V11.json").read_bytes()), record)
        self.assertEqual(record["per_arm"], dict(transactions=240, classes=dict(E=96, N=96, M=48),
                                                  neural_slots=120))
        self.assertEqual((len(record["evaluation"]), len(record["calibration"]), record["seed"]),
                         (24, 6, 20261228))
        for row in plan["calibration"]+plan["evaluation"]:
            t = row["tasks"][6]
            self.assertEqual(len(set(t["request"])), 2)
            self.assertEqual(t["request"], [PREFIX+str(i) for i in t["expected"]])

    def test_symmetric_screen(self):
        data = fixture()
        def screen():
            return v.screen(data, digest(data["controls"]), digest(data))
        with self.assertRaises(ValueError):
            screen()
        plan = v.workload()
        data.update(schema="BCE-G00-CPU-PROJECTION-1.1", plan_sha256=digest(plan))
        for row, pair in zip(plan["evaluation"], data["pairs"]):
            if row["b"] == 3:
                changed = pair
                for arm in pair:
                    arm["block_sha256"] = digest(row)
                    arm["tasks"][6].update(input_sha256=digest(row["tasks"][6]), output=["13","14"],
                                            output_sha256=digest(["13","14"]))
        self.assertEqual(screen()["qualification"], "HOLD")
        changed[1]["tasks"][6].update(output=["13","13"], output_sha256=digest(["13","13"]))
        with self.assertRaisesRegex(ValueError, "INTEGER_ORACLE"):
            screen()
