"""Model-free public readiness checks only; no admission, no hidden data, no actual run."""
import hashlib
import json
from pathlib import Path
import sys
import unittest
from prepare_public import canonical,manifest,sha
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'reference-capture'))
import evaluator_launch as gate
P=json.loads((ROOT/'PUBLIC-SUITE.json').read_bytes())
D=json.loads((ROOT/'FREEZE-DRAFT.json').read_bytes())
F=D['launch_fields_template']
class Packet(unittest.TestCase):
    def test_exact_bytes(self):
        self.assertEqual(canonical(manifest()),(ROOT/'PUBLIC-SUITE.json').read_bytes())
        self.assertEqual(sha(P),D['known_candidates']['public_suite_sha256_proposed'])
        self.assertEqual(len(P['cases']),38)
    def test_request_schema_and_hashes(self):
        ids=set();hashes=set()
        for row in P['cases']:
            self.assertNotIn(row['id'],ids);ids.add(row['id'])
            self.assertEqual(sha(row['case']),row['case_sha256'])
            self.assertNotIn(row['case_sha256'],hashes);hashes.add(row['case_sha256'])
            self.assertTrue(gate.request(row['case']))
    def test_protocol_public_inputs(self):
        expected=list(zip(['a','ab','The dog','Once upon a time','A B C','123','Hello, world!','x!?'],[1,4,4,8,2,2,4,4]))
        actual=[(bytes.fromhex(r['case']['input_hex']).decode(),r['case']['cap']) for r in P['cases'] if r['category']=='public_valid' and r['case']['mode']=='generate']
        self.assertEqual(actual,expected)
        neg=[r for r in P['cases'] if r['id'].startswith('PUB-N')]
        self.assertEqual(len(neg),16)
        self.assertEqual(len([r for r in neg if r['case']['mode']=='generate']),8)
    def test_mutated_public_case_changes_digest(self):
        case=dict(mode='generate',input_hex='61',cap=1,cancel_at=-1)
        self.assertNotEqual(sha(case),sha(dict(case,cap=2)))
        self.assertNotEqual(sha(case),sha(dict(case,input_hex='62')))
        with self.assertRaises(gate.Hold):gate.request(dict(case,hidden=True))
    def test_draft_rejected(self):
        with self.assertRaises(gate.Hold):gate.validate_freeze(D,P['cases'][0]['case'])
        with self.assertRaises(gate.Hold):gate.validate_freeze(F,P['cases'][0]['case'])
        self.assertFalse(F['explicit_model_execution_authorized'])
        self.assertFalse(F['external_signature_review'])
        self.assertFalse(F['separate_workspace'])
    def test_no_hidden_or_authority(self):
        self.assertFalse(P['hidden_cases_included'])
        self.assertEqual(D['hidden_policy'],dict(valid=12,invalid=8,teacher_schedules=4,salt_min_bits=128,created=False,accessed=False,sha256=None))
        self.assertIsNone(F['held_out_commitment'])
        self.assertIsNone(F['rights_receipt_sha256'])
        self.assertTrue(all(v is None for v in D['private_evidence_obligations'].values()))
    def test_protocol_and_launcher_pins(self):
        def filehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
        self.assertEqual(filehash(ROOT.parent/'protocol.md'),F['protocol_sha256'])
        self.assertEqual(filehash(ROOT.parent/'REFERENCE-CONTRACT-ADDENDUM.md'),F['contract_addendum_sha256'])
        self.assertEqual(filehash(ROOT.parent/'reference-capture/evaluator_launch.py'),D['known_candidates']['reference_capture_source_sha256']['evaluator_launch.py'])
        self.assertEqual(filehash(ROOT.parent/'canonical-evaluation/STAGE-MAPPING.md'),F['stage_mapping_sha256'])
if __name__=='__main__':unittest.main(verbosity=2)
