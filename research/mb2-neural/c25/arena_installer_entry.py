"""Experimental Arena-only frozen installer entry (no legacy C25 CLI dispatch).

The package operator supplies the independently obtained manifest digest.
No automatic download, model handling, legacy fallback, or release approval.
"""
import argparse
import ctypes
import os
from pathlib import Path
import tempfile
import uuid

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
    for action in ("verify", "center-probe", "center", "diagnose", "uninstall"):
        command = sub.add_parser(action)
        command.add_argument("--digest", required=True)
        command.add_argument("--version", required=True)
        if action=="diagnose": command.add_argument("--report",type=Path)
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
    # PyInstaller changes the process DLL search directory. External runtime and
    # system PowerShell must not inherit the frozen bundle DLL search path.
    if getattr(__import__("sys"), "frozen", False):
        core.require(ctypes.windll.kernel32.SetDllDirectoryW(None), "reset child DLL search path")
    root = local / "BCE-Studio-Arena-Application"
    workspace = local / "BCE-Studio-Arena-Workspace"
    common = ["--root", str(root), "--workspace", str(workspace),
              "--version", args.version, "--digest", args.digest,
              "--python-rel", "runtime/python.exe", "--launcher-rel", "app/launch.py",
              "--cli-rel", "installer/installer_cli.py", "--engine", "native"]
    if args.action == "diagnose":
        core.safe_dir(workspace)
        report=args.report or local/("BCE-Diagnostic-"+uuid.uuid4().hex+".zip")
        print("BCE diagnostic report: "+str(report),flush=True)
        return cli.main(["diagnose",*common,"--report",str(report)])
    if args.action != "setup":
        core.safe_dir(workspace)
        return cli.main([args.action, *common])
    payload = core.safe_dir(args.payload)
    manifest = args.manifest.absolute()
    core.require(core.no_link(manifest).st_size <= core.MAX_MANIFEST, "manifest size")
    obj = core.parse_manifest(manifest.read_bytes(), args.digest)
    core.require(obj["version"] == args.version, "candidate version mismatch")
    core.require(not payload.is_relative_to(root) and not root.is_relative_to(payload)
                 and not payload.is_relative_to(workspace) and not workspace.is_relative_to(payload),
                 "payload overlaps owned roots")
    if not os.path.lexists(workspace):
        workspace.mkdir()
    core.safe_dir(workspace)
    # Exact admitted Native readiness is mandatory; Reference remains explicit in Center.
    return cli.main(["setup", *common, "--source", str(payload), "--manifest", str(manifest)])


if __name__ == "__main__":
    raise SystemExit(main())
