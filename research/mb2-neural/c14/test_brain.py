import hashlib, json, os, struct, tempfile, unittest, sys, subprocess, ast
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'bce-executable-memory/BCE-FCR015'),str(Path(__file__).resolve().parents[1]/'c13')]
from test_inspector import fixture, tensor, meta, i, u, s, DEFAULT_META
import brain_container as bc

class BrainTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name);self.src=self.root/'tiny.gguf';self.dst=self.root/'tiny.bcebrain'
        self.src.write_bytes(fixture())
    def tearDown(self):self.tmp.cleanup()
    def test_roundtrip(self):
        before=self.src.read_bytes()
        r=bc.build(self.src,self.dst)
        self.assertEqual(r['status'],'CONTAINER_PASS')
        m=bc.verify(self.dst,expected=r['sha256'])
        self.assertEqual(m['source_sha256'],hashlib.sha256(before).hexdigest())
        self.assertEqual(bc.read_tensor(self.dst,'mixed_q4',0,288,expected=r['sha256']),bytes(288))
        self.assertEqual(self.src.read_bytes(),before)
        self.src.unlink()
        self.assertEqual(bc.verify(self.dst,expected=r['sha256']),m)
    def test_cancel_resume_determinism(self):
        with patch.object(bc,'CHUNK',128):
            with self.assertRaises(bc.Paused):bc.build(self.src,self.dst,cancel=lambda n:n>=128)
            self.assertFalse(self.dst.exists())
            r=bc.build(self.src,self.dst)
            fresh=bc.build(self.src,self.root/'fresh.bcebrain')
            self.assertEqual(r['sha256'],fresh['sha256'])
            self.assertGreater(r['reused_bytes'],0)
    def test_tamper_refusal(self):
        r=bc.build(self.src,self.dst)
        with self.dst.open('r+b') as f:f.seek(40);f.write(b'X')
        with self.assertRaises(bc.BrainError):bc.verify(self.dst,expected=r['sha256'])
    def test_no_overwrite(self):
        self.dst.write_bytes(b'protected')
        with self.assertRaises(bc.BrainError):bc.build(self.src,self.dst)
        self.assertEqual(self.dst.read_bytes(),b'protected')
        with self.assertRaises(bc.BrainError):bc.build(self.src,self.src)
    def test_unsupported(self):
        self.src.write_bytes(fixture(m=[meta('general.architecture',8,s('unknown'))]))
        with self.assertRaises(bc.BrainError):bc.build(self.src,self.dst)
    def test_safetensors(self):
        p=self.root/'tiny.safetensors'
        h=json.dumps({'a':{'dtype':'F32','shape':[2],'data_offsets':[0,8]}}).encode()
        p.write_bytes(struct.pack('<Q',len(h))+h+bytes(8))
        r=bc.build(p,self.dst)
        self.assertEqual(bc.verify(self.dst,expected=r['sha256'])['ir']['format'],'SafeTensors')
    def test_crash_tail_and_changed_source(self):
        with patch.object(bc,'CHUNK',128):
            with self.assertRaises(bc.Paused):bc.build(self.src,self.dst,cancel=lambda n:n>=128)
            stage=bc.stage_path(self.dst)/'data'
            with stage.open('ab') as f:f.write(b'uncommitted')
            with self.src.open('ab') as f:f.write(b'x')
            with self.assertRaises(bc.BrainError):bc.build(self.src,self.dst)
            with self.src.open('r+b') as f:f.truncate(f.seek(0,2)-1)
            self.assertEqual(bc.build(self.src,self.dst)['status'],'CONTAINER_PASS')
    def test_corrupt_checkpoint_prefix(self):
        with patch.object(bc,'CHUNK',128):
            with self.assertRaises(bc.Paused):bc.build(self.src,self.dst,cancel=lambda n:n>=128)
            with (bc.stage_path(self.dst)/'data').open('r+b') as f:f.seek(16);f.write(b'X')
            with self.assertRaises(bc.BrainError):bc.build(self.src,self.dst)
            self.assertFalse(self.dst.exists())
    def test_exact_nonzero_bytes_and_index(self):
        raw=bytearray(fixture());raw[-304:]=bytes(x%251 for x in range(304));self.src.write_bytes(raw)
        r=bc.build(self.src,self.dst)
        with bc.BrainReader(self.dst,r['sha256']) as reader:
            self.assertEqual(reader.read('mixed_q4',37,51),raw[-304+37:-304+88])
            self.assertEqual(reader.read('mixed_f32',0,16),raw[-16:])
            with self.assertRaises(bc.BrainError):reader.read('mixed_q4',287,2)
            with self.assertRaises(bc.BrainError):reader.read('absent',0,1)
    def test_process_crash_resume(self):
        code="import os,sys;sys.path.insert(0,sys.argv[1]);import brain_container as b;b.CHUNK=128;b.build(sys.argv[2],sys.argv[3],cancel=lambda n:os._exit(73) if n>=128 else False)"
        r=subprocess.run([sys.executable,'-c',code,str(ROOT/'bce-executable-memory/BCE-FCR015'),str(self.src),str(self.dst)])
        self.assertEqual(r.returncode,73);self.assertFalse(self.dst.exists())
        self.assertTrue(bc.build(self.src,self.dst)['reused_bytes']>=128)
    def test_tamper_manifest_without_expected(self):
        bc.build(self.src,self.dst)
        with self.dst.open('r+b') as f:
            f.seek(-bc.FOOTER.size,2);_,n,_=bc.FOOTER.unpack(f.read(bc.FOOTER.size))
            f.seek(-bc.FOOTER.size-n,2);m=json.loads(f.read(n));m['ir']['tensors'][0]['file_offset']+=1
            b=bc.canonical(m);f.seek(-bc.FOOTER.size-n,2);f.write(b);f.write(bc.FOOTER.pack(bc.END,len(b),hashlib.sha256(b).digest()));f.truncate()
        with self.assertRaises(bc.BrainError):bc.verify(self.dst)
    def test_stage_link_and_busy(self):
        work=bc.stage_path(self.dst);work.mkdir()
        with bc.lock(work):
            with self.assertRaises(bc.BrainError):bc.build(self.src,self.dst)
        if hasattr(os,'symlink'):
            (work/'journal.json').symlink_to(self.src)
            with self.assertRaises(bc.BrainError):bc.build(self.src,self.dst)
    def test_safetensors_malformed(self):
        for h in [
            b'{"a":{"dtype":"F32","shape":[2],"data_offsets":[0,8]},"a":{"dtype":"F32","shape":[2],"data_offsets":[0,8]}}',
            b'{"a":{"dtype":"F32","shape":[2],"data_offsets":[1,9]}}',
            b'{"a":{"dtype":"F16","shape":[4],"data_offsets":[0,8]}}',
        ]:
            p=self.root/'bad.safetensors';p.write_bytes(struct.pack('<Q',len(h))+h+bytes(8))
            with self.assertRaises(bc.BrainError):bc.build(p,self.dst)
    def test_studio_dispatch_and_picker(self):
        from unittest.mock import Mock
        tree=ast.parse((ROOT/'bce-executable-memory/BCE-FCR015/studio.py').read_text())
        def fn(name,env):
            node=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name==name)
            exec(compile(ast.Module(body=[node],type_ignores=[]),'studio.py','exec'),env);return env[name]
        op=fn('operate',{})
        r=op('brain-build',source=self.src,target=self.dst)
        self.assertEqual(op('brain-verify',target=self.dst,expected=r['sha256'])['status'],'STRUCTURAL_CONTAINER_ONLY')
        dialog=Mock();submit=Mock();pause=Mock();dialog.askopenfilename.return_value='';f=fn('brain_choose',dict(filedialog=dialog,submit=submit,pause_brain=pause));f();submit.assert_not_called()
        dialog.askopenfilename.return_value=str(self.src);dialog.asksaveasfilename.return_value=str(self.dst);f()
        self.assertEqual(submit.call_args.args,('brain-build',));pause.clear.assert_called_once()
if __name__=='__main__':unittest.main(verbosity=2)
