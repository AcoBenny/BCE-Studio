"""Temporary, synthetic folders only. No copy helper is shipped with the validator."""
from dataclasses import replace
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_g21_portable_store import PortableBase, scope, ACL, ps, VOL
import g21_archive_contract as a
import g21_archive_review as review


class Archive(PortableBase):
    def row(self,policy):
        result = super().row(policy)
        result.update(resource_scope="ENFORCED_OS_JOB_CAP_NOT_ENGINE_ALLOCATOR",
                      memory=dict.fromkeys(a.MEMORY,1))
        return result

    def prepare(self,count=2):
        self.open()
        for _ in range(count):
            self.complete()
        self.s.close()
        self.copy = self.parent/"synthetic-copy"
        for folder in ("ownership","policy"):
            dest = self.copy/folder
            dest.mkdir(parents=True)
            for path in (self.s.root/folder).iterdir():
                if path.name!="owner.guard":
                    (dest/path.name).write_bytes(path.read_bytes())
        self.g = a.Generation(1,a.GENESIS,a.digest(self.s.acl.sid),a.digest(self.s.binding),
                              review.q.private_seal(self.s),self.fixture_pin(),count,a.MANIFEST)

    def fixture_pin(self):
        # Record synthetic destination IDs independently of the verification functions.
        dirs,rows = {},{}
        for key in (".","ownership","policy"):
            st = (self.copy/key).lstat()
            dirs[key] = [[st.st_dev,st.st_ino],str(st.st_ino)]
            if key!=".":
                for p in (self.copy/key).iterdir():
                    st = p.lstat()
                    rows[key+"/"+p.name] = [st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns]
        return a.digest(["BCE-COPY-1",dirs,rows])

    def snapshot(self):
        return {p:(p.lstat().st_ino,p.read_bytes() if p.is_file() and not p.is_symlink() else None)
                for p in self.parent.rglob("*")}

    def check(self,code,**kw):
        before = self.snapshot()
        result = review.review(self.copy,replace(self.g,**kw),history=(),trusted_tip=a.GENESIS)
        self.assertEqual(self.snapshot(),before)
        self.assertEqual(result["comparison"],code)
        self.assertEqual(result["reports"],self.g.reports if code=="MATCH" else None)
        self.assertEqual(result["qualification"],"HOLD")
        self.assertEqual(result["windows"],"NOT_RUN")
        self.assertEqual(result["restorable"],"UNPROVEN")
        self.assertFalse(any(result[k] for k in ("mutation","rotation","policy_promotion","authority")))
        for value in (str(self.parent),VOL,self.g.copy.hex(),self.g.seal.hex(),"fixture","private-error"):
            self.assertNotIn(value,json.dumps(result))

    def test_complete(self):
        self.prepare()
        self.check("MATCH")

    def test_initial_empty_lock(self):
        self.prepare(0)
        self.check("MATCH")

    def test_quota_31(self):
        self.prepare(31)
        self.check("MATCH")

    def test_quota_32_and_overflow(self):
        self.prepare(32)
        self.check("MATCH")
        self.check("HOLD_GENERATION",reports=33)
        (self.s.policy/("bce-ann-preflight-"+"1"*32+".json")).touch()
        self.check("HOLD_SOURCE_INVENTORY")

    def test_missing_and_extra(self):
        self.prepare()
        folder = self.copy/"policy"
        report = next(folder.glob("*.json"))
        other = self.parent/"report"
        report.rename(other)
        self.check("HOLD_COPY_INVENTORY")
        report.write_bytes(other.read_bytes())
        (folder/("bce-ann-preflight-"+"f"*32+".json")).write_bytes(other.read_bytes())
        self.check("HOLD_COPY_INVENTORY")

    def test_substitute_report_same_bytes_and_timestamp(self):
        self.prepare()
        path = next((self.copy/"policy").glob("*.json"))
        old = self.parent/"old"
        path.rename(old)
        path.write_bytes(old.read_bytes())
        os.utime(path,ns=(old.stat().st_atime_ns,old.stat().st_mtime_ns))
        self.check("HOLD_COPY_IDENTITY")

    def test_copy_lock_substitution(self):
        self.prepare()
        path = self.copy/"policy"/ps.LOCK
        path.rename(self.parent/"saved")
        path.write_bytes(b"0")
        self.check("HOLD_COPY_IDENTITY")

    def test_original_lock_substitution(self):
        self.prepare()
        self.lock.rename(self.parent/"saved")
        self.lock.write_bytes(b"0")
        self.check("HOLD_SOURCE_CONTINUITY")

    def test_corrupt_content_under_expected_id(self):
        self.prepare()
        path = self.copy/"ownership/r00.dpapi"
        st = path.stat()
        path.write_bytes(b"X"+path.read_bytes()[1:])
        os.utime(path,ns=(st.st_atime_ns,st.st_mtime_ns))
        self.check("HOLD_COPY_CONTENT")

    def test_incomplete_registration(self):
        self.prepare()
        (self.copy/"ownership/r02.dpapi").rename(self.parent/"partial")
        self.check("HOLD_COPY_INVENTORY")

    def test_wrong_order(self):
        self.prepare()
        p = self.s.meta/"r01.dpapi"
        row = json.loads(p.read_bytes())
        row["index"] = True
        p.write_bytes(a.canonical(row))
        self.check("HOLD_SOURCE_CONTINUITY")

    def test_credential_and_guard_excluded(self):
        self.prepare()
        for name in ("owner.json","session.json","owner.guard"):
            path = self.copy/"ownership"/name
            path.write_bytes(b"private-error")
            self.check("HOLD_COPY_INVENTORY")
            path.rename(self.parent/name)

    def test_foreign_directory(self):
        self.prepare()
        (self.copy/"sessions").mkdir()
        self.check("HOLD_COPY_INVENTORY")

    def test_hardlink(self):
        self.prepare()
        (self.parent/"second").hardlink_to(self.copy/"policy"/ps.LOCK)
        self.check("HOLD_COPY_INVENTORY")

    def test_symlink(self):
        self.prepare()
        original = self.copy
        self.copy = self.parent/"alias"
        self.copy.symlink_to(original,target_is_directory=True)
        self.check("HOLD_SCOPE")

    def test_reparse_attribute(self):
        self.prepare()
        target = self.copy/"policy"
        original = Path.lstat
        def attr(path):
            st = original(path)
            if path==target:
                return SimpleNamespace(st_file_attributes=1024,st_mode=st.st_mode,st_ino=st.st_ino)
            return st
        with patch.object(Path,"lstat",attr):
            self.check("HOLD_COPY_INVENTORY")

    def test_scope_and_anchor(self):
        self.prepare()
        self.check("HOLD_SOURCE_CONTINUITY",seal=b"z"*32)
        self.check("HOLD_SOURCE_BINDING",store=b"w"*32)
        self.check("HOLD_SCOPE",owner=b"y"*32)
        self.copy = self.s.root
        self.check("HOLD_SCOPE")

    def test_no_protection(self):
        self.prepare()
        with patch.object(scope,"dpapi",side_effect=ValueError("private-error")):
            self.check("HOLD_SOURCE_CONTINUITY")
        with patch.object(scope,"dpapi",return_value=b"malformed"):
            self.check("HOLD_SOURCE_CONTINUITY")

    def test_owned_or_unreadable(self):
        self.prepare()
        with patch.object(ACL,"read_fd",side_effect=PermissionError("private-error")):
            self.check("HOLD_OWNER")

    def test_abandoned_and_temporary(self):
        self.prepare()
        (self.copy/"ownership/r04.part").touch()
        self.check("HOLD_COPY_INVENTORY")
        (self.s.sessions/"abandoned").mkdir()
        self.check("HOLD_SOURCE_INVENTORY")

    def test_changed_during_verification(self):
        self.prepare()
        original = review.fingerprints
        def change(root,acl,rows):
            data = original(root,acl,rows)
            if root==self.copy:
                (root/"late").touch(exist_ok=True)
            return data
        with patch.object(review,"fingerprints",change):
            row = review.review(self.copy,self.g,history=(),trusted_tip=a.GENESIS)
        self.assertEqual(row["comparison"],"HOLD_CHANGED")
        self.assertTrue((self.copy/"late").exists())

    def test_private_data_in_otherwise_valid_report(self):
        self.prepare()
        path = next(self.s.policy.glob("*.json"))
        env = json.loads(path.read_bytes())
        for field in ("memory","tokens",None):
            row = json.loads(path.read_bytes())["report"]
            (row[field] if field else row)["api_key"] = "private-error"
            raw = (json.dumps(dict(report=row,sha256=a.digest(row).hex()),sort_keys=True,indent=2)+"\n").encode()
            with self.assertRaises(ValueError):
                a.report(raw,VOL,env["report"]["runtime_sha256"])

    def test_denied_copy_read(self):
        self.prepare()
        original = ACL.read_fd
        def deny(acl,path,**options):
            if path.is_relative_to(self.copy):
                raise PermissionError("private-error")
            return original(acl,path,**options)
        with patch.object(ACL,"read_fd",deny):
            self.check("HOLD_COPY_CONTENT")

    def test_bad_lock_size_refused_before_read(self):
        self.prepare()
        (self.s.policy/ps.LOCK).write_bytes(b"00")
        with patch.object(review,"read",side_effect=AssertionError) as read:
            self.check("HOLD_SOURCE_INVENTORY")
            read.assert_not_called()

    def test_no_discovery_or_registration_writes(self):
        self.prepare()
        with patch.object(ps.product.hd,"discover",side_effect=AssertionError) as discover, \
             patch.object(scope.Scope,"commit",side_effect=AssertionError) as commit, \
             patch.object(scope.Scope,"open",side_effect=AssertionError) as start:
            self.check("MATCH")
            for method in (discover,commit,start):
                method.assert_not_called()

    def test_no_policy_promotion(self):
        self.prepare()
        original = json.loads(next(self.s.policy.glob("*.json")).read_bytes())["report"]
        for delta in (dict(authority=True),dict(policy_promotion=True),dict(authority=0),
                      dict(role="Complex"),dict(volume_sha256="b"*64),dict(origin="PROMOTED")):
            row = dict(original,**delta)
            raw = (json.dumps(dict(report=row,sha256=a.digest(row).hex()),sort_keys=True,indent=2)+"\n").encode()
            with self.assertRaises(ValueError):
                a.report(raw,VOL,original["runtime_sha256"])
