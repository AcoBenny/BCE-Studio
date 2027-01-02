"""Portable CPU lock identity on the verified local-policy byte map only."""
import json

import g21_trial_delivery as parent
from g21_trial_delta import MEMORY, STORE, COLD, RESOURCE, SHA, check

CHANGED = {MEMORY, STORE, COLD, RESOURCE, "README.md"}

# CPython 3.12 Windows can report different ctimes for lstat vs fstat.
# Bind birth across views, retain each ctime for its own stability check.
LOCK = b'''def _check_lock(fd, path):
    if os.name != "nt":
        require(_ordinary(os.fstat(fd)) and _signature(os.fstat(fd)) == _signature(path.lstat())
                and os.fstat(fd).st_size <= 1, "HOLD_LOCK_FILE")
        return

    def view(st):
        birth = getattr(st, "st_birthtime_ns", None)
        require(_ordinary(st) and st.st_ino and st.st_size in (0, 1)
                and type(birth) is int and birth > 0 and type(st.st_ctime_ns) is int,
                "HOLD_LOCK_FILE")
        return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, birth), st.st_ctime_ns

    named = view(path.lstat())
    held = view(os.fstat(fd))
    require(named[0] == held[0], "HOLD_LOCK_IDENTITY")
    require(view(path.lstat()) == named and view(os.fstat(fd)) == held, "HOLD_LOCK_CHANGED")


'''

# Preserve a bounded refusal across pilot.lookup_policy's generic error handler.
# No extra lookup, no fallback on failure, no error strings or private data on the wire.
LOOKUP = b'''                try:
                    result = super().lookup(*args)
                except pilot.ERR as exc:
                    code = exc.args[0] if type(exc) is ValueError and len(exc.args) == 1 else None
                    if type(code) is not str or code not in (
                            "HOLD_LOCK_FILE", "HOLD_LOCK_IDENTITY", "HOLD_LOCK_CHANGED",
                            "HOLD_LOCK_BYTE", "HOLD_STORE_SCOPE", "HOLD_STORE_RAM",
                            "HOLD_POLICY_HARDWARE_OR_VOLUME_CHANGED", "HOLD_STORE_CONTINUITY",
                            "HOLD_FOREIGN_STAGE", "HOLD_MEMORY_SCOPE"):
                        code = "HOLD_LOOKUP_IO" if isinstance(exc, OSError) else "HOLD_LOOKUP_MEMORY"
                    failure.append(code)
                    raise'''

RECEIPT = b'''        if failure:
            raise ValueError(failure[0])
        need(result.get("status") != "HOLD_POLICY_LOOKUP", "HOLD_POLICY_LOOKUP")
        need(result.get("identity_present") is True, "HOLD_LOOKUP_VOLUME")
        need(result.get("storage_verified") is True, "HOLD_LOOKUP_ADMISSION")
        need(len(observed) == 1 and observed[0]["status"] == result["status"] == "MISS"'''


def derive(original, source):
    files = dict(original)
    raw = files.pop("manifest.json")
    check(SHA(raw) == parent.MANIFEST)
    m = json.loads(raw)
    check(m["source"] == parent.SOURCE and m["files"] == parent.delta.entries(files))

    def edit(key, old, new):
        files[key] = parent.delta.change(files[key], old, new)

    edit(MEMORY, b"def _empty():", LOCK + b"def _empty():")
    edit(MEMORY, b'''            require(_ordinary(os.fstat(fd)) and _signature(os.fstat(fd)) == _signature(self.lock_path.lstat())
                    and os.fstat(fd).st_size <= 1, "HOLD_LOCK_FILE")''',
         b"            _check_lock(fd, self.lock_path)")
    edit(STORE, b"        observed = []", b"        observed = []\n        failure = []")
    edit(STORE, b"                result = super().lookup(*args)", LOOKUP)
    edit(STORE, b'        need(len(observed) == 1 and observed[0]["status"] == result["status"] == "MISS"', RECEIPT)
    edit(STORE, b' and result["history"].get("partial") is False',
         b', "HOLD_LOOKUP_BINDING")\n        need(result["history"].get("partial") is False')
    edit(STORE, b'             "HOLD_PORTABLE_LOOKUP")', b'             "HOLD_LOOKUP_HISTORY")')
    edit("README.md", b"Only local Rapid cold CPU on the same verified SSD as private LocalAppData is eligible.",
         b"Local Rapid CPU requires the same verified volume as private LocalAppData. SSD preferred.\n"
         b"Only the typed CIM UInt16 zero exception also qualifies, with medium still UNKNOWN.")
    for target, dependency in ((COLD, MEMORY), (RESOURCE, COLD)):
        edit(target, SHA(original[dependency]).encode(), SHA(files[dependency]).encode())
    check({key for key, data in files.items() if data != original[key]} == CHANGED)
    for key in CHANGED:
        if key.endswith(".py"):
            compile(files[key], key, "exec")
    m.update(files=parent.delta.entries(files), source=source)
    files["manifest.json"] = (json.dumps(m, sort_keys=True, indent=2)+"\n").encode()
    return files
