"""One streaming controller per private owner. Never installed on the unary candidate."""
import json
import os
from pathlib import Path
import sys
import threading

import g21_policy_store as ps
from g21_policy_store import need

LOCK_ONLY = "LOCK_ONLY"
REPORT = "LOCK_AND_REPORT"
STAGES = {"setup", "private_store", "ssd", "configured", "prepare_lock", "dispatch",
          "lookup", "lookup_lock", "report", "report_binding",
          "terminal", "lock_binding", "close_handle", "finalized", "worker"}


def send(name, data):
    # Anonymous pipe consumed by the parent. Never forward a seal to Actions.
    print("G211R_" + name + " " + json.dumps(data, separators=(",",":")), flush=True)


def protect_store(store):
    """Owner-process-only audit guard. In particular _locked must never unlink a foreign stage."""
    resolved = store.path.resolve(strict=True)
    def guard(event, args):
        if event not in ("os.remove", "os.rename", "os.rmdir", "os.chmod", "os.truncate"):
            return
        for arg in args[:2 if event == "os.rename" else 1]:
            if isinstance(arg,(str,bytes)):
                p = Path(os.fsdecode(arg))
                if p.is_relative_to(store.path) or p.is_relative_to(resolved):
                    raise PermissionError("HOLD_STORE_MUTATION")
    sys.addaudithook(guard)


def lock_only(store):
    """Independent read without adopting or reopening the creator's descriptor."""
    store.inventory(1)
    path = store.path / ps.LOCK
    store.acl.verify(path,False)
    before = ps.signature(path.lstat())
    raw, record = ps.read_entry(path,store.acl,1)
    need(raw == b"0" and record[0] == before == ps.signature(path.lstat()), "HOLD_LOCK_BYTES")
    store.acl.verify(path,False)
    store.inventory(1)
    return (record,)


def snapshot(store, mode):
    need(mode in (LOCK_ONLY,REPORT), "HOLD_MODE")
    return lock_only(store) if mode == LOCK_ONLY else store.snapshot()


class Lookup:
    """Observe the actual worker-local lookup without a second discovery or lookup."""
    def __init__(self, store, volume):
        self.store, self.volume = store, volume
        self.calls = self.lookups = 0
        self.outer = ps.product.pilot.lookup_policy.__code__
        self.inner = ps.product.pilot.pm.PolicyMemory.lookup.__code__
        self.entry = None
        self.before = self.record = self.policy = None
        self.failure = None

    def __call__(self, frame, event, result):
        if event not in ("call","return") or (frame.f_code is not self.outer and frame.f_code is not self.inner):
            return
        try:
            v = frame.f_locals
            if frame.f_code is self.inner:
                if event == "call":
                    self.lookups += 1
                    need(self.lookups == self.calls == 1 and self.before and frame.f_back.f_code is self.outer
                         and v["self"].folder == self.store.path.resolve(strict=True)
                         and v["self"].volume == self.volume and v["origin"] == "MEASURED"
                         and self.store.check_lock(0)[:2] == self.before, "HOLD_MEMORY_SCOPE")
                else:
                    need(result["status"] == "MISS" and result["authority"] is False
                         and result["tier"] == "EMPTY" and result["entry"] is None, "HOLD_MEMORY_RESULT")
                    self.entry = result
                return
            if event == "call":
                self.calls += 1
                need(self.calls == 1 and v["store"] == self.store.path and v["volume"] == self.volume
                     and v["cpu_only"] is True, "HOLD_LOOKUP_SCOPE")
                self.before = self.store.check_lock(0)[:2]
            else:
                need(self.calls == self.lookups == 1 and self.before and self.entry is v["entry"]
                     and result["status"] == "MISS" and self.entry["strategy_sha256"] == result["strategy_sha256"]
                     and result["storage_verified"] is True and result["medium"] == "SSD"
                     and result["identity_present"] is True and result["writes"] == 0
                     and result["authority"] is False, "HOLD_LOOKUP_RESULT")
                self.policy = result
                record = self.store.completed_lock()
                need(record[0][:2] == self.before, "HOLD_LOOKUP_OBJECT")
                self.record = record
        except Exception:
            self.failure = self.failure or ("lookup_lock" if self.policy is not None else "lookup")
            raise ValueError("HOLD_LOOKUP") from None

    def verified(self, task):
        return (not self.failure and self.calls == 1 and self.record is not None
                and self.policy is not None and task.get("policy") is self.policy)


