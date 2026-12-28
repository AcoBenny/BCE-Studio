"""G04 scoped positive, negative and adversarial custody tests."""
import copy
import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import exact_cell as c
from bounded_registry import Registry, RegistryError, DB, LOCK, PAGE, wire

def h(x):
    return hashlib.sha256(x.encode("ascii")).hexdigest()

OWNER=h("owner")
SNAP=h("snapshot")
BAD=(RegistryError,c.ContractError,sqlite3.Error)

def definition(tag="default"):
    return {"schema":c.SCHEMA,"scope":c.SCOPE,"kind":"PURE","domain":"I64_CHECKED_V1",
            "op":"i64.add","device":"CPU","revision_sha256":h(tag),
            "code_sha256":h("code"),"abi_sha256":h("abi"),"runtime_sha256":h("runtime"),
            "policy_sha256":h("policy"),"inputs":[{"type":"I64","shape":[]}]*2,
            "output":{"type":"I64","shape":[]},"parameters":{}}

def request(reg,d,deps=(),a=2,b=3,*,owner=None,snapshot=None):
    vals=[{"type":"I64","value":a},{"type":"I64","value":b}]
    inv={"schema":c.CALL_SCHEMA,"scope":c.SCOPE,"definition_sha256":c.definition_id(d),
         "owner_sha256":owner or OWNER,"snapshot_sha256":snapshot or reg.snapshot(),
         "inputs":[{"type":v["type"],"value_sha256":c.value_id(v)} for v in vals],
         "dependencies":sorted(deps,key=lambda p:(p["kind"],p["id_sha256"])),
         "effects":[],"opaque_binding":None}
    current={"schema":c.CONTEXT_SCHEMA,"scope":c.SCOPE,
             **{k:inv[k] for k in ("definition_sha256","owner_sha256","snapshot_sha256","dependencies","effects")}}
    return d,inv,vals,c.reference_evaluate(d,inv,vals,current=current)

def publish(reg,label,d,deps=(),a=2,b=3):
    key=h(label)
    reg.publish(key,*request(reg,d,deps,a,b))
    return key

def offline_edit(root,sql,args=()):
    db=sqlite3.connect(Path(root)/DB)
    try:
        with db:
            db.execute(sql,args)
    finally:
        db.close()

class CrashRegistry(Registry):
    armed=False
    def _budget(self):
        state=super()._budget()
        if self.armed:
            os._exit(73)
        return state

class FailRegistry(Registry):
    armed=False
    def _budget(self):
        state=super()._budget()
        if self.armed:
            self.failure_state=state
            raise RegistryError("INJECTED_BEFORE_COMMIT")
        return state

class Base(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.r=Registry(self.root,OWNER,initial_snapshot=SNAP)
        self.d=definition()
        self.r.register_definition(self.d)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.close)

    def close(self):
        self.r.close()

    def reopen(self,**kw):
        self.close()
        self.r=Registry(self.root,OWNER,**kw)
        return self.r

    def source(self,name,kind="VALUE",obs="observation"):
        key=h(name)
        self.r.set_source(kind,key,h(obs))
        return self.r.dependency(kind,key)

    def miss(self,key):
        with self.assertRaises(BAD):
            self.r.read(key)

