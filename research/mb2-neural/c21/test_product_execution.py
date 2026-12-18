"""C21 B2–B5/B8/UX4 internal tests on deterministic synthetic weights only."""
import os, sys, tempfile, unittest, shutil
from pathlib import Path
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'bce-executable-memory/BCE-FCR015'),str(HERE.parent/'c15'),str(HERE.parent/'c13')]
import test_decoder as td
import studio_product as sp, brain_container as bc, llama_decoder as ld, adaptive_decoder as ad
from studio_view_state import ViewState

class FileIdentity(unittest.TestCase):
    def test_exact_handle_identity_and_replacement(self):
        import gguf_inspector as gg
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/'config.json';other=root/'other.json'
            path.write_bytes(b'abc');other.write_bytes(b'abc')
            with path.open('rb') as raw:
                left=gg._fingerprint(path.lstat());right=gg._fingerprint(os.fstat(raw.fileno()))
                print('path/fd Python-stat field equality', [a==b for a,b in zip(left,right)])
            self.assertNotEqual(gg._path_identity(path),gg._path_identity(other))
            with bc.opened(path) as f:
                identity=gg._file_identity(f)
                self.assertEqual(identity,gg._path_identity(path));self.assertEqual(gg._file_links(f),1)
                path.rename(root/'old.json');other.rename(path)
                with self.assertRaises(ValueError):bc.stable(path,f,identity)
            link=root/'linked.json';os.link(path,link)
            with bc.opened(path) as f:
                self.assertEqual(gg._file_links(f),2);self.assertEqual(gg._file_identity(f),gg._path_identity(link))
    def test_write_guard_and_create_only_link(self):
        import gguf_inspector as gg
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);a=root/'a';b=root/'b';a.write_bytes(b'old')
            with bc.opened(a,'r+b') as out:
                out.seek(0);out.write(b'new');bc.sync(out)
                before=gg._file_identity(out);bc.same_file(a,out)
                bc.publish_link(a,b);after=gg._file_identity(out)
                self.assertEqual(before[:4],after[:4]);self.assertEqual(gg._file_links(out),2)
                bc.same_file(b,out);a.unlink()
            self.assertEqual(b.read_bytes(),b'new')
            self.assertFalse(a.exists())

