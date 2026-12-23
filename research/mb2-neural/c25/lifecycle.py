"""Product lifecycle adapter over C25B. Cooperative local-user scope only.
Native Arena integration and shell ownership remain separate qualification gates.
"""
import os
from pathlib import Path
import install_core as core


class Lifecycle:
    def __init__(self, root, workspace):
        self.root = Path(root).absolute()
        self.workspace = core.safe_dir(workspace)
        core.safe_dir(self.root.parent)
        # Resolve existing ancestors and reject overlapping application/data trees.
        a = self.root.resolve()
        b = self.workspace.resolve()
        core.require(not a.is_relative_to(b) and not b.is_relative_to(a),
                     "workspace overlaps application root")
        if os.path.lexists(self.root):
            core.checked_root(self.root)

    def initialize(self):
        return core.init(self.root)

    def install(self, source, raw, expected, launch_check, *, report=None, cancelled=lambda: False):
        report = report or (lambda kind, message: None)
        manifest = core.parse_manifest(raw, expected)
        ver = manifest["version"]
        root = core.checked_root(self.root)
        dest = root / "versions" / ver
        if os.path.lexists(dest):
            # Resume after publication, never adopt a different package.
            report("progress", "Verifying existing version")
            core.verify_installed(root, ver, expected)
        else:
            report("progress", "Verifying source and staging payload")
            core.stage(root, source, raw, expected, cancelled=cancelled,
                       progress=lambda done, total: report("copy", (done, total)))
        core.require(not cancelled(), "cancelled before activation")
        report("progress", "Verifying staged version and testing Native startup")
        return core.activate(root, ver, expected, launch_check)

    def verify(self, ver, expected):
        with core.locked(self.root) as root:
            return core.verify_installed(root, ver, expected)[0]

    def uninstall(self, ver, expected):
        # C25B receipt persists across interrupted removal. An intervening
        # activation is rejected by uninstall_inactive under its own lease.
        core.version(ver)
        core.require(core.sha(expected), "invalid trusted digest")
        current = core.active(self.root)
        if current and current["version"].casefold() == ver.casefold():
            core.deactivate(self.root, ver, expected)
        core.uninstall_inactive(self.root, ver, expected)

    def launch(self, ver, expected, launch_check):
        # Do not silently switch active version or fall back to another engine.
        with core.locked(self.root) as root:
            core.require(core.active(root) == {"version": ver,
                         "manifest_sha256": expected}, "active identity mismatch")
            directory, _ = core.verify_installed(root, ver, expected)
            core.require(launch_check(directory / "payload") is True,
                         "launch readiness failed")
            core.verify_installed(root, ver, expected)