class Positive(Base):
    def test_exact_atomic_publish_read_and_reopen(self):
        dep=self.source("source")
        key=publish(self.r,"cell",self.d,[dep],4,9)
        self.assertEqual(self.r.read(key)["value"],{"type":"I64","value":13})
        old=self.r.dependency("VALUE",key)
        self.reopen()
        self.assertEqual(self.r.read(key)["value"]["value"],13)
        self.assertEqual(self.r.dependency("VALUE",key),old)
        self.assertEqual(self.r.storage_state()["records"],6)

    def test_two_independent_definitions_and_sources(self):
        d2=definition("second")
        self.r.register_definition(d2)
        a,b=self.source("a"),self.source("b")
        ka=publish(self.r,"ka",self.d,[a])
        kb=publish(self.r,"kb",d2,[b],-7,1)
        self.r.set_source("VALUE",a["id_sha256"],h("change"))
        self.miss(ka)
        self.assertEqual(self.r.read(kb)["value"]["value"],-6)

    def test_transitive_diamond_deduplicated_invalidation(self):
        src=self.source("root")
        a=publish(self.r,"a",self.d,[src])
        pa=self.r.dependency("VALUE",a)
        b=publish(self.r,"b",self.d,[pa])
        d=publish(self.r,"d",self.d,[pa])
        e=publish(self.r,"e",self.d,[self.r.dependency("VALUE",b),self.r.dependency("VALUE",d)])
        unrelated=publish(self.r,"unrelated",self.d)
        self.r.set_source("VALUE",src["id_sha256"],h("new"))
        for key in (a,b,d,e): self.miss(key)
        self.reopen()
        for key in (a,b,d,e): self.miss(key)
        self.assertEqual(self.r.read(unrelated)["value"]["value"],5)

    def test_source_same_observation_no_spurious_revision(self):
        src=self.source("src")
        key=publish(self.r,"key",self.d,[src])
        self.assertEqual(self.r.set_source("VALUE",src["id_sha256"],h("observation")),src["revision_sha256"])
        self.assertEqual(self.r.read(key)["value"]["value"],5)

    def test_absence_range_retired_on_new_value(self):
        absence=self.source("abs","ABSENCE")
        bounds=self.source("range","RANGE")
        a=publish(self.r,"a",self.d,[absence])
        b=publish(self.r,"b",self.d,[bounds])
        self.source("new producer")
        for key in (a,b): self.miss(key)
        for dep in (absence,bounds):
            with self.assertRaises(RegistryError):
                self.r.dependency(dep["kind"],dep["id_sha256"])
            self.r.set_source(dep["kind"],dep["id_sha256"],h("observation"))
            self.assertNotEqual(self.r.dependency(dep["kind"],dep["id_sha256"]),dep)

    def test_range_change_only_invalidates_its_dependents(self):
        a,b=self.source("a","RANGE"),self.source("b","ABSENCE")
        ka=publish(self.r,"ka",self.d,[a])
        kb=publish(self.r,"kb",self.d,[b])
        self.r.set_source("RANGE",a["id_sha256"],h("expanded"))
        self.miss(ka)
        self.assertEqual(self.r.read(kb)["value"]["value"],5)

    def test_republish_invalidates_old_children(self):
        a=publish(self.r,"a",self.d)
        dep=self.r.dependency("VALUE",a)
        b=publish(self.r,"b",self.d,[dep])
        publish(self.r,"a",self.d,a=10,b=1)
        self.miss(b)
        self.assertEqual(self.r.read(a)["value"]["value"],11)
        self.assertNotEqual(self.r.dependency("VALUE",a),dep)

    def test_cell_revocation_and_explicit_republication(self):
        a=publish(self.r,"a",self.d)
        dep=self.r.dependency("VALUE",a)
        b=publish(self.r,"b",self.d,[dep])
        self.r.revoke_cell(a)
        self.miss(a);self.miss(b)
        publish(self.r,"a",self.d)
        self.assertNotEqual(self.r.dependency("VALUE",a),dep)
        self.miss(b)

    def test_definition_revocation_cross_definition_descendants(self):
        d2=definition("other")
        self.r.register_definition(d2)
        a=publish(self.r,"a",self.d)
        b=publish(self.r,"b",d2,[self.r.dependency("VALUE",a)])
        independent=publish(self.r,"independent",d2)
        self.r.revoke_definition(c.definition_id(self.d))
        self.miss(a);self.miss(b)
        self.reopen()
        self.assertEqual(self.r.read(independent)["value"]["value"],5)
        with self.assertRaises(RegistryError):self.r.register_definition(self.d)

    def test_source_retire_and_aba(self):
        src=self.source("a")
        old=request(self.r,self.d,[src])
        k=publish(self.r,"k",self.d,[src])
        self.r.set_source("VALUE",src["id_sha256"],None)
        self.miss(k)
        self.r.set_source("VALUE",src["id_sha256"],h("observation"))
        self.assertNotEqual(src,self.r.dependency("VALUE",src["id_sha256"]))
        with self.assertRaises(RegistryError):self.r.publish(k,*old)

    def test_snapshot_aba_retires_cells_and_authority_facts(self):
        p=self.source("p")
        first=self.r.snapshot()
        req=request(self.r,self.d,[p])
        k=publish(self.r,"k",self.d,[p])
        self.r.rotate_snapshot(h("new"))
        self.r.rotate_snapshot(SNAP)
        self.assertNotEqual(first,self.r.snapshot())
        self.miss(k)
        with self.assertRaises(RegistryError):self.r.dependency("VALUE",p["id_sha256"])
        with self.assertRaises(RegistryError):self.r.publish(k,*req)

