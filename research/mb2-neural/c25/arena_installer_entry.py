"""Experimental Arena-only frozen installer entry (no legacy C25 CLI dispatch).

The package operator supplies the independently obtained manifest digest.
No automatic download, model handling, legacy fallback, or release approval.
"""
import argparse
import ctypes
import json
import sys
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
    guided = sub.add_parser("guided")
    guided.add_argument("--version", required=True)
    guided.add_argument("--digest", required=True)
    guided.add_argument("--intent", choices=("setup", "center", "uninstall"))
    args = parser.parse_args(argv)
    # The package descriptor is a consistency pin shipped inside the externally
    # verified ZIP, not independent evidence and never a digest of local manifest.
    bundle = Path(sys.executable).parent if getattr(sys, "frozen", False) else None
    if args.action is None and bundle is not None:
        descriptor = bundle / "bce-launch.json"
        if os.path.lexists(descriptor):
            core.require(core.no_link(descriptor).st_size <= 1024, "package descriptor size")
            config = json.loads(descriptor.read_bytes())
            core.require(type(config) is dict and set(config) == {"version", "digest"}, "package descriptor schema")
            args = parser.parse_args(["guided", "--version", config["version"], "--digest", config["digest"]])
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
    if args.action == "guided":
        core.require(bundle is not None, "guided entry requires packaged executable")
        def dispatch(action, report, stop):
            extra = []
            if action in ("setup", "recover"):
                report("progress", "Checking package identity")
                payload = core.safe_dir(bundle / "payload")
                manifest = bundle / "manifest.json"
                core.require(core.no_link(manifest).st_size <= core.MAX_MANIFEST, "manifest size")
                obj = core.parse_manifest(manifest.read_bytes(), args.digest)
                core.require(obj["version"] == args.version, "version mismatch")
                core.require(not payload.is_relative_to(root) and not root.is_relative_to(payload)
                             and not payload.is_relative_to(workspace) and not workspace.is_relative_to(payload),
                             "payload overlaps owned roots")
                if not os.path.lexists(workspace):
                    workspace.mkdir()
                extra = ["--source", str(payload), "--manifest", str(manifest)]
            core.safe_dir(workspace)
            return cli.main([action, *common, *extra], report=report, stop=stop, visual=True)
        suggestion = {"setup":"Install BCE Studio from this verified package.",
                      "center":"Open the installed BCE Studio.",
                      "uninstall":"Uninstall this verified version; workspace is preserved."}.get(args.intent)
        if suggestion is None:
            suggestion = ("Installation files detected. Choose Open or Verify; integrity is checked before launch."
                          if os.path.lexists(root) else "No application root detected. Choose Install to begin.")
        return installer_ui.run_guided(dispatch, actions=("setup", "center", "recover", "verify", "uninstall"),
                                       verify_archive=True, preferred=suggestion)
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
    try:
        raise SystemExit(main())
    except (ValueError, OSError, RuntimeError, TypeError) as exc:
        if len(sys.argv) == 1 or sys.argv[1] == "guided":
            import tkinter as tk
            from tkinter import messagebox
            window = tk.Tk()
            window.withdraw()
            messagebox.showerror("BCE Studio could not start", str(exc), parent=window)
            window.destroy()
            raise SystemExit(1)
        raise
