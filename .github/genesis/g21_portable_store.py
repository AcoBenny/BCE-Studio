"""One held lock per turn, exact persistent deltas and no policy promotion."""
from contextlib import contextmanager
import json
import os
from types import SimpleNamespace

import g21_policy_store as ps
from g21_portable_scope import LIMIT, names, canonical
from portable_manifest import need, unique

pilot = ps.product.pilot
MAX = ps.product.export.MAX_REPORT


class NoRemoval:
    """The original _locked checks stage.lstat then might call unlink."""
    def __init__(self, path):
        self.path = path

    def lstat(self):
        self.path.lstat()
        raise ValueError("HOLD_FOREIGN_STAGE")

    def unlink(self):
        raise ValueError("HOLD_FOREIGN_STAGE")


class Publisher(ps.ReportPublisher):
    def __init__(self, store):
        # The portable owner may publish into a registered, nonempty inventory.
        self.store, self.acl, self.path = store, store.acl, store.path
        self.fd = self.target = self.stage = self.record = None
        self.synced = self.published = False
        self.checks = {}
        self.phase = "writer"

    def export_report(self, envelope, folder):
        need(folder == self.path and self.target is None, "HOLD_REPORT_SCOPE")
        self.store.unchanged()
        expected = set(self.store.before["reports"]) | {ps.LOCK}
        io = SimpleNamespace(O_WRONLY=os.O_WRONLY, O_CREAT=os.O_CREAT, O_EXCL=os.O_EXCL,
                             O_BINARY=getattr(os,"O_BINARY",0), fdopen=os.fdopen,
                             open=self.open_stage, fsync=self.sync)
        try:
            target = ps.isolated(ps.product.export.export_report, os=io)(envelope, folder)
            need(self.synced and target == self.target, "HOLD_REPORT_SYNC")
            raw = self.verify_stage(envelope, expected)
            self.acl.publish_report(self.fd, target)
            self.published = True
        finally:
            if self.fd is not None:
                fd, self.fd = self.fd, None
                os.close(fd)
        self.acl.verify(target, False)
        data, self.record = ps.read_entry(target, self.acl, MAX)
        need(data == raw and self.record[0][:2] == self.created[:2], "HOLD_REPORT_PUBLISHED")
        return target


def report_row(result):
    fields = ("model_sha256", "map_sha256", "runtime_sha256", "strategy_sha256",
              "hardware_sha256", "volume_sha256", "role", "load_ms", "wall_us", "memory",
              "resource_scope", "release")
    return dict({k:result[k] for k in fields}, schema="BCE-ANN-MEASURED-OBSERVATION-1",
                origin="MEASURED_NOT_EQUIVALENCE", authority=False, policy_promotion=False,
                tokens={k:result["completion"][k] for k in ("tokens_predicted","tokens_evaluated")})