class Negative(Base):
    def test_wrong_owner_and_snapshot_rejected(self):
        for req in (request(self.r,self.d,owner=h("other")),
                    request(self.r,self.d,snapshot=h("other"))):
            with self.assertRaises(RegistryError):self.r.publish(h("bad"),*req)
        self.miss(h("bad"))

    def test_foreign_reopen_rejected_without_data_change(self):
        k=publish(self.r,"k",self.d)
        self.close()
        with self.assertRaises(RegistryError):Registry(self.root,h("foreign"))
        self.reopen()
        self.assertEqual(self.r.read(k)["value"]["value"],5)

    def test_reopen_different_caps_or_reset_refused(self):
        self.close()
        with self.assertRaises(RegistryError):Registry(self.root,OWNER,rows=32)
        with self.assertRaises(RegistryError):Registry(self.root,OWNER,initial_snapshot=SNAP)
        self.reopen()

    def test_missing_and_stale_dependency(self):
        missing={"kind":"VALUE","id_sha256":h("unknown"),"revision_sha256":h("unknownrev")}
        with self.assertRaises(RegistryError):self.r.publish(h("missing"),*request(self.r,self.d,[missing]))
        dep=self.source("src")
        self.r.set_source("VALUE",dep["id_sha256"],h("new"))
        with self.assertRaises(RegistryError):self.r.publish(h("stale"),*request(self.r,self.d,[dep]))

    def test_unknown_definition_and_nonpure_forbidden(self):
        d=definition("unknown")
        with self.assertRaises(RegistryError):self.r.publish(h("x"),*request(self.r,d))
        d["kind"]="EFFECT";d["domain"]="EXTERNAL_EFFECT_V1"
        with self.assertRaises(RegistryError):self.r.register_definition(d)

    def test_hold_and_forged_result_refused(self):
        d,inv,vals,r=request(self.r,self.d,a=c.MAX_I64,b=1)
        self.assertEqual(r["status"],"HOLD")
        with self.assertRaises(RegistryError):self.r.publish(h("hold"),d,inv,vals,r)
        d,inv,vals,r=request(self.r,self.d)
        r["value"]["value"]=99;r["value_sha256"]=c.value_id(r["value"])
        # Even a structurally valid new value and result id cannot prove execution.
        c.result_id(d,inv,r)
        with self.assertRaises(RegistryError):self.r.publish(h("forge"),d,inv,vals,r)

    def test_identity_collision_and_invalid_keys(self):
        dep=self.source("x")
        with self.assertRaises(RegistryError):self.r.publish(dep["id_sha256"],*request(self.r,self.d))
        k=publish(self.r,"y",self.d)
        with self.assertRaises(RegistryError):self.r.set_source("VALUE",k,h("overwrite"))
        with self.assertRaises(RegistryError):self.r.set_source("VALUE","invalid",h("x"))
        self.r.revoke_cell(k)
        with self.assertRaises(RegistryError):self.r.set_source("VALUE",k,h("overwrite"))

    def test_direct_and_indirect_cycles_preserve_prior_state(self):
        a=publish(self.r,"a",self.d)
        dep=self.r.dependency("VALUE",a)
        b=publish(self.r,"b",self.d,[dep])
        for bad in (dep,self.r.dependency("VALUE",b)):
            with self.assertRaisesRegex(RegistryError,"CYCLE"):
                self.r.publish(a,*request(self.r,self.d,[bad]))
        self.assertEqual(self.r.read(a)["value"]["value"],5)
        self.assertEqual(self.r.read(b)["value"]["value"],5)

    def test_closed_registry_refuses(self):
        self.close()
        with self.assertRaises(RegistryError):self.r.snapshot()

    def test_detached_result(self):
        k=publish(self.r,"k",self.d)
        x=self.r.read(k);x["value"]["value"]=999
        self.assertEqual(self.r.read(k)["value"]["value"],5)

    def test_record_shape_rejection(self):
        d,inv,vals,r=request(self.r,self.d)
        inv["extra"]="unknown"
        with self.assertRaises(c.ContractError):self.r.publish(h("bad"),d,inv,vals,r)

