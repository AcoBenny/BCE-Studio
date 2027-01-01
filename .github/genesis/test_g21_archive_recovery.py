"""Stopped-state decisions only. No package launch, real data or Windows API."""
from dataclasses import replace
import json
import unittest
from unittest.mock import patch
import test_g21_archive_review as fixtures
import g21_archive_recovery as recovery


class Decisions(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.Archive("test_complete")
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()

    def expect(self, action, reason, *, seal=None, access="ACTIVE", **kw):
        before = self.f.snapshot()
        outcome = recovery.assess(action,self.f.g.seal if seal is None else seal,access=access,**kw)
        self.assertEqual(self.f.snapshot(),before)
        self.assertEqual(outcome,recovery.result(reason))
        self.assertEqual(outcome["qualification"],"HOLD")
        self.assertFalse(any(v for v in outcome.values() if type(v) is bool))
        self.assertNotIn(str(self.f.parent),json.dumps(outcome))

    def test_restart_and_seal_loss(self):
        self.f.prepare(0)
        self.expect("RESTART","REVALIDATE_ON_RESTART")
        self.expect("RESTART","HOLD_MISSING_ANCHOR",seal=bytes(32))
        self.expect("RESTART","HOLD_STORE_CONTINUITY",seal=b"y"*32)
        self.f.s.root.rename(self.f.parent/"unavailable")
        self.expect("RESTART","HOLD_LOST_STORE")

    def test_revocation_precedes_access(self):
        self.f.prepare(0)
        with patch.object(recovery.rc,"retention_review") as review:
            self.expect("RESTART","HOLD_REVOKED",access="REVOKED")
            self.expect("ROTATION","HOLD_ACCESS_UNKNOWN",access="private")
            self.expect("REVOKE","HOLD_REVOCATION_DECISION")
            review.assert_not_called()

    def test_interrupted_publication(self):
        self.f.prepare()
        (self.f.s.meta/"r04.part").touch()
        self.expect("RESTART","HOLD_INTERRUPTED_PUBLICATION")
        self.expect("ROLLBACK","HOLD_INTERRUPTED_PUBLICATION")

    def test_abandoned_and_secret(self):
        self.f.prepare(0)
        folder = self.f.s.sessions/("BCE-Genesis-Harness-"+"a"*32)
        folder.mkdir()
        (folder/"workspace").mkdir()
        self.expect("RESTART","HOLD_ABANDONED_SESSION")
        (folder/"session.json").touch()
        self.expect("ROTATION","HOLD_CREDENTIAL_RESIDUE")

    def test_contamination(self):
        self.f.prepare()
        (self.f.s.policy/"unknown.json").touch()
        self.expect("RESTART","HOLD_INVENTORY")

    def test_version_and_dpapi(self):
        self.f.prepare(0)
        with patch.object(fixtures.scope,"VERSION","foreign"):
            self.expect("RESTART","HOLD_MIGRATION_REQUIRED")
        with patch.object(fixtures.scope,"dpapi",side_effect=ValueError("HOLD_DPAPI")):
            self.expect("MIGRATION","HOLD_USER_PROTECTION")
        self.expect("MIGRATION","HOLD_MIGRATION_DECISION")

    def test_no_fallback(self):
        self.f.prepare()
        self.expect("ROLLBACK","HOLD_NO_APPROVED_TARGET")
        self.expect("ROLLBACK","HOLD_UNREVIEWED_TARGET",target=self.f.package,target_pin="old")
        with patch.object(recovery.rc,"review_target",return_value="MATCH_ONLY_REQUIRES_OWNER_APPROVAL"):
            self.expect("ROLLBACK","HOLD_NO_APPROVED_TARGET",target=self.f.package,target_pin=self.f.g.manifest)

    def test_partial_and_mixed_scope(self):
        self.f.prepare()
        self.expect("ROTATION","HOLD_INCOMPLETE_GENERATION")
        self.expect("RESTART","HOLD_SCOPE",generation=self.f.g)
        self.expect("REPAIR","HOLD_ACTION")

    def test_quota_requires_current_evidence(self):
        self.f.prepare(32)
        kw = dict(copy_root=self.f.copy,history=(),trusted_tip=fixtures.a.GENESIS)
        self.expect("RESTART","HOLD_REPORT_QUOTA")
        self.expect("ROTATION","HOLD_COPY_EVIDENCE",**kw)
        self.expect("ROTATION","HOLD_COPY_EVIDENCE",generation=replace(self.f.g,seal=b"z"*32),**kw)
        self.expect("ROTATION","HOLD_OWNER_ROTATION_DECISION",generation=self.f.g,**kw)
        (self.f.copy/"interrupted").touch()
        self.expect("ROTATION","HOLD_COPY_VERIFICATION",generation=self.f.g,**kw)

    def test_inconsistent_or_untrusted_status(self):
        self.f.prepare(0)
        row = recovery.rc.retention_review(self.f.g.seal)
        for changes in (dict(state="private-error"),dict(reports=False),dict(authority=True),
                        dict(remaining_reports=0),dict(state="HOLD_REPORT_QUOTA"),
                        dict(credentials={"owner":"PRESENT"}),dict(qualification="PASS")):
            with patch.object(recovery.rc,"retention_review",return_value=dict(row,**changes)):
                self.expect("RESTART","HOLD_UNCONFIRMED")

    def test_untrusted_target_reason(self):
        self.f.prepare(0)
        with patch.object(recovery.rc,"review_target",return_value=str(self.f.parent)):
            self.expect("ROLLBACK","HOLD_UNCONFIRMED",target=self.f.package,target_pin=self.f.g.manifest)
