"""Focused new controls: public archive integrity, corrected freeze and fail-closed routing."""
import copy
import io
import json
from pathlib import Path
import sys
import unittest
import zipfile

import readiness as r
sys.path.insert(0,str(r.ROOT/'canonical-evaluation'))
import capture_bce as b
import evaluator_launch as gate

class Readiness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads(r.CATALOG.read_bytes())
        cls.d=json.loads((r.ROOT/'operator-kit/CORRECTED-FREEZE-DRAFT.json').read_bytes())
    def test_exact_archives(self):
        out=r.verify(r.ROOT,('linux','windows'))
        self.assertEqual([out['platforms'][x]['binaries_verified'] for x in ('linux','windows')],[2,3])
        self.assertFalse(out['real_execution_authorized'])
    def test_truncated_or_tampered_archive(self):
        s=self.c['platforms']['windows'];blob=r.read(r.ROOT/s['archive'])
        for bad in (blob[:-1],bytes([blob[0]^1])+blob[1:]):
            with self.assertRaises(r.Hold):r.verify_zip(bad,s,'windows',r.ROOT)
    def test_wrong_platform(self):
        s=self.c['platforms']['windows']
        with self.assertRaises(r.Hold):r.verify_zip(r.read(r.ROOT/s['archive']),s,'linux',r.ROOT)
    def test_extra_member_refused_even_with_changed_outer_digest(self):
        s=copy.deepcopy(self.c['platforms']['windows'])
        stream=io.BytesIO(r.read(r.ROOT/s['archive']))
        with zipfile.ZipFile(stream,'a') as z:z.writestr('../unexpected','x')
        raw=stream.getvalue();s.update(bytes=len(raw),sha256=r.sha(raw))
        with self.assertRaises(r.Hold):r.verify_zip(raw,s,'windows',r.ROOT)
    def test_corrected_identity_and_old_rejected(self):
        f=self.d['launch_fields_template']
        b.reference_identity(f)
        for k,v in [('binary_sha256','f3c6f808a84563599568bbe77ae9df10f5b20ac3a200f346bbdfe3f7e7f2a758'),
                    ('binary_sha256',self.d['known_historical_only']['windows_binary_sha256']),
                    ('build_receipt_sha256','4be890b12efd7ab4a93e0bbd22e1cc88cb1dfdba03d5dc36f761437c903e8bd0')]:
            with self.assertRaises(b.c.Hold):b.reference_identity(dict(f,**{k:v}))
    def test_corrected_draft_still_not_executable(self):
        f=self.d['launch_fields_template'];self.assertEqual(f['canonical_toolset_sha256'],b.toolset_digest())
        self.assertIsNone(f['held_out_commitment']);self.assertIsNone(f['evaluator_id'])
        self.assertFalse(f['explicit_model_execution_authorized'])
        with self.assertRaises(gate.Hold):b.freeze(f,{'mode':'inventory'})
    def test_public_pin_mismatch(self):
        with self.assertRaises(r.Hold):r.bindings(r.ROOT,{'protocol.md':'0'*64})
    def test_archive_receipt_mismatch(self):
        s=copy.deepcopy(self.c['platforms']['windows'])
        s['receipts']['receipt.json']='protocol.md'
        with self.assertRaises(r.Hold):r.verify_zip(r.read(r.ROOT/s['archive']),s,'windows',r.ROOT)
if __name__=='__main__':unittest.main(verbosity=2)
