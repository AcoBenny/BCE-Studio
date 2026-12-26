"""Focused custody and device-memory normalization tests; no DLL loads in fixtures."""
import ctypes
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import ggml_native_probe as p


class ProbeTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.archive=self.root/"runtime.zip"
        self.out=self.root/"out"
        self.out.mkdir()

    def archive_with(self,entries):
        with zipfile.ZipFile(self.archive,"w") as z:
            for name,data in entries:
                z.writestr(name,data)
        return p.file_sha(self.archive)

    def test_digest_mismatch_refused_before_extract(self):
        self.archive_with([("ggml.dll",b"fixture")])
        with self.assertRaisesRegex(ValueError,"HOLD_ARCHIVE_DIGEST"):
            p.extract_verified(self.archive,self.out)
        self.assertEqual(list(self.out.iterdir()),[])

    def test_verified_layout_fixture_only(self):
        digest=self.archive_with([("bin/ggml.dll",b"fixture"),("bin/llama.dll",b"fixture"),("bin/ggml-base.dll",b"fixture")])
        with patch.object(p,"ARCHIVE_SHA",digest):
            self.assertEqual(p.extract_verified(self.archive,self.out),self.out/"bin")

    def test_missing_export_named(self):
        with self.assertRaisesRegex(ValueError,"HOLD_MISSING_EXPORT:ggml_backend_dev_memory"):
            p.function(object(),"ggml_backend_dev_memory",[],None)

    def test_escape_refused(self):
        digest=self.archive_with([("../escape.dll",b"fixture")])
        with patch.object(p,"ARCHIVE_SHA",digest),self.assertRaisesRegex(ValueError,"HOLD_ARCHIVE_MEMBER"):
            p.extract_verified(self.archive,self.out)
        self.assertFalse((self.root/"escape.dll").exists())

    def test_models_refused(self):
        digest=self.archive_with([("model.gguf",b"fixture")])
        with patch.object(p,"ARCHIVE_SHA",digest),self.assertRaisesRegex(ValueError,"HOLD_UNEXPECTED_MODEL_ASSET"):
            p.extract_verified(self.archive,self.out)

    def test_zero_unknown_not_zero_capacity(self):
        def memory(_,free,total):
            ctypes.cast(free,ctypes.POINTER(ctypes.c_size_t))[0]=0
            ctypes.cast(total,ctypes.POINTER(ctypes.c_size_t))[0]=0
        self.assertEqual(p.memory(None,memory)["status"],"UNKNOWN")

    def test_valid_engine_device_report_not_model_budget(self):
        def memory(_,free,total):
            ctypes.cast(free,ctypes.POINTER(ctypes.c_size_t))[0]=10
            ctypes.cast(total,ctypes.POINTER(ctypes.c_size_t))[0]=20
        r=p.memory(None,memory)
        self.assertEqual(r["free_bytes"],10)
        self.assertEqual(r["scope"],"GGML_DEVICE_REPORT_NOT_MODEL_BUDGET")


if __name__=="__main__":
    unittest.main()
