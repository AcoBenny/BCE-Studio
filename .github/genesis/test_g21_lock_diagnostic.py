"""Cloud-only observer fixtures. No OS security or runtime qualification."""
import ctypes as C
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import g21_lock_diagnostic as d


class DescriptorFixture(d.ps.PolicyACL):
    """Supply in-memory descriptor fields to the original Python verifiers."""
    def __init__(self):
        self.sid = "fixture-private-owner"
        self.owner = self.sid
        self.trustee = self.sid
        self.count = 1
        self.mask = 0x1f01ff
        self.dacl = d.ps.ACL()
        self.owner_field = C.c_int()
        self.ace_field = C.create_string_buffer(24)

    def security_info(self, path, kind, requested, owner, group, dacl, sacl, sd):
        self.directory = Path(path).is_dir()
        self.dacl.count = 1 if self.directory else self.count
        owner._obj.value = C.addressof(self.owner_field)
        dacl._obj.value = C.addressof(self.dacl)
        sd._obj.value = 1
        return 0

    def control(self, sd, flags, rev):
        flags._obj.value = 0x1004 if self.directory else 4
        return True

    def sid_text(self, ptr, value):
        name = self.owner if isinstance(ptr,C.c_void_p) else self.trustee
        self.buffer = C.create_unicode_buffer(self.sid if self.directory else name)
        value._obj.value = C.addressof(self.buffer)
        return True

    def ace(self, dacl, i, out):
        struct.pack_into("<BBHI",self.ace_field,0,0,3 if self.directory else 16,24,
                         0x1f01ff if self.directory else self.mask)
        out._obj.value = C.addressof(self.ace_field)
        return True

    def free(self, sd):
        pass


class Diagnostic(unittest.TestCase):
    def setUp(self):
        self.store = object.__new__(d.ps.Store)
        self.store.path = Path(self.enterContext(tempfile.TemporaryDirectory()))/"store"
        self.store.path.mkdir()
        self.store.acl = DescriptorFixture()
        self.store.directory = self.store.acl.identity(self.store.path)[:2]
        self.lock = self.store.path/d.ps.LOCK
        self.lock.write_bytes(b"0")

    def check(self, expected):
        o = d.Observer()
        try:
            d.observe(self.store,o)
        except Exception as exc:
            r = o.result(exc)
        else:
            r = o.result(None)
        self.assertIsNone(sys.gettrace())
        self.assertEqual(r["first_failure"],expected,r)
        self.assertEqual(r["decision"],"NOT_REPRODUCED" if expected=="NONE" else "HOLD")
        for secret in ("fixture-private", "secret", str(self.store.path), d.ps.LOCK):
            self.assertNotIn(secret,json.dumps(r))
        return r["passed"]

    def test_complete_order(self):
        passed = self.check("NONE")
        self.assertEqual(passed[-1],"lock.byte")
        for label in ("lock.owner_sid","lock.ace_count","lock.ace_access","handle_before.identity",
                      "handle_after.identity","path_after.identity"):
            self.assertIn(label,passed)

    def test_owner_short_circuit(self):
        self.store.acl.owner = "secret"
        self.store.acl.count = 2
        passed = self.check("lock.owner_sid")
        self.assertIn("lock.dacl_present",passed)
        self.assertNotIn("lock.ace_count",passed)
        self.assertNotIn("handle_before.ordinary",passed)

    def test_dacl(self):
        self.store.acl.count = 2
        self.assertIn("lock.owner_sid",self.check("lock.ace_count"))

    def test_ace(self):
        self.store.acl.mask = 0
        self.check("lock.ace_mask")
        self.store.acl.mask = 0x1f01ff
        self.store.acl.trustee = "secret"
        self.check("lock.ace_sid")

    def test_inventory(self):
        self.lock.rename(self.lock.parent/"secret")
        self.check("inventory.name")
        self.assertTrue((self.lock.parent/"secret").exists())

    def test_directory(self):
        self.store.directory = (self.store.directory[0],0)
        self.check("directory.inode")

    def test_file(self):
        (self.store.path.parent/"extra").hardlink_to(self.lock)
        self.check("path_before.link_count")

    def test_handle(self):
        with tempfile.NamedTemporaryFile(dir=self.store.path.parent) as other:
            other.write(b"0")
            other.flush()
            with patch.object(os,"fstat",return_value=os.fstat(other.fileno())):
                self.check("handle_before.inode")

    def test_read_stability(self):
        with tempfile.NamedTemporaryFile(dir=self.store.path.parent) as other:
            with patch.object(os,"fstat",side_effect=[self.lock.stat(),os.fstat(other.fileno())]):
                self.check("handle_after.inode")

    def test_byte_and_size(self):
        self.lock.write_bytes(b"1")
        self.check("lock.byte")
        self.lock.write_bytes(b"secret")
        self.check("lock.size")

    def test_no_deletion(self):
        with self.assertRaises(PermissionError):
            d.deny_mutation("os.remove",("secret",))

    def test_incomplete(self):
        self.assertEqual(d.Observer().result(None)["first_failure"],"incomplete")


if __name__ == "__main__":
    unittest.main()
