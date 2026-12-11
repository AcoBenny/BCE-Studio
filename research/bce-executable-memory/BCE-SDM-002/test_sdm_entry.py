"""Prepared fixture tests for SDM builder composition."""
import tempfile,unittest,hashlib
from pathlib import Path
import sdm_entry as S
class Builder(unittest.TestCase):
    def test_derivation(self):
        for p in S.PINS:S.pinned(p)
        actual=S.derive(S.R.read('build_kit.py').decode())
        compile(actual,'derived','exec')
        self.assertIn('attach(kit,payload)',actual)
        self.assertLess(actual.index('attach(kit,payload)'),actual.index('(payload/P.MANIFEST).write_text'))
        self.assertIn('finish(kit,payload)',actual)
    def test_probe_and_qualifier(self):
        probe=S.derive_probe()
        self.assertIn('verify_defender(raw)',probe)
        self.assertIn('External VC runtime',probe)
        q=S.derive_qualifier(S.R.read('qualify_install.py').decode())
        compile(q,'qualifier','exec')
        self.assertIn("dest/'sdm/runtime_probe.py'",q)
        self.assertIn("dest/'sdm/smoke.py'",q)
    def test_attach_and_launcher(self):
        with tempfile.TemporaryDirectory() as td:
            kit=Path(td);payload=kit/'payload';payload.mkdir()
            S.attach(kit,payload)
            (payload/'manifest.json').write_bytes(b'fixture')
            (kit/'README.txt').write_bytes(b'original')
            S.finish(kit,payload)
            cmd=(kit/'INSTALL.cmd').read_text('ascii')
            self.assertIn(hashlib.sha256(b'fixture').hexdigest(),cmd)
            self.assertIn('SDM.ps1',cmd)
            self.assertNotIn('-ExecutionPolicy',cmd)
            self.assertEqual((payload/'sdm/runtime_probe.py').read_bytes(),S.derive_probe().encode('utf-8'))
            self.assertEqual((payload/'sdm/smoke.py').read_bytes(),S.pinned(S.BASE/'smoke.py'))
            self.assertEqual((kit/'SDM.ps1').read_bytes(),S.pinned(S.HERE/'SDM.ps1'))
if __name__=='__main__':unittest.main(verbosity=2)
