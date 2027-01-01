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


class WindowsDeliveryRead(unittest.TestCase):
    """Cloud regression for the divergent stat views observed in run 53130125353."""
    def read(self, *, changed=None, handle=None, after=None, bound=3, digest=None):
        import io
        import stat
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        base = dict(st_ino=8, st_dev=3, st_mode=stat.S_IFREG, st_nlink=1, st_size=3,
                    st_birthtime_ns=10, st_ctime_ns=10, st_mtime_ns=14, st_file_attributes=0)
        named = SimpleNamespace(**base)
        opened = dict(base, st_ctime_ns=24) | (handle or {})
        stream = io.BytesIO(b"zip")
        stream.fileno = lambda: 5
        path = Mock()
        path.open.return_value = stream
        path.lstat.side_effect = [named,named,named,SimpleNamespace(**(base | (changed or {})))]
        with patch.object(rc.os,"fstat",side_effect=[SimpleNamespace(**opened),
                SimpleNamespace(**(opened | (after or {})))]):
            return rc.windows_read(path,bound,digest or rc.old.sha(b"zip"),retain=True)

    def test_ctime_views_preserve_named_inventory(self):
        self.assertEqual(self.read(), (b"zip",(3,8,3,14,10)))

    def test_ctime_drift_in_either_view(self):
        for view in ("changed","after"):
            with self.subTest(view=view), self.assertRaises(ValueError):
                self.read(**{view:dict(st_ctime_ns=25)})

    def test_handle_substitution_or_invalid_attributes(self):
        for key,value in dict(st_ino=9,st_dev=4,st_nlink=2,st_size=2,st_birthtime_ns=11,
                              st_mtime_ns=15,st_file_attributes=1024,st_mode=0).items():
            with self.subTest(field=key), self.assertRaises(ValueError):
                self.read(handle={key:value})

    def test_bound_and_digest(self):
        for opts in (dict(bound=2),dict(digest="0"*64)):
            with self.assertRaises(ValueError):
                self.read(**opts)
