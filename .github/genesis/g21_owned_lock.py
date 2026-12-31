"""One real model-free Windows lock cycle for the explicit-owner candidate."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g21_lock_diagnostic as diagnostic
from g21_lock_diagnostic import ps, pm

# The unchanged observer must witness every original post-unlock predicate.
EXPECTED = (
    "directory.type directory.security_info directory.protected_dacl directory.owner_sid "
    "directory.ace_count directory.ace_read directory.ace_access directory.identity "
    "inventory.name inventory.lock path_before.ordinary lock.size lock.security_info "
    "lock.dacl_present lock.owner_sid lock.ace_count lock.ace_read lock.ace_access "
    "handle_before.ordinary handle_before.identity handle_after.ordinary handle_after.identity "
    "path_after.ordinary path_after.identity lock.byte"
).split()


def require_trace(observer):
    result = observer.result(None)
    ps.need(result["decision"] == "NOT_REPRODUCED" and result["error"] == "NONE"
            and result["passed"] == EXPECTED, "HOLD_LOCK_TRACE")


def private_scope():
    env = os.environ
    run = env["GITHUB_RUN_ID"]
    ps.need(os.name == "nt" and sys.version_info[:2] == (3,12)
            and env["G211R_HOST"] == "github-hosted" and env["GITHUB_RUN_ATTEMPT"] == "1"
            and env["GITHUB_REF"] == "refs/heads/the-impossible-dreams-about-me"
            and env["GITHUB_REPOSITORY"] == "AcoBenny/BCE-Studio"
            and run.isascii() and run.isdigit() and 1 <= len(run) <= 20
            and pm is ps.product.pilot.pm, "HOLD_SCOPE")
    root = Path(env["RUNNER_TEMP"])/("G211R-policy-"+run)
    acl = ps.PolicyACL()
    acl.create_private(root)
    state = root/"state"
    state.mkdir()
    workspace = acl.new_root(state)/"workspace"
    workspace.mkdir()
    store = ps.Store(workspace, create=True)
    return store, ps.require_ssd(store.path, root)


def refuse_existing(store):
    # Negative control on our own empty file. Never touch another session.
    before = store.check_lock(0)
    try:
        extra = store.acl.create_empty_lock(store.path)
    except FileExistsError:
        ps.need(before == store.check_lock(0), "HOLD_EXISTING_CHANGED")
    else:
        os.close(extra)
        raise ValueError("HOLD_NOT_EXCLUSIVE")


class Qualification:
    def __init__(self):
        self.passed = []
        self.stage = "scope_ssd"
        self.observer = diagnostic.Observer()

    def advance(self, stage):
        self.passed.append(self.stage)
        self.stage = stage

    def execute(self):
        store, volume = private_scope()
        sys.addaudithook(diagnostic.deny_mutation)
        self.advance("exclusive_empty_protected")
        store.prepare_lock()
        try:
            self.advance("existing_refused_unchanged")
            refuse_existing(store)
            self.advance("bound_before_init")
            original = store.check_lock(0)
            memory = pm.PolicyMemory(store.path, volume)
            ps.need(memory.lock_path == store.path/ps.LOCK and store.check_lock(0) == original,
                    "HOLD_MEMORY_BINDING")
            self.advance("acquired_same_object")
            with memory._locked():
                # Do not read the locked byte until the original writer unlocks it.
                current = ps.signature(os.fstat(store.lock_fd))
                ps.need(current[:2] == original[:2] and current[2] == 1
                        and ps.signature(memory.lock_path.lstat())[:2] == original[:2],
                        "HOLD_LOCKED_OBJECT")
                self.advance("released")
            self.advance("original_checks")
            diagnostic.observe(store, self.observer)
            require_trace(self.observer)
            self.advance("same_object_protected_after")
            record = store.completed_lock()
            ps.need(record[0][:2] == original[:2], "HOLD_LOCK_REPLACED")
            self.advance("guard_closed")
        finally:
            store.close_lock()
        ps.need(store.lock_fd is None, "HOLD_LOCK_CLOSE")
        self.advance("final_inventory")
        store.inventory(1)
        store.acl.verify(memory.lock_path, False)
        raw, final = ps.read_entry(memory.lock_path, store.acl, 1)
        ps.need(raw == b"0" and final == record, "HOLD_FINAL_LOCK")
        self.advance("NONE")

    def receipt(self, success):
        ok = success and self.stage == "NONE" and self.observer.passed == EXPECTED
        return dict(decision="PASS_LOCK_ONLY" if ok else "HOLD", checks=self.passed,
                    predicates=self.observer.passed, first_failure=self.observer.failure or self.stage)


if __name__ == "__main__":
    q = Qualification()
    try:
        q.execute()
    except Exception:
        result = q.receipt(False)
    else:
        result = q.receipt(True)
    print("G211R_OWNED_LOCK " + json.dumps(result, sort_keys=True, separators=(",",":")), flush=True)
    raise SystemExit(0 if result["decision"] == "PASS_LOCK_ONLY" else 2)
