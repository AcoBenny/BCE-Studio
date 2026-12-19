"""New C25 composition/scope witnesses. All executables are inert bytes."""
import ast
import json
from pathlib import Path
import tempfile
import unittest

import assembly as a
import install_core as core
import package_inventory as inv

scope = a.scope_module()


class Assembly(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.payload = self.root/"payload"
        self.payload.mkdir()
        self.wrapper = self.root/"wrapper.exe"
        self.wrapper.write_bytes(b"fixture wrapper")
        self.paths = {"BCE-Studio.exe": "studio", "python312.dll": "python",
                      "multiarray.pyd": "numpy", "OpenBLAS.dll": "blas",
                      "vcruntime140.dll": "vcruntime", "tcl86t.dll": "tk",
                      "tk86t.dll": "tk", "NOTICE.txt": "notices"}
        for n in self.paths:
            (self.payload/n).write_bytes(n.encode())

    def inputs(self):
        a.seal_payload(self.payload)
        self.paths.update({"studio-manifest.json": "studio", scope.NAME: "studio"})
        components = {c: {"version": {"python":"3.12.10","numpy":"2.2.6"}.get(c,"fixture"),
                          "origin_sha256": core.digest(b"origin fixture"),
                          "license_sha256": core.digest(b"license fixture")} for c in inv.REQUIRED}
        files = []
        for n,c in sorted(self.paths.items()):
            size,digest = core.file_hash(self.payload/n)
            files.append(dict(path=n,component=c,bytes=size,sha256=digest,role="notice" if c=="notices" else "runtime"))
        obj = dict(schema=inv.SCHEMA,build=dict(platform="windows-x64",python="3.12.10",
                    numpy="2.2.6",pyinstaller="6.16.0"),components=components,files=files)
        return core.canonical(obj)

    def publish(self, raw):
        dest = self.root/"candidate"
        d = a.assemble(self.payload,self.wrapper,raw,core.digest(raw),core.file_hash(self.wrapper)[1],
                       "1.0","1"*40,dest)
        return dest,d

    def test_one_candidate_all_identities(self):
        raw = self.inputs()
        dest,d = self.publish(raw)
        obj,m = a.verify_candidate(dest,d)
        self.assertEqual(obj["source_commit"],"1"*40)
        self.assertEqual(obj["inventory_sha256"],core.digest(raw))
        self.assertEqual(obj["manifest_sha256"],core.digest(m))
        self.assertEqual(obj["wrapper_sha256"],core.file_hash(self.wrapper)[1])
        self.assertEqual(obj["status"],"EXPERIMENTAL_HOLD_REFERENCE")
        with self.assertRaisesRegex(ValueError,"fresh"):self.publish(raw)

    def test_tamper_each_boundary(self):
        dest,d = self.publish(self.inputs())
        for name in ("candidate.json","inventory.json","manifest.json",a.WRAPPER,
                     "payload/BCE-Studio.exe","payload/c25-scope.json"):
            with self.subTest(name=name):
                p=dest/name
                old=p.read_bytes()
                p.write_bytes(old+b"x")
                with self.assertRaises(ValueError):a.verify_candidate(dest,d)
                p.write_bytes(old)
        with self.assertRaisesRegex(ValueError,"identity"):a.verify_candidate(dest,"0"*64)

    def test_excluded_assets_and_create_only_seal(self):
        for name in ("model.gguf","c20-fixture/x.txt","C9/x.txt","archive.zip"):
            with self.subTest(name=name):
                p=self.payload/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(b"excluded")
                with self.assertRaises(ValueError):a.seal_payload(self.payload)
                p.unlink()
                if p.parent!=self.payload:p.parent.rmdir()
        self.inputs()
        with self.assertRaisesRegex(ValueError,"sealed"):a.seal_payload(self.payload)

    def test_scope_and_route_refusals(self):
        self.inputs()
        inner=json.loads((self.payload/"studio-manifest.json").read_bytes())
        self.assertTrue(scope.load(self.payload,inner))
        self.assertFalse(scope.load(self.root,{}))
        for op,kw in [("bundled-context",{"route":"C9"}),("context-adaptive",{}),
                      ("hybrid-activate",{}),("product-activate",{}),("product-registry",{}),
                      ("product-run",{"route":"C19"}),("product-run",{"route":"GPU"}),
                      ("brain-generate",{}),("replay",{})]:
            with self.subTest(op=op), self.assertRaises(ValueError):scope.check_operation(op,kw)
        scope.check_operation("product-run",{"route":"C17"})
        scope.check_operation("product-restore",{})
        scope.check_cli([]);scope.check_cli(["--c25-startup-probe","receipt"])
        with self.assertRaises(ValueError):scope.check_cli(["--c11-ui-smoke"])
        (self.payload/scope.NAME).unlink()
        with self.assertRaises(ValueError):scope.load(self.payload,inner)

    def test_recipe_inert_and_two_outputs(self):
        plan=a.recipe(self.root,self.root/"out","python")
        self.assertEqual(plan["status"],"NOT_AUTHORIZED_NOT_RUN")
        self.assertIn("--onedir",plan["studio"])
        self.assertIn("--onefile",plan["wrapper"])
        self.assertIn("c25_scope",plan["wrapper"])
        self.assertFalse((self.root/"out").exists())

    def test_source_wiring_before_side_effects(self):
        engine=Path(__file__).resolve().parents[2]/"bce-executable-memory/BCE-FCR015"
        studio=(engine/"studio.py") if engine.is_dir() else Path(__file__).with_name("studio.py")
        txt=studio.read_text();ast.parse(txt)
        self.assertLess(txt.index("if C25_SCOPE:c25_scope.check_operation"),txt.index("import studio_product as sp"))
        self.assertIn("if C25_SCOPE:c25_scope.check_cli",txt)
        self.assertIn("tabs.hide(tab)",txt)
        wrapper=Path(__file__).with_name("windows_installer.py").read_text();ast.parse(wrapper)
        self.assertIn("assembly.verify_candidate(args.directory, args.candidate_sha)",wrapper)
        self.assertIn('Path(sys.executable), obj["wrapper_sha256"]',wrapper)


if __name__=="__main__":unittest.main(verbosity=2)
