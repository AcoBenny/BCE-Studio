"""Focused C21 UX4 restart qualification; synthetic fixture, no real model."""
import os, subprocess, sys, unittest
from unittest.mock import patch
from test_product_execution import ProductExecution, ViewState, sp, bc

class RestartRecovery(unittest.TestCase):
    setUp=ProductExecution.setUp
    def pause_in_child(self):
        env=dict(os.environ,PYTHONPATH=os.pathsep.join(sys.path))
        code="""import sys, studio_product as sp, brain_container as bc
from pathlib import Path
p=sp.Profile(Path(sys.argv[1]),'default')
bc.CHUNK=1024
try:sp.convert(p,sys.argv[2],sys.argv[3],sp.rights.FIXTURE_SOURCE,progress=lambda n,total:n>=1024)
except bc.Paused:sys.exit(0)
sys.exit(1)
"""
        subprocess.run([sys.executable,'-c',code,str(self.p.root),str(self.src),str(self.brain)],check=True,env=env,timeout=60)
        self.assertFalse(self.brain.exists())
        return bc.stage_path(self.brain)
    def fresh_state(self):
        p=sp.Profile(self.p.root,'default')
        s=ViewState();s.select(self.src);s.accept(s.begin('inspect'),sp.inspect(p,self.src))
        return p,s
    def test_restart_explicit_resume(self):
        work=self.pause_in_child();p,s=self.fresh_state()
        self.assertTrue(s.select_recovery(self.brain));self.assertEqual(s.primary[0],'resume')
        t=s.begin('convert');b=sp.convert(p,self.src,self.brain,s.result['sha256'],expected_profile=s.result['receipt']['profile_digest'],expected_rights=s.result['rights_grant_id'],resume_only=True)
        self.assertGreaterEqual(b['reused_bytes'],1024);self.assertEqual(b['custody']['copy_write_bytes'],self.src.stat().st_size-b['reused_bytes'])
        self.assertTrue(s.accept(t,b));self.assertEqual(s.phase,'PUBLISHED')
        self.assertEqual(sp.digest(self.src),sp.rights.FIXTURE_SOURCE)
    def test_resume_refuses_missing_wrong_and_corrupt(self):
        work=self.pause_in_child();p,s=self.fresh_state()
        journal=work/'journal.json';data=work/'data';original=journal.read_bytes()
        absent=self.root/'absent.bcebrain'
        with self.assertRaisesRegex(ValueError,'checkpoint missing'):sp.convert(p,self.src,absent,s.result['sha256'],resume_only=True)
        self.assertFalse(bc.stage_path(absent).exists())
        other=self.root/'other.bcebrain';bc.stage_path(other).mkdir()
        (bc.stage_path(other)/'journal.json').write_bytes(original)
        (bc.stage_path(other)/'data').write_bytes(data.read_bytes())
        with self.assertRaisesRegex(ValueError,'checkpoint source or ticket'):sp.convert(p,self.src,other,s.result['sha256'],resume_only=True)
        with data.open('r+b') as f:f.seek(8);v=f.read(1);f.seek(8);f.write(bytes([v[0]^1]))
        corrupted=data.read_bytes()
        with self.assertRaisesRegex(ValueError,'checkpoint corruption'):sp.convert(p,self.src,self.brain,s.result['sha256'],resume_only=True)
        self.assertEqual(journal.read_bytes(),original);self.assertEqual(data.read_bytes(),corrupted);self.assertFalse(self.brain.exists())
    def test_published_reconciliation_no_copy(self):
        # Terminate the prior process after create-only publication but before cleanup.
        env=dict(os.environ,PYTHONPATH=os.pathsep.join(sys.path))
        code="""import os,sys,studio_product as sp,brain_container as bc
from pathlib import Path
p=sp.Profile(Path(sys.argv[1]),'default')
original=bc.build
def crash(phase,done):
    if phase=='published':os._exit(0)
def build(*a,**kw):return original(*a,**kw,observer=crash)
bc.build=build
sp.convert(p,sys.argv[2],sys.argv[3],sp.rights.FIXTURE_SOURCE)
sys.exit(1)
"""
        subprocess.run([sys.executable,'-c',code,str(self.p.root),str(self.src),str(self.brain)],check=True,env=env,timeout=60)
        self.assertTrue((bc.stage_path(self.brain)/'data').exists())
        h=sp.digest(self.brain);p,s=self.fresh_state()
        self.assertTrue(s.select_recovery(self.brain,True));t=s.begin('recover')
        before=self.brain.read_bytes()
        v=sp.recover(p,self.src,self.brain,s.result['sha256'],expected_profile=s.result['receipt']['profile_digest'],expected_rights=s.result['rights_grant_id'])
        self.assertEqual(v['sha256'],h);self.assertTrue(s.accept(t,v));self.assertEqual(s.phase,'PUBLISHED')
        self.assertEqual(self.brain.read_bytes(),before)
        self.assertEqual(v['custody']['copy_write_bytes'],0)
        p.configure(budget_mib=8)
        with self.assertRaisesRegex(ValueError,'profile changed'):sp.recover(p,self.src,self.brain,sp.rights.FIXTURE_SOURCE,expected_profile=v['receipt']['profile_digest'])
    def test_restart_native_picker(self):
        if os.environ.get('BCE_NATIVE_TK')!='1':self.skipTest('native Tk only')
        import tkinter as tk
        from tkinter import ttk
        from studio_workflow import BeginnerStudio
        work=self.pause_in_child();root=tk.Tk();self.addCleanup(root.destroy)
        root.geometry('1024x768');nav=ttk.Notebook(root);nav.pack(fill='both',expand=True)
        pages=[ttk.Frame(nav) for _ in range(4)]
        for page in pages:nav.add(page,text='Page')
        def submit(op,**kw):
            callback=kw.pop('observe');kw.pop('current');kw.pop('event');kw.pop('profile')
            callback(sp.dispatch(op[8:],self.p,**kw));app.render()
        app=BeginnerStudio(root,nav,*pages,submit=submit,is_busy=lambda:False,profile_root=self.p.root)
        _,app.state=self.fresh_state();app.render();root.update()
        def button(parent,label):
            return next(w for row in parent.winfo_children() for w in row.winfo_children() if isinstance(w,ttk.Button) and w.cget('text')==label)
        pick=button(app.controls,'Recuperează checkpoint');self.assertTrue(pick.winfo_ismapped())
        with patch.object(app.dialog,'askdirectory',return_value=str(work)):pick.invoke()
        self.assertEqual(app.state.phase,'RECOVERY_SELECTED');root.update()
        resume=button(app.actions,'Reia conversia salvată');self.assertTrue(resume.winfo_ismapped())
        resume.invoke();root.update();self.assertEqual(app.state.phase,'PUBLISHED')
        app.close()

if __name__=='__main__':
    import unittest
    unittest.main()
