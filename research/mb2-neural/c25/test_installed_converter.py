"""New explicit installed converter source/manifest boundary, no large models."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"research/mb2-neural/c25"))
import assembly
import install_core as core
import installer_cli as cli

class InstalledScope(unittest.TestCase):
    def test_explicit_scope_layout_and_manifest_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            payload=root/"candidate";payload.mkdir()
            roles=assembly.attach_arena_application(payload,ROOT,converter=True)
            roles.update(assembly.attach_arena_installer(payload))
            raw=core.make_manifest(payload,"1.0.0-test",roles)
            manifest=core.parse_manifest(raw,core.digest(raw))
            self.assertTrue(cli.center_scope(payload,manifest))
            self.assertTrue(all(not p.endswith((".gguf",".bcebrain",".db")) for p in roles))
            script="import sys;sys.path.insert(0,sys.argv[1]);import launch,arena_converter as c;p,_=c.source_product();assert str(p.__file__).endswith('studio_product.py');assert c.scope_label()=='INSTALLED_EXPERIMENTAL_HOLD_REFERENCE'"
            result=subprocess.run([sys.executable,"-I","-B","-c",script,str(payload/"app")],capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            marker=payload/"app/converter-scope.txt"
            marker.write_bytes(b"foreign")
            with self.assertRaises(ValueError):
                cli.center_scope(payload,manifest)
            with self.assertRaises(ValueError):
                core.verify_payload(payload,manifest)
    def test_runtime_filename_admission_preserves_c25_boundaries(self):
        names = ["runtime/tcl/tcl8.6/tzdata/Etc/GMT+1",
                 "runtime/tcl/tcl8.6/tzdata/GMT+0"]
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            for name in names:
                p=root/core.relpath(name);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b"fixture")
            raw=core.make_manifest(root,"1.0.0-test",{name:"runtime" for name in names})
            core.verify_payload(root,core.parse_manifest(raw,core.digest(raw)))
        for bad in ("app/GMT+1", "runtime/Lib/script (dev).tmpl", "runtime/tcl/GMT+1", "runtime/../escape", "runtime/aux.txt",
                    "runtime/CON .txt", "runtime/stream:evil", "runtime/a.",
                    "runtime/a ", "runtime/model.gguf", "runtime/x.pth", "runtime/a\\b"):
            with self.subTest(path=bad), self.assertRaises(ValueError):
                core.relpath(bad)

    def test_shortcut_process_caches_outside_immutable_payload(self):
        import windows_installer as win
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            payload=root/"payload";runtime=payload/"runtime";runtime.mkdir(parents=True)
            target=runtime/"python.exe";target.write_bytes(b"fixture")
            called=[]
            def run(args, *, cwd, env, timeout, check):
                called.append(cwd)
                for key in ("LOCALAPPDATA","APPDATA","TEMP","TMP","PSModuleAnalysisCachePath"):
                    self.assertTrue(pathlib.Path(env[key]).is_relative_to(cwd))
                    self.assertFalse(pathlib.Path(env[key]).is_relative_to(payload))
                cache=pathlib.Path(env["LOCALAPPDATA"])/"Microsoft/Windows/PowerShell"
                cache.mkdir(parents=True)
                self.assertEqual(env["BCE_TARGET"],str(target))
                self.assertEqual(env["BCE_ARGUMENTS"],"center")
                self.assertEqual(env["BCE_LINK"],str(root/"owned.lnk"))
            win.run_shortcut_process(root/"owned.lnk",target,root,root/"powershell.exe",
                                     "center","fixture script",run=run)
            self.assertEqual(list(payload.rglob("*")), [runtime,target])
            self.assertEqual(len(called),1)
            self.assertFalse(called[0].exists())

    def test_legacy_scope_not_admitted(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload=pathlib.Path(tmp)
            roles=assembly.attach_arena_application(payload,ROOT)
            self.assertNotIn("app/converter-scope.txt",roles)
            self.assertFalse(cli.center_scope(payload))

if __name__=="__main__":
    unittest.main()
