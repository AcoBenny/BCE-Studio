"""Focused source/host-neutral AR09c.1 gates; no Windows/GUI certification."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import install_core as core
from lifecycle import Lifecycle
import installer_cli as cli
import arena_installer_entry as entry


class VisualLifecycle(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.ws = self.base/"workspace"
        self.ws.mkdir()
        (self.ws/"owner.txt").write_text("keep")
        self.root = self.base/"root"
        self.app = Lifecycle(self.root,self.ws)
        self.app.initialize()
        self.src = self.base/"source"
        self.src.mkdir()
        (self.src/"runtime.exe").write_bytes(b"fixture")
        self.raw = core.make_manifest(self.src,"1.0",{"runtime.exe":"runtime"})
        self.digest = core.digest(self.raw)

    def test_actual_copy_phases_and_verified_activation(self):
        events=[]
        self.app.install(self.src,self.raw,self.digest,lambda p: True,
                         report=lambda k,v:events.append((k,v)))
        self.assertIn(("copy",(0,7)),events)
        self.assertIn(("copy",(7,7)),events)
        self.assertEqual(events[-1],("progress","Verifying staged version and testing Native startup"))
        self.assertEqual(core.active(self.root),{"version":"1.0","manifest_sha256":self.digest})
        self.assertEqual((self.ws/"owner.txt").read_text(),"keep")

    def test_cancel_before_activation_preserves_owner(self):
        with self.assertRaisesRegex(ValueError,"cancelled"):
            self.app.install(self.src,self.raw,self.digest,lambda p: self.fail("activation"),
                             cancelled=lambda: True)
        self.assertIsNone(core.active(self.root))
        self.assertEqual((self.ws/"owner.txt").read_text(),"keep")

    def test_tamper_no_activation(self):
        (self.src/"runtime.exe").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.app.install(self.src,self.raw,self.digest,lambda p: self.fail("activation"))
        self.assertIsNone(core.active(self.root))

    def test_recover_same_version_no_copy(self):
        self.app.install(self.src,self.raw,self.digest,lambda p: True)
        events=[]
        self.app.install(self.src,self.raw,self.digest,lambda p: True,
                         report=lambda k,v:events.append((k,v)))
        self.assertIn(("progress","Verifying existing version"),events)
        self.assertFalse(any(k=="copy" for k,v in events))

    def test_failed_readiness_no_active(self):
        with self.assertRaisesRegex(ValueError,"launch check"):
            self.app.install(self.src,self.raw,self.digest,lambda p: False)
        self.assertIsNone(core.active(self.root))

    def center_fixture(self, output, exit_code):
        payload=self.base/"payload"; (payload/"runtime").mkdir(parents=True);(payload/"app").mkdir()
        (payload/"runtime/python.exe").touch();(payload/"app/start_center.py").touch()
        proc=Mock();proc.stdout=io.StringIO(output);proc.poll.return_value=exit_code;proc.returncode=exit_code
        events=[]
        with patch.object(cli,"center_scope",return_value=True),patch.object(cli.subprocess,"Popen",return_value=proc) as popen:
            result=cli._center(payload,"runtime/python.exe","app/launch.py",self.ws,report=lambda k,v:events.append((k,v)),auto_start=True)
            self.assertIn("--auto-start",popen.call_args.args[0])
        return result,events

    def test_center_mapped_signal(self):
        ok,events=self.center_fixture("BCE START CENTER READY\n",0)
        self.assertTrue(ok)
        self.assertTrue(any(k=="mapped" for k,v in events))

    def test_center_exit_without_mapping_is_failure(self):
        ok,events=self.center_fixture("unrelated line\n",0)
        self.assertFalse(ok)
        self.assertFalse(any(k=="mapped" for k,v in events))

    def test_center_nonzero_is_failure_even_if_mapped(self):
        ok,_=self.center_fixture("BCE START CENTER READY\n",1)
        self.assertFalse(ok)

    def test_guided_pins_pass_to_ui_no_mutation(self):
        # Source runtime simulates a frozen bundle location only; Windows DLL
        # reset is mocked, and actual UI is deliberately not run.
        folder=self.base/"bundle";folder.mkdir()
        (folder/"bce-launch.json").write_text(json.dumps({"version":"1.0","digest":self.digest}))
        with patch.object(entry,"native"),patch.object(entry,"known_folder",return_value=self.base),              patch.object(sys,"frozen",True,create=True),patch.object(sys,"executable",str(folder/"BCE Studio.exe")),              patch.object(entry.ctypes,"windll",create=True) as dll,patch.object(entry.installer_ui,"run_guided",return_value=0) as gui:
            dll.kernel32.SetDllDirectoryW.return_value=True
            self.assertEqual(entry.main([]),0)
            self.assertTrue(gui.call_args.kwargs["verify_archive"])
            self.assertEqual(gui.call_args.kwargs["actions"],("setup","center","recover","verify","uninstall"))
            self.assertFalse((self.base/"BCE-Studio-Arena-Workspace").exists())

if __name__=="__main__":
    unittest.main()
