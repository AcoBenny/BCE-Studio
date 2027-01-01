"""Private, read-only recovery boundaries using the existing filesystem fixture."""
import json
from unittest.mock import patch
from test_g21_portable_store import PortableBase, scope, ACL
import g21_rc_recovery as rc


class Retention(PortableBase):
    def review(self, seal):
        before = {p:p.read_bytes() for p in self.parent.rglob("*") if p.is_file()}
        row = rc.retention_review(seal)
        self.assertEqual(before,{p:p.read_bytes() for p in self.parent.rglob("*") if p.is_file()})
        self.assertFalse(any(row[k] for k in ("export","eviction","migration","revocation",
                                             "rollback","mutation","authority")))
        self.assertEqual(row["qualification"],"HOLD")
        self.assertNotIn(str(self.parent),json.dumps(row))
        return row

    def test_exact_quota(self):
        self.open()
        for _ in range(32):
            self.complete()
        self.s.close()
        inv,chain,seal = rc.q.read_private()
        self.assertEqual((len(inv["reports"]),len(chain)),(32,34))
        row = self.review(seal)
        self.assertEqual((row["state"],row["action"],row["remaining_reports"]),
                         ("HOLD_REPORT_QUOTA","OWNER_REVIEW_REQUIRED",0))

    def test_stale_anchor(self):
        self.open()
        old = rc.q.private_seal(self.s)
        self.complete()
        self.s.close()
        self.assertEqual(self.review(old)["state"],"HOLD_STORE_CONTINUITY")
        self.assertEqual(self.review(rc.q.read_private()[2])["remaining_reports"],31)
        self.assertEqual(self.review(None)["state"],"HOLD_MISSING_ANCHOR")

    def test_inaccessible_dpapi(self):
        self.open()
        self.s.close()
        with patch.object(scope,"dpapi",side_effect=ValueError("HOLD_DPAPI")):
            row = self.review(b"x"*32)
            self.assertEqual(row["state"],"HOLD_USER_PROTECTION")
            self.assertIsNone(row["remaining_reports"])

    def test_concurrent_owner(self):
        self.open()
        self.s.close()
        seal = rc.q.read_private()[2]
        with patch.object(ACL,"read_fd",side_effect=PermissionError):
            self.assertEqual(self.review(seal)["state"],"HOLD_OWNER_OR_GUARD")

    def test_review_uses_only_guarded_snapshot(self):
        self.open()
        self.s.close()
        seal = rc.q.read_private()[2]
        pin = rc.delivery.MANIFEST
        with patch.object(rc.delivery,"verify",return_value=dict(manifest_sha256=pin,source=rc.delivery.SOURCE)), \
             patch.object(rc.q,"read_private",wraps=rc.q.read_private) as read:
            self.assertEqual(rc.review_target(self.package,pin,seal),"MATCH_ONLY_REQUIRES_OWNER_APPROVAL")
            read.assert_called_once_with()