def streaming_controller(base):
    need(base.__module__ == "resource_harness_endpoint" and base.__bases__ == (ps.product.Controller,),
         "HOLD_STREAM_BASE")

    class StreamController(base):
        store = None
        used = False
        finalized = False
        stage = "setup"
        report_snapshot = None
        lookup = None

        def configure(self, body, *, persist=True):
            with self.lock:
                try:
                    root, _ = ps.locations(self.workspace)
                    need(self.store is None and not persist and self.settings is None
                         and body == {"models":{"Rapid":str(root/ps.MODEL)}}, "HOLD_STREAM_CONFIG")
                    result = super().configure(body,persist=False)
                    need(result["status"] == "CONFIGURED_NOT_ADMITTED"
                         and self.config["work"] == self.workspace/"work"
                         and self.config["policy"] == self.workspace/"policy", "HOLD_STREAM_WORKSPACE")
                    self.stage = "private_store"
                    self.store = ps.Store(self.workspace,create=True)
                    protect_store(self.store)
                    self.stage = "ssd"
                    self.volume = ps.require_ssd(self.store.path,root)
                    self.config = dict(self.config,policy=ps.product.local_path(str(self.store.path),True))
                    self.stage = "configured"
                    return result
                finally:
                    send("STORE_SETUP",self.stage)

        def generate(self, body):
            with self.lock:
                need(self.stage == "configured" and not self.used and not self.busy()
                     and self.config["policy"] == self.store.path and body.get("stream") is True
                     and body.get("role") == "Rapid" and body.get("device") == "CPU"
                     and body.get("persistent") is False, "HOLD_STREAM_TURN")
                self.used = True
                self.stage = "prepare_lock"
                try:
                    self.store.prepare_lock()
                    self.stage = "dispatch"
                    return super().generate(body)
                finally:
                    # No admitted worker on a synchronous refusal. Never close its live handle.
                    if not self.busy() and not self.finalized:
                        self._finish(None, None)

        def _observe(self, config, result):
            # Only the original controller can enter here on a validated completion.
            self.stage = "report"
            try:
                need(self.lookup.verified(result) and result["volume_sha256"] == self.volume
                     and config["policy"] == self.store.path and self.report_snapshot is None
                     and self.store.completed_lock() == self.lookup.record
                     and super()._observe is ps.product.Controller._observe, "HOLD_REPORT_SCOPE")
                publisher = ps.ReportPublisher(self.store)
                outcome = ps.isolated(super()._observe, export=publisher)(config, result)
                need(outcome == "OBSERVATION_SAVED_NOT_PROMOTED", "HOLD_REPORT_EXPORT")
                self.stage = "report_binding"
                snap = self.store.snapshot(result)
                need(publisher.published and publisher.synced and publisher.fd is None
                     and snap == (self.lookup.record,publisher.target.name,publisher.record),
                     "HOLD_REPORT_BINDING")
                self.report_snapshot = snap
                return outcome
            except Exception:
                return "HOLD_STREAM_REPORT"

        def _execute(self, taskid, config, request, cancel, persistent=False):
            completed = False
            try:
                self.stage = "worker"
                need(sys.getprofile() is None and self.thread is threading.current_thread()
                     and config["policy"] == self.store.path and not persistent, "HOLD_STREAM_WORKER")
                self.lookup = Lookup(self.store, self.volume)
                self.stage = "lookup"
                sys.setprofile(self.lookup)
                try:
                    super()._execute(taskid,config,request,cancel,persistent)
                    completed = True
                finally:
                    sys.setprofile(None)
            finally:
                with self.lock:
                    self._finish(taskid if completed else None, cancel)

        def _retain(self, taskid, cancel):
            task = self.task
            need(taskid and task["id"] == taskid and self.cancel is cancel
                 and task["streaming"] and task["role"] == "Rapid" and task["authority"] is False, "HOLD_TASK_BINDING")
            if not self.lookup.verified(task):
                self.stage = self.lookup.failure or "lookup"
                raise ValueError("HOLD_LOOKUP")
            if self.stage not in ("report","report_binding"):
                self.stage = "terminal"
            need(task["release"] == "OWNED_JOB_EXIT" and not self.quarantined, "HOLD_RELEASE")
            if task["status"] == "PILOT_COMPLETION_RELEASE_PASS":
                need(self.report_snapshot and task["observation_export"] == "OBSERVATION_SAVED_NOT_PROMOTED"
                     and task["real_dispatches"] == 1 and task["neural_inference"] == "COMPLETION_OBSERVED"
                     and self.store.snapshot() == self.report_snapshot, "HOLD_REPORT")
                return REPORT, self.report_snapshot
            need(task["status"] == "HOLD_PILOT" and task["real_dispatches"] is None
                 and task["neural_inference"] == "HOLD_UNKNOWN_EFFECT" and cancel.is_set()
                 and self.report_snapshot is None and "observation_export" not in task, "HOLD_EFFECT")
            self.stage = "lock_binding"
            record = self.store.completed_lock()
            need(self.lookup.record == record and lock_only(self.store) == (record,), "HOLD_CHANGED")
            return LOCK_ONLY, (record,)

        def _finish(self, taskid, cancel):
            need(not self.finalized,"HOLD_REPEAT_FINALIZE")
            mode, seal, closed = "HOLD", None, False
            try:
                if taskid is not None:
                    mode, snap = self._retain(taskid,cancel)
                    seal = self.store.seal((mode,snap))
                    self.stage = "finalized"
            except Exception:
                mode, seal = "HOLD", None
            finally:
                try:
                    held = self.store.lock_fd is not None
                    self.store.close_lock()
                    closed = held and self.store.lock_fd is None
                    need(closed or mode == "HOLD","HOLD_NO_HANDLE")
                except Exception:
                    mode, seal, self.stage = "HOLD", None, "close_handle"
                self.finalized = True
                send("STORE_FINAL",dict(mode=mode, seal=seal, stage=self.stage, closed=closed,
                     lookup=bool(self.lookup and self.lookup.record and not self.lookup.failure)))

        def close(self):
            try:
                return super().close()  # original stop and join
            finally:
                with self.lock:
                    if self.store is not None and not self.busy():
                        self.store.close_lock()

    return StreamController