class Adversarial(Base):
    def test_lock_same_process_and_subprocess(self):
        with self.assertRaisesRegex(RegistryError,"REGISTRY_BUSY"):
            Registry(self.root,OWNER)
        p=subprocess.run([sys.executable,__file__,"--busy",str(self.root)],capture_output=True,timeout=15)
        self.assertEqual(p.returncode,74,p.stderr)
        self.reopen()

    def test_foreign_file_wal_shm_and_oversized_journal(self):
        self.close()
        for name in ("extra",DB+"-wal",DB+"-shm"):
            p=self.root/name;p.write_bytes(b"x")
            with self.assertRaisesRegex(RegistryError,"FOREIGN_FILE_OR_WAL"):Registry(self.root,OWNER)
            p.unlink()
        p=self.root/(DB+"-journal")
        with p.open("wb") as f:f.truncate(20*1024*1024)
        with self.assertRaisesRegex(RegistryError,"DISK_FILE_CAP"):Registry(self.root,OWNER)
        p.unlink()
        self.reopen()

    def test_hardlink_custody_refused_if_supported(self):
        self.close()
        with tempfile.TemporaryDirectory() as external:
            link=Path(external)/"alias"
            try:os.link(self.root/DB,link)
            except OSError as exc:self.skipTest(str(exc))
            with self.assertRaisesRegex(RegistryError,"PATH_CUSTODY"):Registry(self.root,OWNER)
            link.unlink()
        self.reopen()

    def test_live_foreign_file_fail_closed(self):
        extra=self.root/"intruder"
        extra.write_bytes(b"x")
        try:
            with self.assertRaisesRegex(RegistryError,"FOREIGN_FILE_OR_WAL"):self.r.snapshot()
        finally:extra.unlink()
        self.assertEqual(self.r.snapshot(),self.r.snapshot())

    def test_tampered_receipt_detected_before_open_success(self):
        k=publish(self.r,"k",self.d)
        r=self.r.read(k);r["value"]["value"]=99;r["value_sha256"]=c.value_id(r["value"])
        self.close()
        offline_edit(self.root,"UPDATE cells SET receipt=? WHERE subject=?",(wire(r),k))
        with self.assertRaises(BAD):Registry(self.root,OWNER)

    def test_missing_edge_detected(self):
        d=self.source("d")
        k=publish(self.r,"k",self.d,[d])
        self.close()
        offline_edit(self.root,"DELETE FROM edges WHERE subject=?",(k,))
        with self.assertRaisesRegex(RegistryError,"EDGE_INTEGRITY"):Registry(self.root,OWNER)

    def test_revision_and_schema_corruption_detected(self):
        d=self.source("d")
        self.close()
        offline_edit(self.root,"UPDATE facts SET revision=? WHERE key=?",(h("wrong"),d["id_sha256"]))
        with self.assertRaisesRegex(RegistryError,"FACT_REVISION_INTEGRITY"):Registry(self.root,OWNER)
        offline_edit(self.root,"UPDATE facts SET revision=? WHERE key=?",(d["revision_sha256"],d["id_sha256"]))
        offline_edit(self.root,"CREATE TABLE counterfeit(x)")
        with self.assertRaisesRegex(RegistryError,"SCHEMA_INTEGRITY"):Registry(self.root,OWNER)

    def test_rollback_after_mutation_before_commit(self):
        a=publish(self.r,"a",self.d)
        b=publish(self.r,"b",self.d,[self.r.dependency("VALUE",a)])
        self.close()
        f=FailRegistry(self.root,OWNER)
        try:
            before=f.storage_state()["records"]
            f.armed=True
            with self.assertRaisesRegex(RegistryError,"INJECTED"):
                f.publish(a,*request(f,self.d,a=9,b=2))
            f.armed=False
            self.assertGreater(f.failure_state["file_bytes"].get(DB+"-journal",0),0)
            self.assertLessEqual(f.failure_state["disk_bytes"],f.failure_state["max_disk_envelope"])
            print("G04_ROLLBACK_JOURNAL_OBSERVED",f.failure_state)
            self.assertEqual(f.storage_state()["records"],before)
            self.assertEqual(f.read(a)["value"]["value"],5)
            self.assertEqual(f.read(b)["value"]["value"],5)
        finally:f.close()
        self.reopen()

    def test_abrupt_exit_before_commit_and_after_commit(self):
        a=publish(self.r,"crash_target",self.d)
        b=publish(self.r,"crash_child",self.d,[self.r.dependency("VALUE",a)])
        self.close()
        for mode,expected in (("--crash",73),("--commit-exit",75)):
            p=subprocess.run([sys.executable,__file__,mode,str(self.root)],capture_output=True,timeout=15)
            self.assertEqual(p.returncode,expected,p.stderr)
            self.reopen()
            if mode=="--crash":
                self.assertEqual(self.r.read(a)["value"]["value"],5)
                self.assertEqual(self.r.read(b)["value"]["value"],5)
            else:
                self.assertEqual(self.r.read(a)["value"]["value"],12)
                self.miss(b)
            self.close()

