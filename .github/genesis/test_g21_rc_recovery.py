"""Cloud fixtures. No DPAPI or Windows claim."""
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
from test_g21_portable_store import PortableBase, scope, ACL
import g21_rc_recovery as rc


class Recovery(PortableBase):
    def idle(self):
        self.open()
        self.s.close()

    def check(self, expected):
        before = {p:p.read_bytes() for p in self.parent.rglob("*") if p.is_file()}
        row = rc.offline()
        self.assertEqual(row["state"],expected)
        self.assertFalse(row["mutation"])
        self.assertNotIn(str(self.parent),json.dumps(row))
        self.assertEqual(before,{p:p.read_bytes() for p in self.parent.rglob("*") if p.is_file()})
        return row

    def test_refusal(self):
        before = self.check("ROOT_ABSENT")
        for writes,expected in [(0,"BEFORE_SESSION"),(False,"UNCONFIRMED"),(1,"UNCONFIRMED")]:
            row = rc.refusal(before=before,after=before,entered_session=False,
                             writes=writes,attempts=0,accepted=False)
            self.assertEqual(row["scope"],expected)
            self.assertNotEqual(row["full_cleanup"],"PASS")

    def test_owned_or_absent(self):
        self.idle()
        self.check("REVALIDATE_ON_RESTART")
        with patch.object(ACL,"read_fd",side_effect=PermissionError):
            self.check("HOLD_OWNER_OR_GUARD")

    def test_abandoned_and_partial(self):
        self.idle()
        name = self.s.sessions/("BCE-Genesis-Harness-"+"a"*32)
        name.mkdir()
        (name/"workspace").mkdir()
        self.check("HOLD_ABANDONED_SESSION")
        (name/"owner.json").write_text("private")
        row = self.check("HOLD_CREDENTIAL_RESIDUE")
        self.assertEqual(row["credentials"],dict(api="ABSENT",owner="PRESENT"))

    def test_interrupted(self):
        self.idle()
        (self.s.meta/"r01.part").touch()
        self.check("HOLD_INTERRUPTED_PUBLICATION")

    def test_foreign(self):
        self.idle()
        (self.s.policy/"unidentified").touch()
        self.check("HOLD_INVENTORY")

    def test_user_protection_and_migration(self):
        self.idle()
        with patch.object(scope,"dpapi",side_effect=ValueError("HOLD_DPAPI")):
            self.check("HOLD_USER_PROTECTION")
        with patch.object(scope,"VERSION","other"):
            self.check("HOLD_MIGRATION_REQUIRED")
        (self.s.meta/"r00.dpapi").write_bytes(b"malformed")
        self.check("HOLD_STORE_CONTINUITY")

    def test_capacity(self):
        self.open()
        self.complete()
        self.s.close()
        with patch.object(scope,"LIMIT",1):
            self.check("HOLD_REPORT_QUOTA")

    def test_target_review(self):
        self.idle()
        seal = rc.q.read_private()[2]
        pin = rc.delivery.MANIFEST
        with patch.object(rc.delivery,"verify",return_value=dict(manifest_sha256=pin,source=rc.delivery.SOURCE)):
            self.assertEqual(rc.review_target(self.package,pin,seal),"MATCH_ONLY_REQUIRES_OWNER_APPROVAL")
            self.assertEqual(rc.review_target(self.package,pin,b"x"*32),"HOLD_TARGET_OR_CONTINUITY")
            self.assertEqual(rc.review_target(self.package,"old",seal),"HOLD_UNREVIEWED_TARGET")
