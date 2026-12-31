"""Model-free Windows export qualification. No PolicyMemory construction or lookup."""
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g21_report_qualification as q
from g21_report_qualification import ps
from g21_fixture_storage import Diagnostic

SECURITY = set("owner_sid dacl_present protected single_ace allow explicit size full_access trustee".split())


def fixed_drive(acl, parent):
    drive_type = acl.k.GetDriveTypeW
    drive_type.argtypes, drive_type.restype = [W.LPCWSTR], W.UINT
    ps.need(re.fullmatch(r"[a-zA-Z]:", parent.drive) and drive_type(parent.anchor) == 3,
            "HOLD_LOCAL_DRIVE")


def exclusive_read(acl, path):
    # OPEN_EXISTING with no sharing after all creators and readers have closed.
    handle = acl.create(str(path), 0x80000000, 0, None, 3, 0x80, None)
    ps.need(handle not in (None, C.c_void_p(-1).value), "HOLD_OPEN_HANDLE")
    ps.need(acl.close(handle), "HOLD_HANDLE_RELEASE")


def exact_fixture(envelope):
    def serialize(value):
        return (json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, indent=2)+"\n").encode()
    expected = serialize(q.fixture())
    ps.need(serialize(envelope) == expected, "HOLD_NON_FIXTURE")
    return expected


def contents(folder, names):
    ps.safe_chain(folder)
    with os.scandir(folder) as entries:
        pending = set(names)
        for entry in entries:
            ps.need(entry.name in pending, "HOLD_EXTRA")
            pending.remove(entry.name)
        ps.need(not pending, "HOLD_MISSING")


class PrivateFixture:
    """Only the empty-directory interface required by the pinned ReportPublisher."""
    creator = True
    lock_fd = None

    def __init__(self):
        env = os.environ
        run = env["GITHUB_RUN_ID"]
        ps.need(env["G211R_HOST"] == "github-hosted" and env["GITHUB_RUN_ATTEMPT"] == "1"
                and env["GITHUB_REF"] == "refs/heads/the-impossible-dreams-about-me"
                and env["GITHUB_REPOSITORY"] == "AcoBenny/BCE-Studio"
                and re.fullmatch(r"[1-9][0-9]{0,19}", run), "HOLD_JOB")
        parent = Path(env["RUNNER_TEMP"])
        ps.safe_chain(parent)
        ps.need(parent.is_dir() and not any(
            part.casefold().startswith(("g211r-policy-", "g211r-retained-", "g211r-fixture-",
                                        "bce-genesis-harness-")) or part.casefold() == "policy"
            for part in parent.parts), "HOLD_PRODUCT_PARENT")
        self.acl = ps.PolicyACL()
        fixed_drive(self.acl, parent)
        self.root = parent/("G211R-fixture-" + run)
        self.path = self.root/"candidate"
        self.control = self.root/"control"
        self.collision = self.root/"collision"
        self.ids = {parent: self.acl.identity(parent)[:2]}
        for folder in (self.root, self.path, self.control):
            self.acl.create_private(folder)
            self.ids[folder] = self.acl.identity(folder)[:2]
            contents(folder, ())
        self.directory = self.ids[self.path]
        self.inventory(0)

    def verify(self, final=False):
        parent = self.root.parent
        for folder, identity in self.ids.items():
            ps.safe_chain(folder)
            ps.need(identity[1] and self.acl.identity(folder)[:2] == identity
                    and identity[0] == self.directory[0], "HOLD_DIRECTORY_CHANGED")
            if folder != parent:
                self.acl.verify(folder, True)
        ps.need(self.path == self.root/"candidate" and self.control == self.root/"control"
                and self.collision == self.root/"collision" and self.root in self.ids
                and len(set(self.ids.values())) == len(self.ids), "HOLD_SCOPE")
        contents(self.root, ("candidate","control","collision") if final else ("candidate","control"))

    def inventory(self, count):
        self.verify()
        ps.need(count == 0, "HOLD_POLICY_ACCESS")
        return ps.Store.inventory(self, 0)

    def write(self, observer, envelope, folder, publisher=None):
        exact_fixture(envelope)
        ps.need(folder == (self.control if publisher is None else self.path)
                and (publisher is None or publisher.store is self), "HOLD_DESTINATION")
        self.inventory(0)
        contents(folder, ())
        fn = ps.product.export.export_report if publisher is None else publisher.export_report
        return observer.write(fn, envelope, folder)


