"""AR05 only: original C2 finite goal, with source-owned FCR facts through Arena."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import arena_fcr as fcr
from test_ar04_main_brain import center,snapshot

def program():
    return {"program":{"goal":"result","clues":[],
            "rules":[["step1","mid","state8",["input"],["state8"],"permute",["shift"]],
                     ["step2","result","state8",["mid"],["state8"],"permute",["shift"]]],
            "operators":{"shift":[1,2,3,4,5,6,7,0]},"budget":1000},
            "memory":[{"input":"input","seeds":["a"],"fact":"ready"}]}

class AR05(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.w=Path(temp.name)/"workspace";self.w.mkdir()
        self.packet={"nodes":["a","b","c"],"edges":[["a","b"],["a","c"]],
                     "facts":[{"node":n,"source":"lab-a","fact":"ready","revision":1,"sign":1}
                              for n in ("b","c")]}

    def test_original_goal_route_and_revision_refusal(self):
        # No actual R2 or C3 operation is needed for this read-only route.
        unrelated=self.w/"cognitive-memory.db";unrelated.write_bytes(b"separate C3 sentinel")
        with center(self.w,True) as api:
            _,state=api("/fcr-state");self.assertIsNotNone(state["goal_source_sha256"])
            initial=state["second_brain"]
            body=program();body["second_brain"]=initial
            self.assertEqual(api("/fcr/goal",body)[0],400)
            status,out=api("/fcr/import",{"packet":self.packet,"confirm":True,"second_brain":initial})
            self.assertEqual(status,200)
            ref=out["second_brain"];body["second_brain"]=ref
            before=snapshot(self.w)
            self.assertEqual(api("/fcr/goal",body,authenticated=False)[0],403)
            status,out=api("/fcr/goal",body);self.assertEqual(status,200)
            self.assertEqual(out["handler"],fcr.GOAL_HANDLER)
            self.assertEqual(out["goal_source_sha256"],state["goal_source_sha256"])
            self.assertEqual(out["before"],out["second_brain"]);self.assertEqual(out["second_brain"],ref)
            r=out["result"];self.assertEqual((r["status"],r["value"]),("OK",3))
            self.assertEqual(r["admitted_neural_cells"],0)
            self.assertEqual(r["witness"]["result"],{"parents":["mid"],"rule":"step2"})
            self.assertEqual(r["metrics"]["sparks"],2)
            self.assertEqual(r["compiled_paths"],1)  # two actual executions, one compiled path
            self.assertEqual(r["metrics"]["duplicate_clues"],1)
            origin=hashlib.sha256(b"lab-a").hexdigest()
            self.assertEqual(r["origins"],[origin])
            self.assertEqual({tuple(x["evidence"]["path"]) for x in r["memory_evidence"]},{("a","b"),("a","c")})
            self.assertEqual({x["evidence"]["revision"] for x in r["memory_evidence"]},{1})
            unknown=copy.deepcopy(body);unknown["memory"][0]["fact"]="unknown"
            self.assertEqual(api("/fcr/goal",unknown)[1]["result"]["status"],"UNKNOWN")
            low=copy.deepcopy(body);low["program"]["budget"]=1
            self.assertEqual(api("/fcr/goal",low)[1]["result"]["status"],"HOLD")
            forged=copy.deepcopy(body);forged["program"]["clues"]=[["input","state8",1,"fake",1]]
            self.assertEqual(api("/fcr/goal",forged)[0],400)
            wrong=copy.deepcopy(body);wrong["program"]["operators"]["shift"]=[0]*8
            self.assertEqual(api("/fcr/goal",wrong)[0],400)
            cross=copy.deepcopy(body);cross["second_brain"]["namespace"]="arena-r2"
            self.assertEqual(api("/fcr/goal",cross)[0],400)
            self.assertEqual(snapshot(self.w),before)
            # Replace both same-origin facts with revision 2: original goal now computes 0+2=2.
            changed={"facts":[{"node":n,"source":"lab-a","fact":"ready","revision":2,"sign":-1}
                              for n in ("b","c")]}
            status,out=api("/fcr/import",{"packet":changed,"confirm":True,"second_brain":ref})
            self.assertEqual(status,200);new=out["second_brain"]
            self.assertNotEqual(ref["revision"],new["revision"])
            self.assertEqual(api("/fcr/goal",body)[0],400)
            body["second_brain"]=new
            status,out=api("/fcr/goal",body);self.assertEqual(status,200)
            self.assertEqual((out["result"]["status"],out["result"]["value"]),("OK",2))
            self.assertNotEqual(out["result"]["revision"],r["revision"])
            self.assertEqual({x["evidence"]["revision"] for x in out["result"]["memory_evidence"]},{2})
            conflict={"facts":[{"node":"b","source":"lab-b","fact":"ready","revision":1,"sign":1}]}
            status,out=api("/fcr/import",{"packet":conflict,"confirm":True,"second_brain":new})
            self.assertEqual(status,200);body["second_brain"]=out["second_brain"]
            status,out=api("/fcr/goal",body);self.assertEqual(status,200)
            self.assertEqual(out["result"]["status"],"CONFLICT")
            self.assertNotIn("value",out["result"])
            self.assertEqual({x["sign"] for x in out["result"]["memory_evidence"]},{-1,1})
        disk=snapshot(self.w)
        with center(self.w,False) as api:
            self.assertEqual(api("/fcr-state")[1]["second_brain"],body["second_brain"])
            self.assertEqual(api("/fcr/goal",body)[1]["result"]["status"],"CONFLICT")
        self.assertEqual(snapshot(self.w),disk)
        self.assertEqual(unrelated.read_bytes(),b"separate C3 sentinel")
        self.assertFalse((self.w/fcr.NAME/"cognitive-memory.db").exists())

    def test_goal_pin_absence_does_not_promote_or_break_ar04(self):
        original=fcr.verify()
        with fcr.session(self.w,True) as a:
            before=a.state()["second_brain"]
            # Real absent and corrupted optional manifest; existing pins are unchanged.
            alternate=self.w.parent/"app-pins";alternate.mkdir()
            (alternate/"fcr-pins.json").write_bytes((fcr.APP/"fcr-pins.json").read_bytes())
            pins=json.loads((fcr.APP/"fcr-goal-pins.json").read_bytes())
            with patch.object(fcr,"APP",alternate):
                self.assertIsNone(a.state()["goal_source_sha256"])
                self.assertEqual(fcr.verify(),original)
                pins[next(iter(pins))]["sha256"]="0"*64
                (alternate/"fcr-goal-pins.json").write_text(json.dumps(pins))
                self.assertIsNone(a.state()["goal_source_sha256"])
                body=program();body["second_brain"]=before
                with self.assertRaises(ValueError):a.call("goal",body)
            self.assertEqual(a.state()["second_brain"],before)
            self.assertFalse((self.w/fcr.NAME/"memory.db").exists())

if __name__=="__main__":unittest.main()
