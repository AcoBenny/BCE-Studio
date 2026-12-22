"""Cooperative managed Arena workspace, separate from converter and legacy HOME."""
from contextlib import contextmanager
import os
from pathlib import Path
import re

import install_core as core
import second_brain

NAME = "arena-v1"
OWNER = b"BCE-ARENA-WORKSPACE-1\n"
SESSION = b"BCE-ARENA-MANAGED-SESSION-1\n"
REVISION = re.compile(r"rev-[0-9a-f]{64}")


def exact(path, expected):
    core.require(core.no_link(path).st_size == len(expected)
                 and path.read_bytes() == expected, "unknown Arena receipt: " + path.name)


def check_entries(root):
    """Never traverse an unknown entry, a linked revision or a foreign store."""
    for child in root.iterdir():
        name = child.name
        if name in (".arena-owner", ".arena-lease", ".arena-session", "CURRENT"):
            core.no_link(child)
        elif name == "writer.lock":
            core.no_link(child, directory=True)
            core.require(not any(child.iterdir()), "nonempty writer lock; manual review")
        elif REVISION.fullmatch(name):
            core.safe_dir(child)
            core.require({p.name for p in child.iterdir()} == {"manifest.json", "store.db"},
                         "unexpected revision entries; manual review")
            for p in child.iterdir():
                core.no_link(p)
        else:
            raise ValueError("unknown Arena workspace entry; preserve: " + name)


@contextmanager
def session(workspace, protected=()):
    """Reuse C25B kernel lease and recover only our receipted empty legacy lock."""
    workspace = second_brain.external_directory(workspace)
    for path in protected:
        p = Path(path).absolute()
        core.require(not workspace.is_relative_to(p) and not p.is_relative_to(workspace),
                     "workspace overlaps application/source tree")
    root = workspace / NAME
    if not os.path.lexists(root):
        try:
            root.mkdir()
        except FileExistsError:
            pass
        else:
            core.write_new(root / ".arena-owner", OWNER)
    root = core.safe_dir(root)
    exact(root / ".arena-owner", OWNER)
    with core.lease(root / ".arena-lease"):
        check_entries(root)
        receipt, legacy = root / ".arena-session", root / "writer.lock"
        if os.path.lexists(receipt):
            exact(receipt, SESSION)
            if os.path.lexists(legacy):
                # Dedicated marker + acquired kernel lease + preceding managed
                # session receipt, not a time/PID guess or generic cleanup.
                core.no_link(legacy, directory=True)
                core.require(not any(legacy.iterdir()), "nonempty writer lock")
                legacy.rmdir()
        else:
            core.require(not os.path.lexists(legacy), "unreceipted writer lock; preserve")
            core.write_new(receipt, SESSION)
        try:
            yield root
        finally:
            # A failed/abrupt Store.close leaves receipt for the next managed
            # startup. Unknown temp directories are never auto-removed.
            if not os.path.lexists(legacy):
                exact(receipt, SESSION)
                receipt.unlink()
