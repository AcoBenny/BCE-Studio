"""Private per-turn custody. HTTP completion never advances this state machine."""
from portable_manifest import need

SUCCESS = "PILOT_COMPLETION_RELEASE_PASS"


class Turn:
    def __init__(self, store, streaming):
        self.store, self.streaming = store, streaming
        self.state = "ADMITTING"
        self.timeline = [self.state]
        self.task = self.cancel = self.worker = self.fence = None
        self.lookup_failed = False
        self.closed = False
        self.failed = False

    def step(self, state):
        self.state = state
        self.timeline.append(state)

    def bind(self, task, cancel, worker):
        need(self.task is None and not self.closed, "HOLD_TURN_REUSE")
        self.task, self.cancel, self.worker = task, cancel, worker

    def lookup(self, *args, **kwargs):
        self.lookup_failed = True
        need(self.task and self.state == "ADMITTING" and self.fence is not None, "HOLD_LOOKUP_ORDER")
        result = self.store.lookup(*args, **kwargs)
        self.step("LOOKUP_VERIFIED")
        self.lookup_failed = False
        return result

    def before_process(self):
        need(self.state == "LOOKUP_VERIFIED" and not self.lookup_failed
             and self.store.lookup_result is not None, "HOLD_LOOKUP_REQUIRED")
        self.store.unchanged()
        self.step("RUNNING")

    def finish(self, row, *, original_ok):
        need(not self.closed, "HOLD_REPEAT_FINALIZE")
        prior = self.state
        success = row.get("status") == SUCCESS
        cancelled = self.cancel is not None and self.cancel.is_set()
        self.step("COMPLETING" if success else "CANCELLING" if cancelled else "FAILURE")
        self.step("FINALIZING")
        try:
            self.step("VERIFY_RELEASE")
            need(original_ok and not self.lookup_failed and not self.failed, "HOLD_WORKER")
            dispatches = row.get("real_dispatches")
            if self.task is None:
                need(type(dispatches) is int and dispatches == 0 and "id" not in row,
                     "HOLD_SYNCHRONOUS_REFUSAL")
            else:
                need(row["id"] == self.task and row["streaming"] is self.streaming
                     and row["authority"] is False and row["role"] == "Rapid", "HOLD_TASK_BINDING")
                attempts = self.fence.attempts if self.fence is not None else 0
                release = row.get("release")
                if release == "NOT_STARTED":
                    need(not success and type(dispatches) is int and dispatches == 0 and attempts == 0
                         and prior in ("ADMITTING", "LOOKUP_VERIFIED"), "HOLD_NOT_STARTED")
                else:
                    need(release == "OWNED_JOB_EXIT" and prior == "RUNNING"
                         and row.get("policy") is self.store.lookup_result is not None,
                         "HOLD_RELEASE_OR_LOOKUP")
                    if success:
                        need(type(dispatches) is int and dispatches == attempts == 1
                             and row["neural_inference"] == "COMPLETION_OBSERVED"
                             and row["observation_export"] == "OBSERVATION_SAVED_NOT_PROMOTED",
                             "HOLD_COMPLETION")
                    else:
                        need(cancelled and row["status"] == "HOLD_PILOT" and "observation_export" not in row
                             and ((attempts == 1 and row.get("neural_inference") == "HOLD_UNKNOWN_EFFECT"
                                   and "real_dispatches" in row and dispatches is None)
                                  or (attempts == 0 and type(dispatches) is int and dispatches == 0)),
                             "HOLD_EFFECT")
            self.step("VERIFY_STORAGE")
            self.store.finish(success)
        finally:
            self.store.close()
        need(self.store.fd is None, "HOLD_LOCK_HANDLE")
        self.step("CUSTODY_CLOSED")
        self.closed = True
