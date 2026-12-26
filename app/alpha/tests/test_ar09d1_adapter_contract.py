"""AR09d.1 focused internal synthetic contract tests; no trained model or network."""
import dataclasses
import tempfile
import unittest
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'research/bce-executable-memory/BCE-FCR015'),str(ROOT/'app/alpha')]
import conversion_contracts as cc
import llama_decoder as ld
import model_inventory as mi
import studio_product as sp
import studio_rights as rights
import operation_report as op
import synthetic_fixture as sf

SOURCE='4eb9bb6c24bfc58e2ccd7e857ba8d464149041f837f6893ea954e10b7468e3b6'
INVENTORY='0931edd6e28ebef4d6de0310e33182be2cf79a5e28788e839486fe455d78a0ec'
PLAN='855fd8c8b36ff7aa0304a69830662ade2dad8b12017ebcde1ef42fd371aa5fe9'
BRAIN='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'

class AdapterContract(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
    def profile(self):
        p=sp.Profile(self.root/'profiles','test')
        p.create()
        return p
    def fixture(self,change=None):
        f=self.root/'tiny.gguf'
        sf.fixture_model(f,quant=True,change=change)
        return f
    def test_exact_immutable_registry(self):
        self.assertEqual(cc.ADAPTER_REGISTRY_VERSION,1)
        self.assertEqual(set(cc.ADAPTERS),{'llama','gemma4'})
        for name in ('Llama','gemma','gemma4 ',None):
            self.assertIsNone(cc.adapter_for(name))
            self.assertFalse(cc.capability(name)['executable_schema'])
        with self.assertRaises(TypeError):cc.ADAPTERS['other']=cc.LLAMA_V1
        with self.assertRaises(dataclasses.FrozenInstanceError):cc.GEMMA4_RESERVED.availability='YES'
        self.assertFalse(cc.capability('gemma4')['structural_container'])
        self.assertEqual(cc.capability('gemma4')['routes'],[])
    def test_descriptor_matches_legacy_decoder(self):
        a=cc.LLAMA_V1
        self.assertEqual(set(dict(a.tensor_types)),set(ld.TYPES))
        self.assertEqual((a.tokenizer_model,a.routes,a.backend,a.precision),('llama',('C17','C19'),'cpu','fp32'))
        self.assertEqual(dict(a.limits)['context'],512)
        self.assertEqual(cc.capability('llama')['evidence'],'NOT_REAL_MODEL_QUALIFIED')
    def test_legacy_plan_and_header_identity(self):
        f=self.fixture()
        _,i,d,plan,_=mi.external(f)
        self.assertTrue(d.eligible)
        self.assertEqual((i.source.sha256,i.id,plan.id),(SOURCE,INVENTORY,PLAN))
        self.assertEqual(plan.geometry,(2,16,64,2,1,32,64))
        with self.assertRaises(ValueError):dataclasses.replace(plan,architecture='gemma4')
        p=self.profile()
        h=sp.inspect(p,f,fast=True)
        self.assertEqual((h['hash_status'],h['sha256'],h['decoder_status']),('HEADER_ONLY',None,'NOT_VALIDATED'))
        self.assertNotIn('adapter_binding',h)
        v=sp.inspect(p,f)
        self.assertEqual(v['rights_status'],'RIGHTS_CONFIRMATION_REQUIRED')
        self.assertEqual(v['adapter_contract']['adapter_digest'],cc.LLAMA_V1.digest)
        self.assertTrue(cc.sha(v['adapter_binding']))
    def test_binding_changes_with_runtime_and_profile(self):
        _,i,d,plan,_=mi.external(self.fixture())
        b=cc.adapter_binding(i,plan,'a'*64,'b'*64)
        self.assertNotEqual(b,cc.adapter_binding(i,plan,'c'*64,'b'*64))
        self.assertNotEqual(b,cc.adapter_binding(i,plan,'a'*64,'c'*64))
        with self.assertRaises(ValueError):cc.adapter_binding(i,plan,'invalid','b'*64)
        with self.assertRaises(ValueError):cc.adapter_binding(dataclasses.replace(i,architecture='gemma4'),plan,'a'*64,'b'*64)
    def test_reserved_and_unknown_fail_closed(self):
        p=self.profile()
        for name in ('gemma4','unknown'):
            f=self.root/(name+'.gguf')
            f.write_bytes(sf.fixture([sf.meta('general.architecture',8,sf.s(name))],[sf.tensor('weight',[1],0,0)],4))
            v=sp.inspect(p,f)
            self.assertEqual(v['architecture'],name)
            self.assertEqual((v['decoder_status'],v['rights_status'],v['plan_id']),('UNSUPPORTED_FEATURE','RIGHTS_UNAVAILABLE',None))
            self.assertFalse(v['adapter_contract']['executable_schema'])
            self.assertNotIn('adapter_binding',v)
            target=self.root/(name+'.bcebrain')
            with self.assertRaisesRegex(ValueError,'UNSUPPORTED_FEATURE'):sp.convert(p,f,target,v['sha256'])
            self.assertFalse(target.exists())
    def test_tokenizer_gate(self):
        _,_,d,plan,probe=mi.external(self.fixture(change='tokenizer'))
        self.assertFalse(d.eligible)
        self.assertIsNone(plan)
        self.assertIsNone(probe)
    def test_source_free_c17_hybrid_legacy_identity(self):
        f=self.fixture()
        p=self.profile()
        q=sp.inspect(p,f)
        with self.assertRaisesRegex(ValueError,'RIGHTS_REQUIRED'):sp.convert(p,f,self.root/'brain.bcebrain',SOURCE)
        v=sp.confirm_rights(p,f,SOURCE,q['rights_evidence_digest'],rights.ATTESTATION)
        self.assertEqual(v['rights_status'],'LOCAL_RIGHTS_CONFIRMED')
        target=self.root/'brain.bcebrain'
        built=sp.convert(p,f,target,SOURCE)
        self.assertEqual((built['status'],built['sha256']),('CONTAINER_PASS',BRAIN))
        f.unlink()
        v=sp.validate(p,target,BRAIN)
        self.assertEqual((v['status'],v['plan_id']),('DECODER_SCHEMA_PASS',PLAN))
        self.assertEqual(sp.run(p,target,BRAIN,'a',1,route='C19')['route'],'UNKNOWN')
        out=sp.run(p,target,BRAIN,'a',1,route='C17')
        self.assertEqual((out['status'],out['route']),('EXPERIMENTAL_GENERATION','NEURAL_C17'))
        self.assertTrue(cc.sha(out['receipt']['adapter_binding']))
        self.assertEqual(sp.activate(p,target,BRAIN)['status'],'ACTIVATED_EXPERIMENTAL')
        hybrid=sp.run(p,target,BRAIN,'a',1,route='C19')
        self.assertEqual(hybrid['route'],'NEURAL_C17')
        self.assertEqual(hybrid['receipt']['adapter_binding'],out['receipt']['adapter_binding'])
        self.assertEqual(hybrid['receipt']['hybrid_cost']['route_policy'],'C19_PRIVATE_DIRECT')
    def test_receipt_digest_allowlist(self):
        self.assertEqual(op.redact({'adapter_digest':'a'*64,'adapter_binding':'b'*64,'path':'SECRET','other':'SECRET'}),{'adapter_digest':'a'*64,'adapter_binding':'b'*64})
        self.assertEqual(op.redact({'adapter_binding':'SECRET'}),{})

if __name__=='__main__':unittest.main()
