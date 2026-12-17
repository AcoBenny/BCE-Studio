"""C13 focused contract. Synthetic files only; upstream comparison is separate."""
import hashlib, json, os, struct, tempfile, time, unittest, sys
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
ENGINE=ROOT/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ENGINE))
import gguf_inspector as ins

def u(n): return struct.pack('<Q',n)
def i(n): return struct.pack('<I',n)
def s(v):
    b=v.encode() if isinstance(v,str) else v
    return u(len(b))+b
def meta(k,t,v):return s(k)+i(t)+v
def tensor(n,d,t,o): return s(n)+i(len(d))+b''.join(u(x) for x in d)+i(t)+u(o)
DEFAULT_META=[
    meta('general.architecture',8,s('llama')),
    meta('general.alignment',4,i(32)),
    meta('general.file_type',4,i(15)),
    meta('general.license',8,s('MIT')),
    meta('llama.context_length',4,i(2048)),
    meta('llama.embedding_length',4,i(256)),
    meta('llama.block_count',4,i(2)),
    meta('llama.attention.head_count',4,i(4)),
    meta('llama.attention.head_count_kv',4,i(2)),
    meta('tokenizer.ggml.model',8,s('llama')),
    meta('tokenizer.ggml.tokens',9,i(8)+u(3)+s('a')+s('b')+s('ș')),
    meta('tokenizer.ggml.bos_token_id',4,i(1)),
    meta('tokenizer.chat_template',8,s('private-template-DO-NOT-EXPORT')),
]
DEFAULT_TENSORS=[tensor('mixed_q4',[256,2],12,0),tensor('mixed_f32',[4],0,288)]
def fixture(m=None,t=None,data=304,version=3,alignment=32):
    m=DEFAULT_META if m is None else m;t=DEFAULT_TENSORS if t is None else t
    h=b'GGUF'+i(version)+u(len(t))+u(len(m))+b''.join(m)+b''.join(t)
    return h+b'\0'*(-len(h)%alignment)+b'\0'*data
class InspectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.p=self.root/'fixture.gguf'
    def tearDown(self): self.tmp.cleanup()
    def run_file(self,b=None,**kw):
        self.p.write_bytes(fixture() if b is None else b);before=self.p.read_bytes()
        try:return ins.inspect_model(self.p,**kw)
        finally:self.assertEqual(self.p.read_bytes(),before)
    def test_inventory(self):
        r=self.run_file()
        self.assertEqual(r['architecture'],'llama')
        self.assertEqual(r['tensor_count'],2)
        self.assertEqual(r['tensor_bytes'],304)
        self.assertEqual(r['tensor_elements'],516)
        self.assertEqual(r['quantization']['Q4_K']['bytes'],288)
        self.assertEqual(r['quantization']['F32']['bytes'],16)
        self.assertEqual(r['tokenizer']['vocabulary_count'],3)
        self.assertEqual(r['tokenizer']['model'],'llama')
        self.assertEqual(r['tokenizer']['special_ids']['bos_token_id'],1)
        self.assertTrue(r['tokenizer']['chat_template_present'])
        self.assertEqual(r['sha256'],hashlib.sha256(self.p.read_bytes()).hexdigest())
        self.assertIn('NOT_IMPLEMENTED',r['conversion_status'])
        self.assertNotIn('private-template',json.dumps(r))
        self.assertNotIn(str(self.root),json.dumps(r))
    def test_header_only(self):
        r=self.run_file(full_hash=False);self.assertIsNone(r['sha256']);self.assertEqual(r['hash_status'],'HEADER_ONLY')
    def test_unsupported_architecture_and_shard(self):
        r=self.run_file(fixture(m=[meta('general.architecture',8,s('future')),meta('split.count',4,i(2))]))
        self.assertEqual(r['compatibility'],'UNSUPPORTED_ARCHITECTURE')
        r=self.run_file(fixture(m=DEFAULT_META+[meta('split.count',4,i(2))]))
        self.assertEqual(r['compatibility'],'UNSUPPORTED_SHARDED')
    def test_bad_inputs(self):
        cases=[
            b'not gguf',fixture(version=2),fixture()[:-1],
            b'GGUF'+i(3)+u(2**64-1)+u(0),
            b'GGUF'+i(3)+u(1)+u(2**64-1),
            b'GGUF'+i(3)+u(1)+u(1)+u(2**64-1),
            fixture(m=DEFAULT_META+[DEFAULT_META[0]]),
            fixture(m=DEFAULT_META+[meta('bad',9,i(9)+u(1))]),
            fixture(m=DEFAULT_META+[meta('bad',9,i(8)+u(2**64-1))]),
            fixture(m=DEFAULT_META+[meta('bad',8,s(b'\xff'))]),
            fixture(m=DEFAULT_META+[meta('bad',7,b'\x02')]),
            fixture(m=DEFAULT_META+[meta('bad',99,b'')]),
            fixture(m=DEFAULT_META+[meta('tokenizer.ggml.scores',9,i(4)+u(3)+i(1)*3)]),
            fixture(m=DEFAULT_META+[meta('tokenizer.ggml.token_type',9,i(5)+u(1)+i(1))]),
            fixture(m=DEFAULT_META+[meta('tokenizer.ggml.eos_token_id',4,i(999))]),
            fixture(m=[meta('general.architecture',8,s('llama')),meta('general.alignment',4,i(3))]),
            fixture(t=[tensor('dup',[4],0,0),tensor('dup',[4],0,32)]),
            fixture(t=[tensor('a',[4],0,0),tensor('b',[4],0,0)]),
            fixture(t=[tensor('a',[4],0,1)]),
            fixture(t=[tensor('a',[255,2],12,0)]),
            fixture(t=[tensor('a',[0],0,0)]),
            fixture(t=[tensor('a',[2**63,2**63],0,0)]),
            fixture(t=[tensor('a',[1],999,0)]),
            fixture(t=[tensor('a',[1],0,2**64-32)]),
            fixture(t=[tensor('a',[1,1,1,1,1],0,0)]),
        ]
        for n,b in enumerate(cases):
            with self.subTest(case=n),self.assertRaises(ins.InspectionError):self.run_file(b)
    def test_other_file_types(self):
        self.p.write_bytes(fixture())
        with self.assertRaises(ins.InspectionError):ins.inspect_model(self.root)
        if hasattr(os,'symlink'):
            link=self.root/'link.gguf';link.symlink_to(self.p)
            with self.assertRaises(ins.InspectionError):ins.inspect_model(link)
        if hasattr(os,'mkfifo'):
            fifo=self.root/'fifo.gguf';os.mkfifo(fifo)
            with self.assertRaises(ins.InspectionError):ins.inspect_model(fifo)
    def test_sparse_header_only(self):
        self.p.write_bytes(fixture())
        with self.p.open('r+b') as f:f.truncate(4*1024**3)
        r=ins.inspect_model(self.p,full_hash=False);self.assertEqual(r['file_bytes'],4*1024**3)
        self.assertEqual(r['tensor_bytes'],304)
    def test_budget_and_resource_estimate(self):
        r=self.run_file();e=r['resources'];self.assertEqual(e['source_payload_bytes'],304)
        self.assertIsNone(e['runtime_peak_ram_bytes'])
        self.assertGreaterEqual(e['illustrative_pass_through_disk_bytes'],304)
    def test_mutation_refused(self):
        self.p.write_bytes(fixture())
        original=ins._hash_file
        def mutate(f):
            v=original(f)
            with self.p.open('ab') as out:out.write(b'x')
            return v
        with patch.object(ins,'_hash_file',mutate),self.assertRaises(ins.InspectionError):ins.inspect_model(self.p)
if __name__=='__main__':unittest.main(verbosity=2)
