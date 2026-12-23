"""Focused developer tests of runner missing-runtime control, not Windows package acceptance."""
from pathlib import Path
import tempfile
import unittest
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import one_click_package as p

class MissingRuntimeProbe(unittest.TestCase):
    def make_layout(self,tmp):
        local=Path(tmp)/"local";local.mkdir()
        root=local/"app";workspace=local/"data";workspace.mkdir()
        runtime=root/"payload/runtime";runtime.mkdir(parents=True)
        python=runtime/"python.exe";python.write_bytes(b"fixture exact bytes")
        witness=workspace/"owner.txt";witness.write_text("unchanged")
        return local,root,workspace,python,witness

    def test_same_volume_withdrawal_and_exact_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            local,root,workspace,python,witness=self.make_layout(tmp)
            old=p.core.file_hash(python)
            with p.missing_runtime_probe(python,root,workspace):
                self.assertFalse(python.exists())
                backups=list(local.glob("bce-negative-runtime-*"))
                self.assertEqual(len(backups),1)
                self.assertEqual(backups[0].stat().st_dev,python.parent.stat().st_dev)
                self.assertEqual(p.core.file_hash(backups[0]/"python.exe"),old)
                self.assertEqual(list(python.parent.iterdir()),[])
            self.assertEqual(p.core.file_hash(python),old)
            self.assertFalse(list(local.glob("bce-negative-runtime-*")))
            self.assertEqual(witness.read_text(),"unchanged")

    def test_exception_restores_exact_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            local,root,workspace,python,witness=self.make_layout(tmp)
            old=p.core.file_hash(python)
            with self.assertRaisesRegex(RuntimeError,"injected"):
                with p.missing_runtime_probe(python,root,workspace):
                    raise RuntimeError("injected")
            self.assertEqual(p.core.file_hash(python),old)
            self.assertFalse(list(local.glob("bce-negative-runtime-*")))
            self.assertEqual(witness.read_text(),"unchanged")

if __name__=="__main__": unittest.main()