class Store:
    def __init__(self, scope):
        self.scope, self.acl, self.path = scope, scope.acl, scope.policy
        self.directory = self.acl.identity(self.path)[:2]
        self.fd = None
        self.unchanged()

    def scan(self):
        self.scope.layout()
        need(self.acl.identity(self.path)[:2] == self.directory, "HOLD_POLICY_DIRECTORY")
        listed = names(self.path, LIMIT+1)
        need(ps.LOCK in listed, "HOLD_MISSING_LOCK")
        path = self.path / ps.LOCK
        self.acl.verify(path, False)
        sig = ps.signature(path.lstat())
        if self.fd is not None:
            need(ps.signature(os.fstat(self.fd)) == sig, "HOLD_LOCK_CHANGED")
        if sig[2]:
            raw, rec = ps.read_entry(path, self.acl, 1)
            need(raw == b"0" and rec[0] == sig, "HOLD_LOCK_BYTE")
        reports = {}
        for name in sorted(listed - {ps.LOCK}):
            need(ps.REPORT.fullmatch(name), "HOLD_FOREIGN_DATA")
            report = self.path/name
            self.acl.verify(report, False)
            raw, (identity, digest) = ps.read_entry(report, self.acl, MAX)
            envelope = json.loads(raw, object_pairs_hook=unique)
            row = envelope["report"]
            ps.validate_envelope(raw, envelope)
            need(row["schema"] == "BCE-ANN-MEASURED-OBSERVATION-1"
                 and row["origin"] == "MEASURED_NOT_EQUIVALENCE" and row["authority"] is False
                 and row["policy_promotion"] is False and row["release"] == "OWNED_JOB_EXIT"
                 and row["role"] == "Rapid" and row["volume_sha256"] == self.scope.volume
                 and row["runtime_sha256"] == pilot.real.SERVER_SHA, "HOLD_REPORT_SCOPE")
            reports[name] = [*identity, digest.hex()]
        need(names(self.path, LIMIT+1) == listed and ps.signature(path.lstat()) == sig,
             "HOLD_STORE_CHANGED")
        return dict(lock=list(sig[:3]), reports=reports)

    def unchanged(self):
        self.scope.check()
        need(self.scan() == self.scope.expected, "HOLD_STORE_CONTINUITY")

    def begin(self):
        need(self.fd is None, "HOLD_LOCK_BUSY")
        self.unchanged()
        self.before = self.scope.expected
        need(len(self.before["reports"]) < LIMIT, "HOLD_REPORT_QUOTA")
        self.fd = self.acl.read_fd(self.path/ps.LOCK)
        self.lookup_result = self.published = None
        try:
            self.unchanged()
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.fd is not None:
            fd, self.fd = self.fd, None
            os.close(fd)

    def lookup(self, plan, store, hardware, volume, sample, *, cpu_only):
        need(cpu_only is True and store == self.path and self.fd is not None
             and self.lookup_result is None and volume == self.scope.volume, "HOLD_LOOKUP_SCOPE")
        self.unchanged()
        observed = []
        owner = self

        class ReadOnlyMemory(pilot.pm.PolicyMemory):
            @contextmanager
            def _locked(memory):
                need(memory.folder == owner.path.resolve(strict=True), "HOLD_MEMORY_SCOPE")
                memory.stage = NoRemoval(memory.stage)
                # No snapshot was enrolled. Refuse a racing snapshot before the
                # original reader could consume any bytes of an unowned file.
                memory.path = NoRemoval(memory.path)
                owner.unchanged()
                with super()._locked():
                    yield

            def lookup(memory, *args):
                result = super().lookup(*args)
                observed.append(result)
                return result

        boundary = SimpleNamespace(PolicyMemory=ReadOnlyMemory, binding=pilot.pm.binding)
        result = ps.isolated(pilot.lookup_policy, pm=boundary)(
            plan, store, hardware, volume, sample, cpu_only=True)
        need(len(observed) == 1 and observed[0]["status"] == result["status"] == "MISS"
             and observed[0]["entry"] is None and observed[0]["tier"] == "EMPTY"
             and observed[0]["strategy_sha256"] == result["strategy_sha256"]
             and result["storage_verified"] is True and result["medium"] == "SSD"
             and result["identity_present"] is True and result["writes"] == 0
             and result["authority"] is False and result["history"].get("partial") is False
             and result["history"]["authority"] is False and result["history"]["promotion"] is False
             and result["history"]["status"] in ("NO_MEASURED_HISTORY", "ADVISORY_MEASURED_HISTORY"),
             "HOLD_PORTABLE_LOOKUP")
        now = self.scan()
        need(now == dict(self.before, lock=[*self.before["lock"][:2], 1]), "HOLD_LOCK_TRANSITION")
        if now != self.before:
            self.scope.commit(now)
            self.before = now
        self.unchanged()
        self.lookup_result = result
        return result

    def observe(self, original, config, result):
        need(original is ps.product.Controller._observe and config["policy"] == self.path
             and self.lookup_result is not None and result["policy"] is self.lookup_result
             and result["volume_sha256"] == self.scope.volume and self.published is None,
             "HOLD_OBSERVATION_SCOPE")
        publisher = Publisher(self)
        status = ps.isolated(original, export=publisher)(config, result)
        need(status == "OBSERVATION_SAVED_NOT_PROMOTED" and publisher.published
             and publisher.synced and publisher.fd is None, "HOLD_PUBLICATION")
        row = report_row(result)
        raw, rec = ps.read_entry(publisher.target, self.acl, MAX)
        expected = dict(report=row, sha256=ps.product.h.identity(row))
        ps.validate_envelope(raw, expected)
        need(rec == publisher.record and canonical(json.loads(raw)) == canonical(expected),
             "HOLD_OBSERVATION_BINDING")
        history = pilot.observations.baseline(self.path, row)
        need(history["status"] == "ADVISORY_MEASURED_HISTORY" and history["count"] > 0
             and not history["partial"] and history["authority"] is False, "HOLD_HISTORY")
        self.published = publisher.target.name, [*rec[0], rec[1].hex()]
        return status

    def finish(self, completed):
        self.scope.check()
        expected = self.before
        need((self.published is not None) == completed, "HOLD_REPORT_DELTA")
        if completed:
            name, record = self.published
            need(name not in expected["reports"] and self.lookup_result is not None, "HOLD_DUPLICATE")
            expected = dict(expected, reports={**expected["reports"], name:record})
        need(self.scan() == expected, "HOLD_RETENTION")
        if completed:
            self.scope.commit(expected)
        self.unchanged()