class ProductExecution(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        # Windows runner TEMP can be an alias (short name or redirected path).
        # Explicitly choose its resolved test directory before giving it to the
        # product. Keep the product's no-linked-destination guard unchanged.
        self.root=Path(t.name).resolve(strict=True)
        self.assertEqual(self.root,self.root.resolve(strict=True))
        self.src=self.root/'fixture.gguf';self.brain=self.root/'fixture.bcebrain'
        self.p=sp.Profile(self.root/'profiles','default');self.p.create()
        self.weights=td.fixture_model(self.src,True)
        self.assertEqual(sp.digest(self.src),sp.rights.FIXTURE_SOURCE)
        sp.confirm_rights(self.p,self.src,sp.rights.FIXTURE_SOURCE,sp.rights.CATALOG[sp.rights.FIXTURE_SOURCE]['evidence_digest'],sp.rights.ATTESTATION)
    def prepare(self):
        b=sp.prepare(self.p,self.src,self.brain);self.h=b['sha256']
        self.src.unlink()
        self.loaded=sp.load(self.p,self.brain,self.h)
        return self.loaded
    def test_differential_prefix_and_two_requests(self):
        self.prepare()
        self.assertFalse(self.src.exists());seen=[]
        for prompt,ids in [('ab',[1,8]),('ab a',[1,8,6])]:
            expected=td.ref_logits(self.weights,ids)
            with ld.Decoder(self.brain,self.h) as d, ad.AdaptiveDecoder(self.brain,self.h,prompt=prompt,limit=3) as a:
                for decoder in (d,a):
                    self.assertEqual(decoder.tokenizer.encode(prompt),ids)
                    got=np.stack([decoder.step(i) for i in ids])
                    err=float(np.max(abs(got-expected)))
                    print('synthetic differential',prompt,type(decoder).__name__,err)
                    self.assertLess(err,2e-5)
                    np.testing.assert_array_equal(np.argsort(-got,axis=1)[:,:3],np.argsort(-expected,axis=1)[:,:3])
                self.assertEqual(a.position,len(ids))
            self.assertIsNone(a.k);self.assertIsNone(a.v)
            out=sp.run(self.p,self.brain,self.h,prompt,3,expected_profile=self.loaded['receipt']['profile_digest'])
            ref_ids=ids[:];selected=[]
            for _ in range(3):
                tok=int(np.argmax(td.ref_logits(self.weights,ref_ids)[-1]));selected.append(tok)
                if tok in (0,1,2):break
                ref_ids.append(tok)
            self.assertEqual(out['result']['selected_ids'],selected)
            rc=out['receipt'];seen.append(rc)
            self.assertEqual(rc['evaluated_count'],len(ids)+len(selected)-1)
        self.assertNotEqual(seen[0]['operation_id'],seen[1]['operation_id'])
        self.assertEqual(seen[0]['brain_sha256'],seen[1]['brain_sha256'])
    def test_profile_and_tamper_refusal(self):
        self.prepare();pr=self.loaded['receipt']['profile_digest']
        self.p.configure(budget_mib=8)
        with self.assertRaisesRegex(ValueError,'profile changed since load'):
            sp.run(self.p,self.brain,self.h,'ab',3,expected_profile=pr)
        p2=sp.Profile(self.p.root,'other');p2.create()
        with self.assertRaisesRegex(ValueError,'report belongs'):
            sp.save_report(p2,self.root/'wrong.json',self.loaded)
        self.assertFalse((self.root/'wrong.json').exists())
        with self.assertRaisesRegex(ValueError,'report belongs'):
            sp.save_report(self.p,self.root/'stale.json',self.loaded)
        with self.brain.open('r+b') as f:f.seek(40);b=f.read(1);f.seek(40);f.write(bytes([b[0]^1]))
        with self.assertRaises(ValueError):sp.run(self.p,self.brain,self.h,'ab',3)
    def test_pause_resume_cancel_and_redaction(self):
        with patch.object(bc,'CHUNK',1024):
            with self.assertRaises(bc.Paused) as raised:
                sp.convert(self.p,self.src,self.brain,sp.rights.FIXTURE_SOURCE,progress=lambda n,total:n>=1024)
            self.assertEqual(raised.exception.receipt['status'],'PAUSED');self.assertFalse(self.brain.exists())
            b=sp.convert(self.p,self.src,self.brain,sp.rights.FIXTURE_SOURCE)
        self.assertGreater(b['reused_bytes'],0);self.h=b['sha256'];self.src.unlink()
        v=sp.load(self.p,self.brain,self.h)
        out=sp.run(self.p,self.brain,self.h,'ab',3,cancel=lambda:True,expected_profile=v['receipt']['profile_digest'])
        self.assertEqual(out['status'],'CANCELLED');self.assertEqual(out['receipt']['evaluated_count'],0)
        normal=sp.run(self.p,self.brain,self.h,'ab',3)
        dest=self.root/'report.json';sp.save_report(self.p,dest,normal)
        raw=dest.read_text()
        for value in ('local_prompt_digest','profile_local','generated_ids','selected_ids','"text"',str(self.root)):self.assertNotIn(value,raw)
    def test_view_state_actual_load_and_stale_cancel(self):
        v=self.prepare();s=ViewState();s.select_brain(self.brain,self.h);t=s.begin('load');self.assertTrue(s.accept(t,v))
        self.assertEqual(s.primary[0],'run')
        t=s.begin('run');self.assertIsNotNone(t);self.assertIsNone(s.begin('run'))
        self.assertTrue(s.advance(t,'TOKEN',{'piece':'x','index':1}));self.assertTrue(s.stop())
        self.assertFalse(s.advance(t,'TOKEN',{'piece':'y','index':2}))
        out=sp.run(self.p,self.brain,self.h,'ab',3,cancel=lambda:True)
        self.assertTrue(s.accept(t,out));self.assertEqual(s.phase,'LOADED');self.assertEqual(s.preview,'')
        self.assertFalse(s.accept(t,out))
        t=s.begin('run');s.select_brain(self.brain,self.h)
        self.assertFalse(s.accept(t,out));self.assertEqual(s.phase,'BRAIN_SELECTED')
    def test_progress_order_and_pause_receipt(self):
        s=ViewState();s.select(self.src);t=s.begin('inspect');s.accept(t,sp.inspect(self.p,self.src))
        self.assertEqual(s.phase,'READY');t=s.begin('convert')
        self.assertTrue(s.advance(t,'PROGRESS',{'done':10,'total':100}));self.assertFalse(s.advance(t,'PROGRESS',{'done':9,'total':100}))
        self.assertTrue(s.stop());self.assertEqual(s.phase,'STOPPING')
        self.assertTrue(s.accept(t,{'receipt':{'status':'PAUSED'}}));self.assertEqual(s.phase,'PAUSED')
        self.assertEqual(s.primary[0],'resume');self.assertIsNotNone(s.begin('convert'))
    def test_library_restart_relocate_tamper_forget(self):
        self.prepare()
        self.assertEqual(sp.library(self.p),[])
        sp.remember_brain(self.p,self.brain,self.h)
        fresh=sp.Profile(self.p.root,'default');self.assertEqual(sp.library(fresh)[0]['sha256'],self.h)
        self.assertEqual(sp.load(fresh,self.brain,self.h)['status'],'LOADED_EXPERIMENTAL')
        other=sp.Profile(self.p.root,'other');other.create();self.assertEqual(sp.library(other),[])
        moved=self.root/'relocated.bcebrain';self.brain.rename(moved)
        with self.assertRaises((ValueError,OSError)):sp.load(fresh,self.brain,self.h)
        # A copy with altered bytes cannot replace the registered trusted reference.
        bad=self.root/'bad.bcebrain';shutil.copyfile(moved,bad)
        with bad.open('r+b') as f:f.seek(40);b=f.read(1);f.seek(40);f.write(bytes([b[0]^1]))
        with self.assertRaises(ValueError):sp.remember_brain(fresh,bad,self.h)
        self.assertEqual(sp.library(fresh)[0]['path'],str(self.brain))
        sp.remember_brain(fresh,moved,self.h)
        self.assertEqual(sp.library(fresh)[0]['path'],str(moved))
        sp.forget_brain(fresh,self.h);self.assertEqual(sp.library(fresh),[])
        self.assertTrue(moved.exists())
    @unittest.skipUnless(os.environ.get('BCE_NATIVE_TK')=='1','native GUI host not selected')
    def test_native_beginner_widgets(self):
        import tkinter as tk
        from tkinter import ttk
        from studio_workflow import BeginnerStudio
        root=tk.Tk();self.addCleanup(root.destroy)
        root.geometry('1024x768');nav=ttk.Notebook(root);nav.pack(fill='both',expand=True)
        pages=[ttk.Frame(nav) for _ in range(4)]
        for page in pages:nav.add(page,text='Page')
        app=BeginnerStudio(root,nav,*pages,submit=lambda *a,**kw:None,is_busy=lambda:False,profile_root=self.p.root)
        v=self.prepare();app.state.select_brain(self.brain,self.h);t=app.state.begin('load');app.state.accept(t,v)
        app.render();root.update()
        self.assertTrue(app.run_panel.winfo_ismapped())
        self.assertEqual(app.state.primary[0],'run')
        t=app.state.begin('run');app.state.advance(t,'TOKEN',{'piece':'a','index':1});app.render();root.update()
        self.assertEqual(app.answer.get(),'a');self.assertTrue(app.state.stop());app.render();root.update()
        app.close()
if __name__=='__main__':unittest.main(verbosity=2)
