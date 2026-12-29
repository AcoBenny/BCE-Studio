"""Focused G09 adversarial tests; authored snapshots only."""
from contextlib import closing
from pathlib import Path
import copy
import sqlite3
import tempfile
import unittest

import elram_streaming_probe as P


class StreamingProbeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.source=self.root/"source.db"
        self.disk=P.DiskMeter(self.root)

    def prepare(self,shape="skewed"):
        h=P.seed(self.source,shape,128)
        db,info=P.build_index(self.source,self.root/"edges.db",h,128,self.disk)
        self.addCleanup(db.close)
        return db,h,info

    def mutate(self,sql,params=()):
        with closing(sqlite3.connect(self.source)) as db:
            with db:db.execute(sql,params)
        return P.file_sha(self.source)

    def test_exact_three_arms_uniform(self):
        self.parity("uniform")

    def test_exact_three_arms_skewed_alternative(self):
        self.parity("skewed")

    def test_exact_three_arms_negative_cycle(self):
        self.parity("negative")

    def parity(self,shape):
        db,h,info=self.prepare(shape)
        self.assertEqual(info["index_rows"],126)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM edge").fetchone(),(126,))
        plan=db.execute("EXPLAIN QUERY PLAN SELECT cid,dst FROM edge WHERE src=? ORDER BY cid",("hub",)).fetchall()
        self.assertIn("SEARCH",str(plan).upper())
        self.assertNotIn("TEMP B-TREE",str(plan).upper())
        runtime=P.Runtime(self.source,P.SC)
        try:
            for goal,expected in zip(*P.query_specs(shape)):
                row=P.B.strict(P.B.canon(runtime.query(goal,budget=P.WORK_CAP,learn=False,route="inverted",trace=False)),1048576)
                self.assertEqual(row["solver"],"indexed_bfs")
                orig=P.verify_result(self.source,goal,expected,row)
                for mode in P.MODES[1:]:
                    result,_=P.indexed_query(mode,db,goal,self.disk)
                    rec=P.verify_result(self.source,goal,expected,result)
                    for key in ("goal","status","matches","proof_sha256","proof_rows","proof_source_cells"):
                        self.assertEqual(rec[key],orig[key])
                    self.assertFalse((self.root/"frontier.db").exists())
            self.assertEqual(P.file_sha(self.source),h)
        finally:runtime.close()

    def test_work_cap_atomic_cleanup(self):
        db,h,_=self.prepare("negative")
        goal=P.query_specs("negative")[0][0]
        for mode in P.MODES[1:]:
            with self.assertRaisesRegex(P.ProbeHold,"work cap"):
                P.indexed_query(mode,db,goal,self.disk,budget=3)
            self.assertFalse((self.root/"frontier.db").exists())
            self.assertFalse((self.root/"frontier.db-journal").exists())
        self.assertEqual(P.file_sha(self.source),h)
        row,_=P.indexed_query("elram_disk",db,goal,self.disk)
        self.assertEqual(row["status"],"UNKNOWN")

    def test_node_cap_atomic_cleanup(self):
        db,h,_=self.prepare()
        for mode in P.MODES[1:]:
            with self.assertRaisesRegex(P.ProbeHold,"frontier cap"):
                P.indexed_query(mode,db,["reach","hub","z"],self.disk,node_cap=4)
            self.assertFalse((self.root/"frontier.db").exists())
        self.assertEqual(P.file_sha(self.source),h)

    def test_unsupported_goals_hold_without_spool(self):
        db,_,_=self.prepare()
        for goal in (["reach","hub","hub"],["reach","?x","z"],["edge","hub","z"],[],["reach",1,"z"]):
            for mode in P.MODES[1:]:
                with self.assertRaisesRegex(P.ProbeHold,"HOLD_GROUND"):
                    P.indexed_query(mode,db,goal,self.disk)
        self.assertFalse((self.root/"frontier.db").exists())

    def test_source_revision_mismatch_hold(self):
        h=P.seed(self.source,"uniform",128)
        self.mutate("UPDATE cell SET active=0 WHERE slot=1")
        with self.assertRaisesRegex(P.ProbeHold,"source identity"):
            P.build_index(self.source,self.root/"edges.db",h,128,self.disk)
        self.assertFalse((self.root/"edges.db").exists())

    def test_inactive_or_missing_source_rejected(self):
        P.seed(self.source,"uniform",128)
        h=self.mutate("UPDATE cell SET active=0 WHERE slot=1")
        with self.assertRaisesRegex(P.ProbeHold,"source bounds/active"):
            P.build_index(self.source,self.root/"edges.db",h,128,self.disk)
        (self.root/"edges.db").unlink()
        h=self.mutate("DELETE FROM cell WHERE slot=128")
        self.mutate("UPDATE cell SET active=1 WHERE slot=1")
        h=P.file_sha(self.source)
        with self.assertRaisesRegex(P.ProbeHold,"source completeness"):
            P.build_index(self.source,self.root/"edges.db",h,128,self.disk)

    def test_wrong_cell_digest_rejected(self):
        P.seed(self.source,"uniform",128)
        h=self.mutate("UPDATE cell SET body=? WHERE slot=1",(P.B.canon({"kind":"fact","atom":["edge","a","b"]}),))
        with self.assertRaisesRegex(P.ProbeHold,"source cell identity"):
            P.build_index(self.source,self.root/"edges.db",h,128,self.disk)

    def test_extra_rule_or_negative_unsupported(self):
        P.seed(self.source,"uniform",128)
        body={"kind":"rule","head":["reach","?x","?y"],"body":[["edge","?y","?x"]],"guards":[]}
        h=self.mutate("UPDATE cell SET id=?,body=? WHERE slot=1",(P.digest(body),P.B.canon(body)))
        with self.assertRaisesRegex(P.ProbeHold,"HOLD_UNSUPPORTED_SOURCE"):
            P.build_index(self.source,self.root/"edges.db",h,128,self.disk)
        (self.root/"edges.db").unlink()
        body={"kind":"fact","atom":["reach","a","b"]}
        h=self.mutate("UPDATE cell SET id=?,body=? WHERE slot=1",(P.digest(body),P.B.canon(body)))
        with self.assertRaisesRegex(P.ProbeHold,"HOLD_NOT_POSITIVE_EDGE"):
            P.build_index(self.source,self.root/"edges.db",h,128,self.disk)

    def test_forged_and_missing_proof_rejected(self):
        db,_,_=self.prepare("uniform")
        goal=P.query_specs("uniform")[0][0]
        row,_=P.indexed_query("elram_disk",db,goal,self.disk)
        forged=copy.deepcopy(row);forged["proof"][0]["cell"]="0"*64
        with self.assertRaisesRegex(P.ProbeHold,"missing/noncurrent"):
            P.verify_result(self.source,goal,"OK",forged)
        missing=copy.deepcopy(row);missing["proof"].pop(0)
        with self.assertRaises(P.B.Rejected):
            P.verify_result(self.source,goal,"OK",missing)


if __name__=="__main__":
    unittest.main()
