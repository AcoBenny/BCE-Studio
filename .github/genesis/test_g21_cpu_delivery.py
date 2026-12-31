"""Test only offline external custody boundaries."""
import hashlib
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import g21_cpu_delivery as delivery


class Package(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.p = self.root / "manifest.json"
        self.p.write_bytes(b"fixture")
        self.sha = hashlib.sha256(b"fixture").hexdigest()

    def test_pins_before_parse(self):
        for source, digest in [(delivery.SOURCE, "0"*64), ("0"*40, delivery.MANIFEST),
                               (delivery.SOURCE, delivery.MANIFEST)]:
            with self.assertRaisesRegex(ValueError, "HOLD_DELIVERY"):
                delivery.verify(self.root, source, digest)

    def test_inventory(self):
        (self.root/"nested").mkdir()
        (self.root/"nested/one").write_bytes(b"test")
        files = {"nested/one"}
        self.assertEqual(delivery.inventory(self.root, files).keys(), files | {"nested","manifest.json"})
        (self.root/"foreign").mkdir()
        with self.assertRaises(ValueError):
            delivery.inventory(self.root, files)
        self.assertTrue((self.root/"foreign").is_dir())

    def test_file_tamper(self):
        self.assertEqual(delivery.read_checked(self.p, 7, self.sha, retain=True)[0], b"fixture")
        self.p.write_bytes(b"Fixture")
        with self.assertRaises(ValueError):
            delivery.read_checked(self.p, 7, self.sha)

    def test_reparse(self):
        with self.assertRaises(ValueError):
            delivery.identity(SimpleNamespace(st_file_attributes=1024))

    def test_link(self):
        os.link(self.p, self.root/"alias")
        with self.assertRaises(ValueError):
            delivery.read_checked(self.p, 7, self.sha)

    def test_symlink(self):
        link = self.root/"alias"
        link.symlink_to(self.p)
        with self.assertRaises(ValueError):
            delivery.read_checked(link, 7, self.sha)

    def test_bound(self):
        with self.assertRaises(ValueError):
            delivery.read_checked(self.p, 6, self.sha)


if __name__ == "__main__":
    unittest.main()
