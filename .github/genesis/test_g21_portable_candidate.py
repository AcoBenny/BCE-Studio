"""Rebuild at a fresh path with a pre-existing, verified base. Never run extracted code."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import g21_portable_candidate as c


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get("BCE_TEST_G169R_ZIP"):
            raise unittest.SkipTest("External archive unavailable. Delivery remains HOLD.")
        cls.base = Path(os.environ["BCE_TEST_G169R_ZIP"])
        cls.tmp = cls.enterClassContext(tempfile.TemporaryDirectory())
        cls.root = Path(cls.tmp)/"other distribution"
        cls.receipt = c.build(cls.base,cls.root)

    def test_exact_receipt_and_source_closure(self):
        expected = c.json.loads((c.HERE.parents[1]/"docs/nexus-x10/PORTABLE-CPU-INVENTORY.json").read_bytes())
        self.assertEqual(self.receipt,expected)
        for folder in ("docs/ann","docs/nexus-x10/genesis"):
            for file in (self.root/folder).glob("*.py"):
                source = c.HERE.parents[1]/folder/file.name
                if file.stem not in c.PINS:
                    self.assertEqual(file.read_bytes(),source.read_bytes(),file.name)
        for name in c.COMMANDS:
            cmd = (self.root/name).read_bytes()
            self.assertIn(b"-I -B -S",cmd)
            self.assertIn(b"g21_portable_service.py",cmd)
            self.assertNotIn(b"portable_harness.py",cmd)

    def test_reject_reuse(self):
        with patch.object(c,"prepare",return_value={"manifest.json":(self.root/"manifest.json").read_bytes()}):
            with self.assertRaises(FileExistsError):
                c.build(self.base,self.root)

    def test_reject_tampered_manifest_before_parse(self):
        with patch.object(c,"MANIFEST","0"*64), patch.object(c.json,"loads") as parse:
            with self.assertRaises(ValueError):
                c.verify(self.root)
            parse.assert_not_called()

    def test_reject_wrong_source(self):
        with self.assertRaises(ValueError):
            c.source(c.origin.GATEWAY,c.origin.BASE_GATEWAY_SHA)

    def test_reject_extra_empty_dir(self):
        p = self.root/"foreign"
        p.mkdir()
        self.addCleanup(p.rmdir)
        with self.assertRaises(ValueError):
            c.verify(self.root)

    def test_reject_hardlink(self):
        p = self.root/"README.md"
        link = self.root.parent/"external"
        link.hardlink_to(p)
        self.addCleanup(link.unlink)
        with self.assertRaises(ValueError):
            c.verify(self.root)

    def test_reject_mismatched_entry(self):
        p = self.root/"README.md"
        raw = p.read_bytes()
        self.addCleanup(p.write_bytes,raw)
        p.write_bytes(b"X"+raw[1:])
        with self.assertRaises(ValueError):
            c.verify(self.root)

    def test_reject_bad_zip(self):
        with self.assertRaises(ValueError):
            c.prepare(self.root/"manifest.json")
