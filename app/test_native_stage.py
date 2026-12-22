"""Focused AR02b staging controls. Synthetic headers never execute."""
import hashlib
import os
from pathlib import Path
import struct
import tempfile
import unittest

from native_stage import materialize
from native_qualification import trusted_exe


def pe():
    b=bytearray(90)
    b[:2]=b"MZ"
    struct.pack_into("<I",b,60,64)
    b[64:68]=bytes((80,69,0,0))
    struct.pack_into("<H",b,68,0x8664)
    struct.pack_into("<H",b,88,0x20b)
    return bytes(b)


class Stage(unittest.TestCase):
    def test_hardlinked_build_output_copied_not_admitted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/"build.exe"; alias=root/"alias.exe"
            raw=pe(); source.write_bytes(raw); os.link(source,alias)
            expected=hashlib.sha256(raw).hexdigest()
            with self.assertRaises(ValueError):
                trusted_exe(source,expected)
            r=materialize(source,root/"owned",expected)
            self.assertEqual(r["source_links"],2)
            self.assertEqual(r["staged_links"],1)
            self.assertEqual(r["status"],"STAGED_EXACT_BYTES_NOT_QUALIFIED")
            self.assertEqual(Path(r["path"]).read_bytes(),raw)
            self.assertEqual(source.read_bytes(),alias.read_bytes())
            self.assertNotEqual(source.stat().st_ino,Path(r["path"]).stat().st_ino)

    def test_wrong_digest_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/"build.exe"; source.write_bytes(pe())
            with self.assertRaisesRegex(ValueError,"SHA mismatch"):
                materialize(source,root/"stage","0"*64)
            before=(root/"stage/engine.exe").read_bytes()
            with self.assertRaises(FileExistsError):
                materialize(source,root/"stage",hashlib.sha256(pe()).hexdigest())
            self.assertEqual((root/"stage/engine.exe").read_bytes(),before)
            self.assertEqual(source.read_bytes(),pe())

    def test_unlinked_source_regular_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/"build.exe"; source.write_bytes(pe())
            r=materialize(source,root/"stage",hashlib.sha256(pe()).hexdigest())
            self.assertEqual(r["source_links"],1)
            self.assertEqual(r["staged_links"],1)

    @unittest.skipIf(os.name=="nt","symlink test may require Windows privilege")
    def test_symlink_source_refused_before_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); target=root/"target.exe"; target.write_bytes(pe())
            source=root/"source.exe"; source.symlink_to(target)
            with self.assertRaises(ValueError):
                materialize(source,root/"stage",hashlib.sha256(pe()).hexdigest())
            self.assertFalse((root/"stage").exists())


if __name__=="__main__":
    unittest.main()
