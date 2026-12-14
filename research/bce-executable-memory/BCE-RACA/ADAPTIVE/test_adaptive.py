"""Synthetic metadata and actual portable logic tests; no native model calls."""
import json,struct,tempfile,unittest,sys,types
from pathlib import Path
from unittest.mock import patch
import adaptive_profile as A
import gguf_manager as G
import test_gguf as fixture
from test_gguf import P
M=A.MIB; I=A.GIB

def st(x):b=x.encode();return struct.pack('<Q',len(b))+b
def kv(name,v):
    if isinstance(v,str):return st(name)+struct.pack('<I',8)+st(v)
    if isinstance(v,list):return st(name)+struct.pack('<IIQ',9,4,len(v))+struct.pack('<'+'I'*len(v),*v)
    return st(name)+struct.pack('<II',4,v)
def sample():return {'ram_total':int(15.73*I),'ram':int(7.70*I),'commit':int(13.15*I),'storage':int(174.18*I)}
def margins(s,engine=False):
    floors={'ram':max(3*I,(s['ram_total']+4)//5),'commit':2*I,'storage':256*M,'vram':I};return {k:max(0,s[k]-v) if k in s and type(s[k]) is int else None for k,v in floors.items()},floors
R=types.SimpleNamespace(margins=margins)
def meta():
    # Illustrative synthetic geometry, NOT metadata from owner's actual Gemma file.
    return {'general.architecture':'gemma4','gemma4.block_count':35,'gemma4.embedding_length':1536,'gemma4.feed_forward_length':6144,'gemma4.context_length':32768,'gemma4.attention.head_count':8,'gemma4.attention.head_count_kv':[1]*35,'gemma4.attention.key_length':512,'gemma4.attention.value_length':512,'gemma4.attention.key_length_swa':256,'gemma4.attention.value_length_swa':256,'gemma4.attention.shared_kv_layers':20,'gemma4.attention.sliding_window':512,'vocab_count':262144}
class Adaptive(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def write(self,m,extra=b''):
        fields={k:v for k,v in m.items() if k!='vocab_count'};tok=st('tokenizer.ggml.tokens')+struct.pack('<IIQ',9,8,2)+st('hello')+st('world')
        p=self.root/'test.gguf';p.write_bytes(struct.pack('<4sIQQ',b'GGUF',3,1,len(fields)+1)+b''.join(kv(k,v) for k,v in fields.items())+tok+extra);return p
    def test_metadata_keeps_dimensions_skips_token_text(self):
        m=A.metadata(self.write(meta()));self.assertEqual(m['vocab_count'],2);self.assertEqual(m['gemma4.attention.head_count_kv'],[1]*35);self.assertNotIn('tokenizer.ggml.tokens',m);self.assertEqual(A.shape(m)['layers'],35)
    def test_truncation(self):
        p=self.write(meta());p.write_bytes(p.read_bytes()[:-3]);self.assertRaises(ValueError,A.metadata,p)
    def test_bad_shape(self):
        m=meta();m['gemma4.attention.head_count_kv']=[1];self.assertRaises(ValueError,A.shape,m)
    def test_unknown_arch(self):
        m=meta();m['general.architecture']='unknown';self.assertRaises(ValueError,A.shape,m)
    def test_no_shared_discount(self):
        shape=A.shape(meta());self.assertEqual(shape['kv_f16_bytes_per_token_all_layers'],35*2*(512+512));self.assertEqual(shape['shared_kv_layers_reported'],20)
    def test_reported_case_legacy_hold_adaptive_fit(self):
        size=int(2.65*I);g={'devices':[{'name':'RTX 3070','free_mib':8018}]};s=sample()
        with patch.dict(sys.modules,{'cog004_resources':R}):
            self.assertRaises(ValueError,G.plan,size,s,12,g)
            p=A.plan(size,s,12,g,A.shape(meta()),G.plan)
        self.assertEqual(p['context'],2048);self.assertLessEqual(p['estimate_bytes'],p['margins']['ram']);self.assertEqual(p['reserve_floors']['ram'],max(3*I,(s['ram_total']+4)//5));self.assertIsNone(p['vram_budget_bytes']);self.assertFalse(p['gpu_candidates'][0]['admitted']);self.assertLessEqual(p['job_commit_limit_bytes'],p['margins']['commit']);self.assertEqual(p['breakdown']['mapped_weight_bytes'],size)
    def test_low_ram_commit_unknown_hold(self):
        for k,v in [('ram',3*I),('commit',2*I),('ram',None)]:
            s=sample();s[k]=v
            with patch.dict(sys.modules,{'cog004_resources':R}):self.assertRaises(ValueError,A.plan,int(2.65*I),s,12,{},A.shape(meta()),G.plan)
    def test_reserve_guard(self):
        s=sample();_,f=margins(s);A.guard(s,f);s['ram']=f['ram']-1;self.assertRaises(ValueError,A.guard,s,f)
    def test_flags(self):
        p={'planner':'gguf_mmap_pilot','context':512,'threads':6};args=G.command(Path('llama-server.exe'),Path('test.gguf'),p,49153,self.root/'session.key','alias');self.assertIn('--mmap',args);self.assertIn('--no-repack',args);self.assertIn('--log-file',args);self.assertNotIn('--log-disable',args);self.assertEqual(args[args.index('--device')+1],'none');self.assertEqual(args[args.index('--n-gpu-layers')+1],'0')
    def test_no_auto_gpu_even_if_fit(self):
        g=A.candidates(int(2.65*I),A.shape(meta()),{'devices':[{'name':'GPU','free_mib':8018}]})[0];self.assertTrue(g['cuda_screen_fit']);self.assertFalse(g['admitted']);self.assertTrue(g['hybrid_auto'].startswith('HOLD'))
    def test_diagnostic_preserved_on_preflight_failure_and_chat(self):
        # use existing fake-process harness without importing its test cases into this suite
        t=fixture.Tests();t.setUp()
        try:
            ids=t.import_both()
            with patch.object(P,'observed',return_value={'ram':1,'commit':1,'storage':0}),patch.object(G,'Owned') as owned:self.assertRaises(ValueError,t.b.start,ids[0]);owned.assert_not_called()
            report=t.b.last_attempt;self.assertEqual(report['status'],'HOLD');self.assertFalse(report['native_launch']);path=Path(t.b.last_report)/'admission.json';self.assertEqual(json.loads(path.read_text())['status'],'HOLD')
            t.app.chat('Salut','native');self.assertEqual(t.b.public()['last_attempt']['reason'],report['reason']);self.assertTrue(path.is_file())
        finally:t.tearDown()
    def test_runtime_detection_no_registration(self):
        t=fixture.Tests();t.setUp()
        try:
            d=t.root/'llama-win-cpu';d.mkdir();e=d/'llama-server.exe';t.makepe(e)
            with patch.object(G,'HERE',t.root):self.assertIn(str(e),t.b.runtime_candidates())
            self.assertIsNone(t.b.engine);self.assertIsNone(t.b.proc)
        finally:t.tearDown()
# unittest discovery must not duplicate imported prior suite.
    def test_tensor_spans_and_hybrid_screen(self):
        m=meta();m['gemma4.block_count']=2;m['gemma4.attention.head_count_kv']=[1,1];m['gemma4.attention.shared_kv_layers']=0
        fields={k:v for k,v in m.items() if k!='vocab_count'};tok=st('tokenizer.ggml.tokens')+struct.pack('<IIQ',9,8,2)+st('hello')+st('world')
        descriptors=b''.join(st(name)+struct.pack('<IQIQ',1,32,0,offset) for name,offset in [('blk.0.w',0),('blk.1.w',32),('output.w',64)])
        raw=struct.pack('<4sIQQ',b'GGUF',3,3,len(fields)+1)+b''.join(kv(k,v) for k,v in fields.items())+tok+descriptors
        raw+=b'\0'*((-len(raw))%32)+b'\0'*96;p=self.root/'layered.gguf';p.write_bytes(raw)
        model=A.shape(A.metadata(p));self.assertEqual(model['layer_file_spans'],[32,32]);self.assertEqual(sum(model['layer_file_spans'])+model['non_layer_file_span'],len(raw));c=A.candidates(len(raw),model,{'devices':[{'name':'GPU','free_mib':8192}]})[0];self.assertEqual(c['hybrid_screen_layers'],1);self.assertEqual(c['host_offload_credit_bytes'],0);self.assertFalse(c['admitted'])
    def test_new_planner_path_integrated_and_sampled(self):
        t=fixture.Tests();t.setUp()
        try:
            ids=t.import_both();row=t.b.catalog[ids[0]].copy();row['size']=int(2.65*I)
            with patch.dict(sys.modules,{'cog004_resources':R}),patch.object(P,'observed',return_value=sample()),patch.object(G,'gguf',return_value=row),patch.object(A,'metadata',return_value=meta()),patch.object(G,'Owned',fixture.Process),patch.object(G,'http_json',side_effect=t.response):
                t.b.start(ids[0]);self.assertEqual(t.b.profile['planner'],'gguf_mmap_pilot');self.assertEqual(t.b.last_attempt['status'],'READY');self.assertTrue(t.b.last_attempt['native_launch']);self.assertIn('ram',t.b.last_attempt['global_min_sampled']);self.assertEqual(t.b.proc.args[2],t.b.profile['job_commit_limit_bytes']);self.assertEqual(t.b.complete('test',t.root),'fixture reply');self.assertTrue((t.b.run_dir/'chat-last.json').is_file());self.assertNotIn('fixture reply',(t.b.run_dir/'chat-last.json').read_text())
        finally:t.tearDown()
