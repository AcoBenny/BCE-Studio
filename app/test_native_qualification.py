"""AR02a boundary controls; synthetic header is never executed."""
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

import native_qualification as q


class CandidateIdentity(unittest.TestCase):
    def test_digest_and_header_refusals(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"candidate.exe"
            path.write_bytes(b"not an executable")
            with self.assertRaisesRegex(ValueError, "identity mismatch"):
                q.trusted_exe(path, "0"*64)
            with self.assertRaisesRegex(ValueError, "DOS header"):
                q.trusted_exe(path, hashlib.sha256(path.read_bytes()).hexdigest())

    def test_x64_header_only_and_wrong_machine(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"fixture.exe"
            raw = bytearray(90)
            raw[:2] = b"MZ"
            struct.pack_into("<I", raw, 60, 64)
            raw[64:68] = bytes((80, 69, 0, 0))
            struct.pack_into("<H", raw, 68, 0x8664)
            struct.pack_into("<H", raw, 88, 0x20b)
            p.write_bytes(raw)
            self.assertEqual(q.trusted_exe(p, hashlib.sha256(raw).hexdigest()), p)
            struct.pack_into("<H", raw, 68, 0x14c)
            p.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "x64"):
                q.trusted_exe(p, hashlib.sha256(raw).hexdigest())

    def test_production_native_remains_held(self):
        with self.assertRaisesRegex(ValueError, "AR02"):
            q.launch.arena_service.require_route("symbolic", "native")


if __name__ == "__main__":
    unittest.main()
