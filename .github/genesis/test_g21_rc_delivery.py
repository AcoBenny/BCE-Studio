"""Reproduce the separate RC preparation tree on a private second path."""
import ast
import json
import os
from pathlib import Path
import tempfile
import unittest
import g21_rc_delivery as rc


@unittest.skipUnless(os.environ.get("BCE_TEST_G169R_ZIP"), "Missing external archive. Inventory HOLD.")
class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = cls.enterClassContext(tempfile.TemporaryDirectory())
        cls.root = Path(temp)/"rc candidate"
        cls.receipt = rc.build(Path(os.environ["BCE_TEST_G169R_ZIP"]),cls.root)

    def test_receipt(self):
        path = rc.HERE.parents[1]/"docs/nexus-x10/PORTABLE-CPU-RC-INVENTORY.json"
        self.assertEqual(self.receipt,json.loads(path.read_bytes()))
        self.assertNotEqual(rc.MANIFEST,rc.old.MANIFEST)
        with self.assertRaises(ValueError):
            rc.old.verify(self.root)

    def test_route_and_import_pins(self):
        d = rc.delta
        tree = ast.parse((self.root/d.RESOURCE).read_bytes())
        node, = [n for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],"id","")=="EXTRA_PINS"]
        for key,pin in ast.literal_eval(node.value).items():
            self.assertEqual(rc.old.sha((self.root/d.D/(key+".py")).read_bytes()),pin)
        for key in (d.COLD,d.RESOURCE):
            self.assertNotIn("def main(", (self.root/key).read_text())
        self.assertFalse((self.root/d.REMOVED).exists())
        self.assertEqual((self.root/d.CTRL).read_text().count("single_source("),3)
        for key in rc.old.COMMANDS:
            self.assertIn("g21_portable_service.py",(self.root/key).read_text())

    def test_reject_reintroduced_entry(self):
        p = self.root/rc.delta.REMOVED
        p.touch()
        self.addCleanup(p.unlink)
        with self.assertRaises(ValueError):
            rc.verify(self.root)

    def test_reject_guard_substitution(self):
        p = self.root/rc.delta.ADDED
        data = p.read_bytes()
        self.addCleanup(p.write_bytes,data)
        p.write_bytes(b" "*len(data))
        with self.assertRaises(ValueError):
            rc.verify(self.root)
