"""Experimental Arena-only frozen installer entry (no legacy C25 CLI dispatch).

The package operator supplies the independently obtained manifest digest.
No automatic download, model handling, legacy fallback, or release approval.
"""
import argparse
import os
from pathlib import Path
import tempfile

import install_core as core
import installer_cli as cli
import installer_ui
from windows_installer import native, known_folder


def main(argv=None):
    native()
    parser = argparse.ArgumentParser(description="BCE Arena experimental installer")
    sub = parser.add_subparsers(dest="action")
    sub.add_parser("ui")
    sub.add_parser("probe")
    setup = sub.add_parser("setup")
    setup.add_argument("--payload", required=True, type=Path)
    setup.add_argument("--manifest", required=True, type=Path)
    setup.add_argument("--digest", required=True)
    setup.add_argument("--version", required=True)
    args = parser.parse_args(argv)
    if args.action == "probe":
        with tempfile.TemporaryDirectory(prefix="bce-arena-wrapper-probe-") as tmp:
            return installer_ui.run(Path(tmp), probe=True)
    local = known_folder("F1B32785-6FBA-4FCF-9D55-7B8E7F157091")
    if args.action in (None, "ui"):
        return installer_ui.run(local)
    core.require(core.sha(args.digest), "externally trusted manifest digest required")
    core.version(args.version)
    payload = core.safe_dir(args.payload)
    manifest = args.manifest.absolute()
    core.require(core.no_link(manifest).st_size <= core.MAX_MANIFEST, "manifest size")
    obj = core.parse_manifest(manifest.read_bytes(), args.digest)
    core.require(obj["version"] == args.version, "candidate version mismatch")
    root = local / "BCE-Studio-Arena-Application"
    workspace = local / "BCE-Studio-Arena-Workspace"
    core.require(not payload.is_relative_to(root) and not root.is_relative_to(payload)
                 and not payload.is_relative_to(workspace) and not workspace.is_relative_to(payload),
                 "payload overlaps owned roots")
    if not os.path.lexists(workspace):
        workspace.mkdir()
    core.safe_dir(workspace)
    # This candidate ships the qualified reference route; no implicit native fallback.
    return cli.main(["setup", "--root", str(root), "--workspace", str(workspace),
                     "--version", args.version, "--digest", args.digest,
                     "--source", str(payload), "--manifest", str(manifest),
                     "--python-rel", "runtime/python.exe", "--launcher-rel", "app/launch.py",
                     "--cli-rel", "installer/installer_cli.py", "--engine", "reference"])


if __name__ == "__main__":
    raise SystemExit(main())