class Qualification(q.Qualification):
    def __init__(self):
        super().__init__()
        self.stage = "host_guard"
        self.diagnostic = Diagnostic()

    def execute(self):
        ps.need(os.name == "nt" and sys.version_info[:2] == (3,12), "HOLD_HOST")
        self.advance("local_private_directories")
        scope = PrivateFixture()
        self.advance("single_discovery")
        self.diagnostic.collect(scope.path)
        self.advance("mutation_guard")
        sys.addaudithook(q.owner.diagnostic.deny_mutation)
        self.compare(scope)

    def compare(self, scope):
        self.advance("native_volume_match")
        self.diagnostic.require_local_identity()
        self.advance("isolated_test_only")
        acl = scope.acl
        scope.inventory(0)
        envelope = q.fixture()
        expected = exact_fixture(envelope)
        self.advance("original_visibility")
        original = q.Visibility()
        baseline = scope.write(original, envelope, scope.control)
        self.original["visible"] = original.visible
        ps.need(original.visible == dict(empty=True, writer_return=True), "HOLD_CONTROL")
        self.advance("original_characterization")
        # Characterize inherited/default security as a negative control only.
        # Its bytes never supply candidate input or the expected digest.
        security, raw = q.inspect_fixture(acl, baseline, envelope, original.open_id)
        self.original.update(security=security, admitted=False)
        ps.need(raw == expected and set(security) == SECURITY
                and all(security[k] for k in SECURITY - {"owner_sid","protected","explicit"}),
                "HOLD_CONTROL_ACCESS")
        contents(scope.control, (baseline.name,))
        self.advance("candidate_export")
        observer = q.Visibility()
        publisher = ps.ReportPublisher(scope)
        try:
            target = scope.write(observer, envelope, scope.path, publisher)
        except Exception:
            self.stage = publisher.phase
            self.candidate["security_before"] = publisher.checks
            raise
        self.candidate.update(visible=observer.visible, security_before=publisher.checks)
        self.advance("atomic_handle_publication")
        ps.need(observer.visible == dict(empty=False, writer_return=False)
                and publisher.published and publisher.synced and publisher.fd is None
                and target.exists() and not publisher.stage.exists()
                and publisher.created[0] == scope.directory[0], "HOLD_ATOMIC")
        self.advance("stable_identity_acl_digest_bytes")
        after, actual = q.inspect_fixture(acl, target, envelope, observer.open_id)
        self.candidate["security_after"] = after
        ps.need(actual == expected and after == publisher.checks and set(after) == SECURITY
                and all(after.values()), "HOLD_CUSTODY")
        self.advance("collision_no_replace")
        scope.verify()
        q.collision(acl, scope.collision)
        scope.ids[scope.collision] = acl.identity(scope.collision)[:2]
        self.advance("exact_inventory")
        scope.verify(final=True)
        contents(scope.control, (baseline.name,))
        contents(scope.path, (target.name,))
        contents(scope.collision, ("test-only.occupied","test-only.part"))
        acl.verify(target, False)
        ps.need(ps.read_entry(target, acl, ps.product.export.MAX_REPORT) == (expected,publisher.record)
                and q.inspect_fixture(acl, baseline, envelope, original.open_id) == (security, expected),
                "HOLD_FINAL")
        occupied, part = scope.collision/"test-only.occupied", scope.collision/"test-only.part"
        for path in (occupied, part):
            acl.verify(path, False)
        ps.need(ps.signature(part.lstat())[2] == 0 and ps.read_entry(occupied, acl, 8)[0] == b"occupied",
                "HOLD_NEGATIVE_CONTROL")
        self.advance("exclusive_reopen_and_close")
        for path in (baseline, target, occupied, part):
            exclusive_read(acl, path)
        self.advance("NONE")

    def results(self):
        return dict(STORAGE_DIAGNOSTIC=self.diagnostic.result, REPORT_FIXTURE=self.receipt(),
                    PRODUCT_STORAGE_ELIGIBILITY=self.diagnostic.eligibility(),
                    FULL_LIFECYCLE=dict(decision="HOLD", observation="HOLD", retention="HOLD",
                                        inference="HOLD", native_cancellation="HOLD"))


if __name__ == "__main__":
    qualification = Qualification()
    try:
        qualification.execute()
    except Exception:
        pass  # Only the bounded stage and evidence fields may leave this process.
    print("G211R_INDEPENDENT " + json.dumps(qualification.results(), sort_keys=True, separators=(",",":")),
          flush=True)
    raise SystemExit(0 if qualification.stage == "NONE" else 2)