class Bounds(unittest.TestCase):
    def test_record_cap_rolls_back_whole_publish(self):
        with tempfile.TemporaryDirectory() as t:
            with Registry(t,OWNER,initial_snapshot=SNAP,rows=8) as r:
                d=definition();r.register_definition(d)
                dep=h("src");r.set_source("VALUE",dep,h("o"))
                a=publish(r,"a",d,[r.dependency("VALUE",dep)])
                count=r.storage_state()["records"]
                with self.assertRaisesRegex(RegistryError,"RECORD_CAP"):
                    publish(r,"b",d,[r.dependency("VALUE",a)])
                self.assertEqual(r.storage_state()["records"],count)
                self.assertEqual(r.read(a)["value"]["value"],5)
            with Registry(t,OWNER,rows=8) as r:
                self.assertEqual(r.storage_state()["records"],count)

    def test_logical_bytes_cap_no_partial_records(self):
        with tempfile.TemporaryDirectory() as t:
            with Registry(t,OWNER,initial_snapshot=SNAP,logical_bytes=4096) as r:
                d=definition();r.register_definition(d)
                a=publish(r,"a",d)
                before=r.storage_state()
                with self.assertRaisesRegex(RegistryError,"LOGICAL_BYTE_CAP"):
                    for i in range(10):
                        prev=r.storage_state()["records"]
                        publish(r,"b"+str(i),d)
                self.assertEqual(r.storage_state()["records"],prev)
                self.assertLessEqual(r.storage_state()["logical_bytes"],4096)
                self.assertEqual(r.read(a)["value"]["value"],5)

    def test_actual_sqlite_page_limit_and_no_disk_temp_wal(self):
        with tempfile.TemporaryDirectory() as t:
            with Registry(t,OWNER,initial_snapshot=SNAP,pages=16,rows=512,logical_bytes=524288) as r:
                d=definition();r.register_definition(d)
                first=publish(r,"first",d)
                with self.assertRaises(sqlite3.Error) as err:
                    for i in range(150):
                        publish(r,"many"+str(i),d,a=i,b=1)
                self.assertEqual(err.exception.sqlite_errorname,"SQLITE_FULL")
                s=r.storage_state()
                self.assertLessEqual(s["pages"],16)
                self.assertLessEqual((Path(t)/DB).stat().st_size,16*PAGE)
                self.assertEqual(r.read(first)["value"]["value"],5)
                self.assertEqual(set(x.name for x in Path(t).iterdir()),{DB,LOCK})
                self.assertEqual(s["temp_store"],"MEMORY")
                self.assertFalse(s["wal"])
                print("G04_PAGE_LIMIT_OBSERVED",s)
            with Registry(t,OWNER,pages=16,rows=512,logical_bytes=524288) as r:
                self.assertEqual(r.read(first)["value"]["value"],5)

    def test_caps_type_and_ranges(self):
        with tempfile.TemporaryDirectory() as t:
            for opts in ({"pages":True},{"pages":257},{"rows":513},{"logical_bytes":524289}):
                with self.assertRaises(RegistryError):Registry(t,OWNER,initial_snapshot=SNAP,**opts)

    def test_traversal_bound_chain_and_fanout(self):
        with tempfile.TemporaryDirectory() as t:
            with Registry(t,OWNER,initial_snapshot=SNAP,rows=180) as r:
                d=definition();r.register_definition(d)
                key=h("source");r.set_source("VALUE",key,h("o"))
                prev=r.dependency("VALUE",key);subjects=[]
                for i in range(30):
                    subjects.append(publish(r,"chain"+str(i),d,[prev]))
                    prev=r.dependency("VALUE",subjects[-1])
                for i in range(12):
                    subjects.append(publish(r,"fan"+str(i),d,[r.dependency("VALUE",key)]))
                r.set_source("VALUE",key,h("new"))
                for subject in subjects:
                    with self.assertRaises(RegistryError):r.read(subject)
                self.assertLessEqual(r.storage_state()["records"],180)

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1] in ("--busy","--crash","--commit-exit"):
        mode,root=sys.argv[1:]
        if mode=="--busy":
            try:Registry(root,OWNER)
            except RegistryError as exc:
                if str(exc)=="REGISTRY_BUSY":os._exit(74)
                raise
            os._exit(1)
        r=(CrashRegistry if mode=="--crash" else Registry)(root,OWNER)
        d=definition()
        req=request(r,d,a=7,b=5)
        if mode=="--crash":r.armed=True
        r.publish(h("crash_target"),*req)
        os._exit(75)
    unittest.main()
