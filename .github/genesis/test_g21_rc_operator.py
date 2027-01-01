"""Cloud checks for the external operator. No network, job, native calls or removal."""
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import g21_rc_custody as custody
import g21_rc_operator as op
from g21_rc_session import Trial
from test_g21_rc_protocol import ADMIT


class Operator(unittest.TestCase):
    def test_cloud_refusal(self):
        with patch.object(op,"verified") as bootstrap:
            row = op.run("invalid","invalid",0)
        bootstrap.assert_not_called()
        self.assertEqual(row,dict(first_unconfirmed="authority",disposal="WITHHELD",
                                  authority=False,qualification="HOLD"))

    def test_supply_origin_and_single_use(self):
        supply = op.source_once()
        with patch.object(op.subprocess,"Popen",side_effect=OSError), patch.dict(
                op.os.environ,SystemRoot="/untrusted"):
            with self.assertRaises(ValueError), supply("unapproved"):
                self.fail()
            with self.assertRaises(ValueError), supply(custody.ORIGIN):
                self.fail()
            with self.assertRaises(ValueError), supply(custody.ORIGIN):
                self.fail()
            op.subprocess.Popen.assert_not_called()

    def test_private_receipt_boundary(self):
        row = Trial().projection()
        from g21_portable_qualification import storage_report
        row.update(storage=[storage_report(20,False,"SSD")]*2,first_unconfirmed="disposed",release="OWNED_JOB_EXIT",native="ORDER_MATCH",
                   real_dispatches=None,effect="HOLD_UNKNOWN_EFFECT",diagnostic=[ADMIT,ADMIT],
                   owners=[dict(shutdown=True,exit_zero=True,cleanup_18=True,absent=True)]*2)
        row["checks"].update(dict.fromkeys(Trial.sequence_steps[:-1],"MATCH"))
        op.ready(row)
        for delta in (dict(storage=[]),dict(owners=row["owners"][:1]),dict(effect="COMPLETION_OBSERVED"),
                      dict(diagnostic=[ADMIT,dict(ADMIT,medium="UNKNOWN")]),
                      dict(checks=dict(row["checks"],cancel="HOLD")),
                      dict(checks=dict(row["checks"],disposed="MATCH")),
                      dict(real_dispatches=1),dict(qualification="PASS"),dict(authority=True)):
            with self.assertRaises(ValueError):
                op.ready(dict(row,**delta))

    def test_inventory_order(self):
        rows = {".":(1,1),"bundle":(1,2),"bundle/manifest.json":(1,3,7,8,9),
                custody.MODEL:(1,4,1,3,4),"bundle/dir":(1,5),"bundle/dir/x":(1,6,0,1,0)}
        keys = op.removal_order(rows,custody.MODEL)
        self.assertEqual(keys[-1],".")
        self.assertLess(keys.index("bundle/dir/x"),keys.index("bundle/dir"))
        for k in ("../foreign","bundle/../foreign","bundle/other/x","bundle/x:secret",
                  "owner.json","bundle/dir/../../policy","bundle/dir/illegal."):
            with self.assertRaises((ValueError,KeyError)):
                op.removal_order(dict(rows,**{k:(1,7,0,1,0)}),custody.MODEL)
        with self.assertRaises(ValueError):
            op.removal_order(dict(rows,**{"bundle/dir/x":rows[custody.MODEL]}),custody.MODEL)

    def test_reject_alternate_streams(self):
        def data(off=0,n=7,name="::$DATA"):
            name = name.encode("utf-16-le")
            return struct.pack("<IIqq",off,len(name),n,4096)+name
        op.single_stream(data(),7)
        for raw in (data(off=48),data(n=8),data(name=":foreign:$DATA")):
            with self.assertRaises(ValueError):
                op.single_stream(raw,7)
