"""One isolated original/candidate fixture comparison. Never create measured history."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import g21_owned_lock as owner
from g21_owned_lock import ps

SCHEMA = "BCE-G211R-EXPORT-TEST-ONLY-1"


def fixture():
    body = dict(schema=SCHEMA, origin="TEST_FIXTURE_NO_INFERENCE", test_only=True,
                authority=False, policy_promotion=False)
    return dict(report=body, sha256=ps.product.h.identity(body))


class Visibility:
    """Observe the original exporter's open and return boundaries without altering writes."""
    def __init__(self):
        self.open_id = None
        self.visible = {}

    def trace(self, frame, event, arg):
        if frame.f_code is not ps.product.export.export_report.__code__:
            return None
        v = frame.f_locals
        if event == "line" and "fd" in v and self.open_id is None:
            st = ps.signature(os.fstat(v["fd"]))
            ps.need(st[2] == 0, "HOLD_EXPORT_OPEN")
            self.open_id = st[:2]
            self.visible["empty"] = v["path"].exists()
        if event == "return" and arg is not None:
            self.visible["writer_return"] = arg.exists()
        return self.trace

    def write(self, fn, envelope, folder):
        ps.need(sys.gettrace() is None and sys.getprofile() is None, "HOLD_TRACE")
        try:
            sys.settrace(self.trace)
            target = fn(envelope, folder)
        finally:
            sys.settrace(None)
        ps.need(self.open_id and set(self.visible) == {"empty","writer_return"}
                and target.parent == folder and ps.REPORT.fullmatch(target.name), "HOLD_VISIBILITY")
        return target


def inspect_fixture(acl, path, envelope, initial):
    # The control may lack an explicit owner. Read only the bounded, non-secret test
    # object we just created. Never admit a control file through Store.snapshot.
    ps.safe_chain(path)
    before = ps.signature(path.lstat())
    ps.need(before[:2] == initial and 0 < before[2] <= ps.product.export.MAX_REPORT,
            "HOLD_FIXTURE_IDENTITY")
    with path.open("rb") as stream:
        fd = stream.fileno()
        ps.need(ps.signature(os.fstat(fd)) == before, "HOLD_FIXTURE_HANDLE")
        checks = acl.report_security(fd)
        raw = stream.read(ps.product.export.MAX_REPORT+1)
        ps.need(len(raw) == before[2] and ps.signature(os.fstat(fd)) == before,
                "HOLD_FIXTURE_READ")
    ps.need(ps.signature(path.lstat()) == before, "HOLD_FIXTURE_PATH")
    ps.validate_envelope(raw, envelope)
    ps.need(envelope == fixture(), "HOLD_FIXTURE_CHANGED")
    return checks, raw


def collision(acl, folder):
    # Both files belong to this negative control, outside the policy store.
    acl.create_private(folder)
    target, stage = folder/"test-only.occupied", folder/"test-only.part"
    fd = acl.create_report(target)
    try:
        ps.need(os.write(fd,b"occupied") == 8, "HOLD_SENTINEL")
        os.fsync(fd)
    finally:
        os.close(fd)
    before = ps.read_entry(target,acl,8)
    fd = acl.create_report(stage)
    try:
        original = ps.signature(os.fstat(fd))
        try:
            acl.publish_report(fd,target)
        except FileExistsError:
            ps.need(ps.signature(os.fstat(fd)) == original, "HOLD_COLLISION_STAGE")
        else:
            raise ValueError("HOLD_OVERWRITE")
    finally:
        os.close(fd)
    acl.verify(target,False)
    ps.need(ps.read_entry(target,acl,8) == before and ps.signature(stage.lstat()) == original,
            "HOLD_COLLISION_CHANGED")


class Qualification:
    def __init__(self):
        self.stage = "scope_ssd"
        self.checks = []
        self.original = {}
        self.candidate = {}

    def advance(self, stage):
        self.checks.append(self.stage)
        self.stage = stage

    def execute(self):
        store, _ = owner.private_scope()
        sys.addaudithook(owner.diagnostic.deny_mutation)
        acl = store.acl
        control = store.root/"report-control"
        acl.create_private(control)
        envelope = fixture()
        self.advance("original_fixture")
        observer = Visibility()
        baseline = observer.write(ps.product.export.export_report, envelope, control)
        self.original["visible"] = observer.visible
        self.advance("original_stable_digest")
        security, expected = inspect_fixture(acl,baseline,envelope,observer.open_id)
        self.original["security"] = security
        self.advance("candidate_export")
        observer = Visibility()
        publisher = ps.ReportPublisher(store)
        try:
            target = observer.write(publisher.export_report, envelope, store.path)
        except Exception:
            self.stage = publisher.phase
            self.candidate["security_before"] = publisher.checks
            raise
        self.candidate["visible"] = observer.visible
        self.candidate["security_before"] = publisher.checks
        self.advance("atomic_visibility")
        ps.need(observer.visible == {"empty":False,"writer_return":False}
                and publisher.published and publisher.synced and publisher.fd is None
                and target.exists() and not publisher.stage.exists(), "HOLD_ATOMIC")
        self.advance("candidate_stable_digest")
        security, actual = inspect_fixture(acl,target,envelope,observer.open_id)
        self.candidate["security_after"] = security
        ps.need(actual == expected and security == publisher.checks
                and len(security) == 9 and all(security.values()), "HOLD_REPORT_CUSTODY")
        self.advance("no_replace")
        collision(acl,store.root/"report-collision")
        self.advance("final_inventory")
        acl.verify(store.path,True)
        acl.verify(target,False)
        ps.need(list(store.path.iterdir()) == [target] and store.acl.identity(store.path)[:2] == store.directory
                and ps.read_entry(target,acl,ps.product.export.MAX_REPORT) == (expected,publisher.record),
                "HOLD_FINAL")
        self.advance("NONE")

    def receipt(self):
        return dict(decision="PASS_REPORT_FIXTURE_ONLY" if self.stage == "NONE" else "HOLD",
                    fixture=SCHEMA, checks=self.checks, first_failure=self.stage,
                    original=self.original, candidate=self.candidate)


if __name__ == "__main__":
    q = Qualification()
    try:
        q.execute()
    except Exception:
        pass  # Only bounded labels and predicate booleans may leave the job.
    print("G211R_REPORT " + json.dumps(q.receipt(),sort_keys=True,separators=(",",":")),flush=True)
    raise SystemExit(0 if q.stage == "NONE" else 2)
