"""Targeted AR03 Linux/Windows-source controls; no real models or Rust build."""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
import sys
import shutil
import subprocess as sp_process

import launch
import arena_workspace
import arena_converter as ac
import second_brain as sb

core=launch.core

@contextlib.contextmanager
def symbolic(workspace):
    root,Store,_=launch.verified_sources()
    with arena_workspace.session(workspace, protected=(launch.REPO,root)) as data:
        with Store(data,None) as store:
            yield sb.OwnedArena(store,data,arena_workspace.OWNER)

class AR03(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.a=self.root/"a";self.a.mkdir()
        self.b=self.root/"b";self.b.mkdir()
        self.pack={"source":"AR03 synthetic fixture","facts":[["edge","alpha","beta"]],"rules":[]}

    def test_c25_reference_payload_carries_contract(self):
        import assembly
        payload=self.root/"payload";payload.mkdir()
        roles=assembly.attach_arena_application(payload,launch.REPO,native=False)
        self.assertEqual(roles["app/second_brain.py"],"launcher")
        (payload/"installer").mkdir()
        shutil.copyfile(launch.REPO/"research/mb2-neural/c25/install_core.py",payload/"installer/install_core.py")
        roles["installer/install_core.py"]="launcher"
        manifest=core.make_manifest(payload,"0.0.22-ar03",roles)
        self.assertTrue(core.sha(core.digest(manifest)))
        result=sp_process.run([sys.executable,"-I","-B",str(payload/"app/launch.py"),"--selftest","--engine","reference"],capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("Python reference",result.stdout)

    def test_owner_scoped_approval_and_revision_restore_reopen(self):
        with symbolic(self.a) as a, symbolic(self.b) as b:
            old=a.state()["second_brain"]; other=b.state()["second_brain"]
            self.assertNotEqual(old["owner_id"],other["owner_id"])
            with self.assertRaises(ValueError):sb.require_current(other,old)
            pa=a.preview(self.pack);pb=b.preview(self.pack)
            self.assertNotEqual(pa["digest"],pb["digest"])
            before=b.state()["revision"]
            with self.assertRaises(ValueError):b.commit(self.pack,pa["digest"])
            self.assertEqual(b.state()["revision"],before)
            rid=a.commit(self.pack,pa["digest"])
            with self.assertRaises(ValueError):a.commit(self.pack,pa["digest"])
            with self.assertRaises(ValueError):sb.require_current(old,a.state()["second_brain"])
            row=a.state()["cells"][0]
            a.revoke(row["id"],rid)
            self.assertEqual(a.state()["active"],0)
            p=a.restore_preview(rid);a.restore(rid,p["digest"])
            restored=a.state()["second_brain"]
            self.assertEqual(a.state()["active"],1)
            self.assertNotEqual(restored["revision"],rid)
            self.assertEqual(b.state()["active"],0)
        with symbolic(self.a) as reopened:
            sb.require_current(restored,reopened.state()["second_brain"])
            self.assertEqual(reopened.state()["active"],1)

    def test_namespace_nesting_and_external_target_refusal(self):
        with symbolic(self.a):
            managed=self.a/"arena-v1"
            with self.assertRaises(ValueError):
                with arena_workspace.session(managed):pass
            self.assertFalse((managed/"arena-v1").exists())
            source=self.root/"source.gguf";source.write_bytes(b"fixture")
            with self.assertRaises(ValueError):
                ac.selected_target(self.b,source,managed/"foreign.bcebrain")
            self.assertFalse((managed/"foreign.bcebrain").exists())

    def test_owner_marker_replacement_refused(self):
        with symbolic(self.a) as a:
            marker=self.a/"arena-v1/.arena-owner"
            original=marker.read_bytes()
            # Preserve the original inode; replace by a distinct ordinary file.
            tmp=self.root/"owner-copy";tmp.write_bytes(original)
            marker.rename(self.root/"owner-original")
            tmp.rename(marker)
            try:
                with self.assertRaises(ValueError):a.state()
                with self.assertRaises(ValueError):a.preview(self.pack)
            finally:
                marker.unlink();(self.root/"owner-original").rename(marker)

    def test_preview_kind_one_use_and_reopen(self):
        with symbolic(self.a) as a:
            p=a.preview(self.pack)
            with self.assertRaises(ValueError):a.restore("a"*64,p["digest"])
            p=a.preview(self.pack)
            token=p["digest"]
        with symbolic(self.a) as a:
            with self.assertRaises(ValueError):a.commit(self.pack,token)
            self.assertEqual(a.state()["active"],0)

    def test_registry_readonly_scope_rollback_invalidate(self):
        # Actual C19 schema, validator and mutators; synthetic registry versions
        # deliberately do not represent real-model activation or neural truth.
        root=launch.REPO/"research/bce-executable-memory/BCE-FCR015"
        sys.path.insert(0,str(root))
        import hybrid_engine as he
        import registry_validation as rv
        import studio_product as sp
        from conversion_contracts import key
        source=self.root/"dummy.bcebrain";source.write_bytes(b"not a model")
        A,B="a"*64,"b"*64
        with ac.session(self.a,"hybrid","alpha",True,4,sp,source,A) as p:
            owner=sb.profile_owner("hybrid",p)
            self.assertEqual(sb.registry_view(owner,p,A,he,rv)["status"],"ACTIVATION_REQUIRED")
            self.assertFalse(p.db.exists())
            with p.registry() as reg:
                with reg.tx():
                    ids=[]
                    for digest in (A,B):
                        rid=reg.db.execute("INSERT INTO c19_version(kind,source,stamp,program,program_sha,valid) VALUES('text',?,?,NULL,NULL,1)",(digest,reg.stamp)).lastrowid
                        reg.db.execute("INSERT OR REPLACE INTO c19_head VALUES('text',?)",(rid,))
                        reg.log(rid,"ACTIVATE");ids.append(rid)
                first,foreign=ids
                reg.rollback("text",first)
            before=core.file_hash(p.db)
            view=sb.registry_view(owner,p,A,he,rv)
            self.assertEqual(core.file_hash(p.db),before)
            self.assertEqual([r["id"] for r in view["revisions"]],[first])
            self.assertEqual(view["heads"][0]["revision"],first)
            handle=view["second_brain"]
            self.assertNotIn(B,json.dumps(view))
            # The public Adapter must deny cross-source mutation before writer use.
            fake=SimpleNamespace(load=lambda *args:{"status":"LOADED_EXPERIMENTAL","sha256":A,"source_sha256":"c"*64,"plan_id":"d"*64},key=key)
            adapter=ac.Adapter("hybrid",fake,p,source,A,lambda x:x)
            with self.assertRaises(ValueError):adapter.call("invalidate",{"revision":foreign,"confirm":True})
            self.assertEqual(core.file_hash(p.db),before)
            with p.registry() as reg:reg.rollback("text",foreign)
            self.assertIsNone(sb.registry_view(owner,p,A,he,rv)["second_brain"])
            with p.registry() as reg:reg.rollback("text",first)
            newer=sb.registry_view(owner,p,A,he,rv)["second_brain"]
            with self.assertRaises(ValueError):sb.require_current(handle,newer)
            with p.registry() as reg:reg.invalidate("text",first)
            self.assertIsNone(sb.registry_view(owner,p,A,he,rv)["second_brain"])

    def test_actual_committed_brain_receipt_and_c19_admission(self):
        root=launch.REPO/"research/bce-executable-memory/BCE-FCR015"
        sys.path.insert(0,str(root))
        import studio_product as sp
        from operation_report import redact
        fixture=launch.REPO/"research/mb2-neural/c15/tiny-mixed.bcebrain"
        expected="233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911"
        for mode in ("c17","hybrid"):
            with ac.session(self.a,mode,"alpha",True,1,sp,fixture,expected) as profile:
                adapter=ac.Adapter(mode,sp,profile,fixture,expected,redact)
                state=adapter.state()
                self.assertEqual(state["second_brain"]["brain"]["revision"],expected)
                self.assertEqual(state["second_brain"]["status"],"LAST_AUTHENTICATED_LOAD_NOT_LIVE_LEASE")
                self.assertFalse(profile.db.exists())
                if mode=="hybrid":
                    self.assertEqual(adapter.call("registry",{})["status"],"ACTIVATION_REQUIRED")
                    adapter.call("activate",{"confirm":True})
                    active=adapter.call("registry",{})
                    self.assertEqual(active["status"],"ACTIVE_EXPERIMENTAL")
                    revision=active["heads"][0]["revision"]
                    adapter.call("invalidate",{"revision":revision,"confirm":True})
                    self.assertIsNone(adapter.call("registry",{})["second_brain"])

    def test_profile_isolation_and_loaded_receipt(self):
        root=launch.REPO/"research/bce-executable-memory/BCE-FCR015"
        sys.path.insert(0,str(root))
        import studio_product as sp
        source=self.root/"dummy.bcebrain";source.write_bytes(b"not a model")
        expected="a"*64
        with ac.session(self.a,"c17","alpha",True,4,sp,source,expected) as one:
            c17=sb.profile_owner("c17",one)
            config=sp.key(one.config())
            validated={"status":"LOADED_EXPERIMENTAL","sha256":expected,"source_sha256":"b"*64,"plan_id":"c"*64}
            receipt=sb.brain_receipt(c17,one,sp,validated,expected,config)
            self.assertEqual(receipt["brain"]["revision"],expected)
            self.assertEqual(receipt["profile"]["namespace"],"c17-profile")
            with self.assertRaises(ValueError):sb.brain_receipt(c17,one,sp,validated,"d"*64,config)
            with self.assertRaises(ValueError):sb.brain_receipt(c17,one,sp,validated,expected,"e"*64)
            with ac.session(self.a,"hybrid","alpha",True,4,sp,source,expected) as two:
                hybrid=sb.profile_owner("hybrid",two)
                self.assertNotEqual(c17.id,hybrid.id)
                with self.assertRaises(ValueError):sb.require_current(receipt["profile"],hybrid.ref(config,"profile-config",config))
                self.assertFalse(one.db.exists());self.assertFalse(two.db.exists())

if __name__=="__main__":unittest.main(verbosity=2)
