"""C25B per-user wrapper source. Native operations require Windows x64 and a
separately built/authorized frozen wrapper; no build or installation on import.
"""
import argparse
import ctypes
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid
import install_core as core
import package_inventory as inventory
import assembly

WRAPPER = "BCE-Installer.exe"
LINK = "BCE Studio C25.lnk"
PROBE = b'{"status":"C25_STARTUP_OK"}\n'


def native():
    core.require(os.name == "nt" and platform.machine().lower() in ("amd64", "x86_64")
                 and sys.maxsize > 2**32, "native Windows x64 required")


def known_folder(guid):
    native()
    from ctypes import wintypes
    class GUID(ctypes.Structure):
        _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                    ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]
    folder = GUID.from_buffer_copy(uuid.UUID(guid).bytes_le)
    pointer = ctypes.c_void_p()
    shell = ctypes.windll.shell32
    shell.SHGetKnownFolderPath.argtypes = [ctypes.POINTER(GUID), wintypes.DWORD,
                                           wintypes.HANDLE, ctypes.POINTER(ctypes.c_void_p)]
    shell.SHGetKnownFolderPath.restype = ctypes.c_long
    ctypes.windll.ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    try:
        core.require(shell.SHGetKnownFolderPath(ctypes.byref(folder), 0, None,
                                               ctypes.byref(pointer)) == 0 and pointer.value,
                     "known folder unavailable")
        return core.safe_dir(Path(ctypes.wstring_at(pointer)))
    finally:
        if pointer.value:
            ctypes.windll.ole32.CoTaskMemFree(pointer)


def paths(local, programs):
    local, programs = core.safe_dir(local), core.safe_dir(programs)
    root = local / "BCE-Studio-Application"
    data = local / "BCE-Studio"  # existing Studio HOME contract; do not migrate
    core.require(not programs.is_relative_to(root) and not programs.is_relative_to(data),
                 "shortcut directory overlaps managed or data root")
    if os.path.lexists(data):
        core.safe_dir(data)
    if os.path.lexists(root):
        core.checked_root(root)
    return root, data, programs / LINK


def clean_env(local, system32):
    # Explicitly keep the user data location for normal launch; probe overrides it.
    env = dict(os.environ)
    for k in list(env):
        if k.upper().startswith("PYTHON") or k.upper() in ("PATH", "LOCALAPPDATA"):
            env.pop(k)
    env.update(PATH=str(system32), LOCALAPPDATA=str(local), PYTHONNOUSERSITE="1",
               HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    return env


def startup_check(payload, system32, *, run=subprocess.run):
    """No model/fixture: actual full-window startup hook, isolated empty HOME."""
    exe = payload / "BCE-Studio.exe"
    core.no_link(exe)
    with tempfile.TemporaryDirectory(prefix="bce-c25-probe-") as tmp:
        tmp = Path(tmp)
        local = tmp / "local"
        local.mkdir()
        receipt = tmp / "startup.json"
        result = run([str(exe), "--c25-startup-probe", str(receipt)], cwd=payload,
                     env=clean_env(local, system32), timeout=30, check=False)
        if result.returncode != 0 or not receipt.exists():
            return False
        return core.no_link(receipt).st_size == len(PROBE) and receipt.read_bytes() == PROBE


def ensure_wrapper(root, source, expected):
    core.require(core.sha(expected) and core.file_hash(source)[1] == expected, "wrapper identity")
    target = root / WRAPPER
    if os.path.lexists(target):
        core.require(core.file_hash(target)[1] == expected, "wrapper update requires separate review")
    else:
        stage = root / ".wrapper-pending"
        if os.path.lexists(stage):
            size, checksum = core.file_hash(stage)
            if checksum != expected:
                core.require(size < core.no_link(source).st_size, "changed wrapper staging")
                with stage.open("rb") as left, source.open("rb") as right:
                    for block in iter(lambda: left.read(1024 * 1024), b""):
                        core.require(block == right.read(len(block)), "changed wrapper staging")
            stage.unlink()
        with source.open("rb") as src, stage.open("xb") as dst:
            shutil.copyfileobj(src, dst)
            dst.flush()
            os.fsync(dst.fileno())
        core.require(core.file_hash(stage)[1] == expected, "wrapper copy mismatch")
        core.require(not os.path.lexists(target), "wrapper already exists")
        stage.rename(target)
        core.require(core.file_hash(target)[1] == expected, "wrapper publication mismatch")
    return target


def shortcut_record(root):
    p = root / "shortcut.json"
    if not os.path.lexists(p):
        return None
    core.require(core.no_link(p).st_size <= 8192, "shortcut receipt size")
    raw = p.read_bytes()
    obj = json.loads(raw)
    core.require(isinstance(obj, dict) and set(obj) == {"path", "sha256"}
                 and isinstance(obj["path"], str) and core.sha(obj["sha256"])
                 and core.canonical(obj) == raw, "shortcut receipt")
    return obj


def check_shortcut(root, link):
    record = shortcut_record(root)
    if record is None:
        core.require(not os.path.lexists(link), "unowned shortcut exists")
        return False
    core.require(record["path"] == str(link) and os.path.lexists(link)
                 and core.file_hash(link)[1] == record["sha256"], "shortcut ownership mismatch")
    return True


def ensure_shortcut(root, link, target, make_link):
    candidate = link.parent / (LINK + ".pending.lnk")
    receipt = root / "shortcut.json"
    record = shortcut_record(root)
    if record is not None and not os.path.lexists(link):
        core.require(record["path"] == str(link) and os.path.lexists(candidate)
                     and core.file_hash(candidate)[1] == record["sha256"],
                     "pending shortcut identity mismatch")
        candidate.rename(link)
        return True
    if check_shortcut(root, link):
        core.require(not os.path.lexists(candidate), "unknown pending shortcut")
        return False
    core.require(not os.path.lexists(candidate), "unreceipted shortcut; preserve for review")
    make_link(candidate, target)
    checksum = core.file_hash(candidate)[1]
    core.write_new(receipt, core.canonical({"path": str(link), "sha256": checksum}))
    core.require(not os.path.lexists(link), "unowned shortcut exists")
    candidate.rename(link)
    core.require(check_shortcut(root, link), "shortcut publication failed")
    return True


def remove_shortcut(root, link, *, resuming=False):
    record = shortcut_record(root)
    if resuming and record is not None and not os.path.lexists(link):
        core.require(record["path"] == str(link), "shortcut ownership mismatch")
        (root / "shortcut.json").unlink()
    elif check_shortcut(root, link):
        link.unlink()
        (root / "shortcut.json").unlink()


def native_link(candidate, target, system32, arguments="launch"):
    core.require(not os.path.lexists(candidate), "shortcut candidate already exists")
    native()
    # Windows component-store hardlinks are legitimate only for this exact
    # OS executable, never for manifests, payloads, roots or shortcut files.
    buf = ctypes.create_unicode_buffer(32768)
    size = ctypes.windll.kernel32.GetSystemDirectoryW(buf, len(buf))
    core.require(0 < size < len(buf) and core.safe_dir(system32) == core.safe_dir(Path(buf.value)),
                 "unexpected Windows system directory")
    powershell = core.safe_dir(system32 / "WindowsPowerShell" / "v1.0") / "powershell.exe"
    st = powershell.lstat()
    core.require(stat.S_ISREG(st.st_mode) and not getattr(st, "st_file_attributes", 0) & 0x400
                 and st.st_nlink >= 1, "unexpected system PowerShell file")
    # Paths only in environment, never interpolated into script.
    script = """$ErrorActionPreference='Stop'
$w=New-Object -ComObject WScript.Shell
$s=$w.CreateShortcut($env:BCE_LINK)
$s.TargetPath=$env:BCE_TARGET
$s.Arguments=$env:BCE_ARGUMENTS
$s.WorkingDirectory=[System.IO.Path]::GetDirectoryName($env:BCE_TARGET)
$s.Description='BCE Studio'
$s.Save()
$r=$w.CreateShortcut($env:BCE_LINK)
if ($r.TargetPath -ne $env:BCE_TARGET -or $r.Arguments -cne $env:BCE_ARGUMENTS -or $r.WorkingDirectory -ne [System.IO.Path]::GetDirectoryName($env:BCE_TARGET)) { throw 'Shortcut readback mismatch' }
"""
    run_shortcut_process(candidate, target, system32, powershell, arguments, script)


def run_shortcut_process(candidate, target, system32, powershell, arguments, script, *, run=subprocess.run):
    # COM shortcut publication must not write PowerShell caches into the
    # manifest-owned immutable payload. Previously target.parent.parent was
    # LOCALAPPDATA, which is the installed Arena payload for runtime/python.exe.
    # Only the new disposable scratch is cleaned by TemporaryDirectory.
    with tempfile.TemporaryDirectory(prefix="bce-link-") as tmp:
        scratch = core.safe_dir(Path(tmp))
        protected = (target.parent.parent if target.parent.name.casefold() == "runtime"
                     else target.parent).resolve()
        core.require(not scratch.is_relative_to(protected) and not protected.is_relative_to(scratch),
                     "shortcut scratch overlaps target tree")
        local, roaming, temp = (scratch / n for n in ("local", "roaming", "temp"))
        for directory in (local, roaming, temp):
            directory.mkdir()
        env = clean_env(local, system32)
        env.update(BCE_LINK=str(candidate), BCE_TARGET=str(target), BCE_ARGUMENTS=arguments,
                   PSModulePath=str(powershell.parent / "Modules"), APPDATA=str(roaming),
                   TEMP=str(temp), TMP=str(temp),
                   PSModuleAnalysisCachePath=str(local / "ModuleAnalysisCache"))
        run([str(powershell), "-NoProfile", "-NonInteractive", "-Command", script],
            cwd=scratch, env=env, timeout=30, check=True)


def install(root, link, source, raw, expected, wrapper, wrapper_sha, probe, make_link, *, resume=False):
    # Caller serializes the whole wrapper operation (not merely each core operation).
    manifest = core.parse_manifest(raw, expected)
    core.require(any(f["path"] == "BCE-Studio.exe" for f in manifest["files"]), "Studio missing")
    if not os.path.lexists(root):
        core.init(root)
    if resume and not os.path.lexists(root / "versions"):
        core.safe_dir(root)
        marker = root / ".bce-owner"
        core.require({p.name for p in root.iterdir()} == {".bce-owner"}
                     and core.no_link(marker).st_size == len(core.MARKER)
                     and marker.read_bytes() == core.MARKER, "unowned incomplete root")
        (root / "versions").mkdir()
    core.checked_root(root)
    core.require(not os.path.lexists(root / ".uninstall.json"), "uninstall pending")
    if not resume:
        check_shortcut(root, link)
    target = ensure_wrapper(root, wrapper, wrapper_sha)
    ver = manifest["version"]
    if resume and os.path.lexists(root / "versions" / ver):
        core.verify_installed(root, ver, expected)
        core.verify_payload(source, manifest)
    else:
        core.stage(root, source, raw, expected)
    # Stable shortcut points to wrapper, not the changing payload. Before activation
    # (including failure) it resolves only the previous verified active version.
    created = ensure_shortcut(root, link, target, make_link)
    try:
        return core.activate(root, ver, expected, probe)
    except Exception:
        if created and core.active(root) is None:
            remove_shortcut(root, link)
        raise


def launch(root, local, system32, *, popen=subprocess.Popen):
    current = core.active(root)
    core.require(current is not None, "no active version")
    directory, _ = core.verify_installed(root, current["version"], current["manifest_sha256"])
    payload = directory / "payload"
    exe = payload / "BCE-Studio.exe"
    core.no_link(exe)
    return popen([str(exe)], cwd=payload, env=clean_env(local, system32))


def uninstall(root, link, ver, expected):
    root = core.checked_root(root)
    current = core.active(root)
    identity = {"version": core.version(ver), "manifest_sha256": expected}
    core.require(core.sha(expected), "uninstall identity")
    receipt = root / ".uninstall.json"
    if os.path.lexists(receipt):
        core.require(core.no_link(receipt).st_size <= 1024, "uninstall receipt size")
        raw = receipt.read_bytes()
        intent = json.loads(raw)
        core.require(intent == {**identity, "active": True} or
                     intent == {**identity, "active": False}, "uninstall identity mismatch")
        core.require(type(intent["active"]) is bool and core.canonical(intent) == raw,
                     "uninstall receipt")
    else:
        core.verify_installed(root, ver, expected)
        if current == identity:
            check_shortcut(root, link)
        intent = {**identity, "active": current == identity}
        core.write_new(receipt, core.canonical(intent))
    if current == identity and intent["active"]:
        core.deactivate(root, ver, expected)
    core.require(core.active(root) is None or
                 core.active(root)["version"].casefold() != ver.casefold(),
                 "active version cannot be removed")
    if (os.path.lexists(root / "versions" / ver) or
            os.path.lexists(root / (".remove-" + ver + ".json"))):
        core.uninstall_inactive(root, ver, expected)
    if intent["active"]:
        core.require(core.active(root) is None, "another active version")
        remove_shortcut(root, link, resuming=True)
    receipt.unlink()


def cleanup(root, link, external_wrapper, expected):
    """Explicit last step from the separately retained, identical candidate wrapper."""
    root = core.safe_dir(root)
    external_wrapper = Path(external_wrapper).absolute()
    core.safe_dir(external_wrapper.parent)
    core.require(not external_wrapper.is_relative_to(root) and core.sha(expected)
                 and core.file_hash(external_wrapper)[1] == expected,
                 "cleanup requires identical external wrapper")
    owner = root / ".bce-owner"
    core.require(core.no_link(owner).st_size == len(core.MARKER)
                 and owner.read_bytes() == core.MARKER, "unowned application root")
    core.require({p.name for p in root.iterdir()} <= {".bce-owner", "versions", WRAPPER},
                 "unknown or pending application entries")
    core.require(not os.path.lexists(link), "shortcut still exists")
    versions = root / "versions"
    target = root / WRAPPER
    if os.path.lexists(versions):
        core.safe_dir(versions)
        core.require(not any(versions.iterdir()), "installed versions remain")
    if os.path.lexists(target):
        core.require(core.file_hash(target)[1] == expected, "wrapper identity mismatch")
        target.unlink()
    if os.path.lexists(versions):
        versions.rmdir()
    owner.unlink()
    root.rmdir()


def main(argv=None):
    native()
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["--arena-ui-probe"]:
        from installer_ui import run
        with tempfile.TemporaryDirectory(prefix="bce-arena-installer-probe-") as tmp:
            return run(Path(tmp), probe=True)
    if not argv or argv == ["arena-ui"]:
        # Arena has a distinct application/data root. Existing C25 commands
        # and their frozen GUI candidate contract remain unchanged.
        from installer_ui import run
        local = known_folder("F1B32785-6FBA-4FCF-9D55-7B8E7F157091")
        return run(local)
    core.require(getattr(sys, "frozen", False), "requires separately authorized frozen wrapper")
    local = known_folder("F1B32785-6FBA-4FCF-9D55-7B8E7F157091")
    programs = known_folder("A77F5D77-2E2B-44C3-A6A2-ABA601054A51")
    system32 = core.safe_dir(Path(os.environ["SystemRoot"]) / "System32")
    root, _, link = paths(local, programs)
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    i = sub.add_parser("install")
    i.add_argument("source", type=Path)
    i.add_argument("inventory", type=Path)
    i.add_argument("inventory_sha")
    i.add_argument("version")
    i.add_argument("manifest_sha")
    i.add_argument("wrapper_sha")
    for action in ("install-candidate", "recover-candidate"):
        candidate = sub.add_parser(action)
        candidate.add_argument("directory", type=Path)
        candidate.add_argument("candidate_sha")
    clean = sub.add_parser("cleanup")
    clean.add_argument("wrapper_sha")
    for action in ("rollback", "uninstall"):
        p = sub.add_parser(action)
        p.add_argument("version")
        p.add_argument("manifest_sha")
    sub.add_parser("launch")
    args = parser.parse_args(argv)
    # Legacy sentinel cannot establish whether an older wrapper is alive.
    core.require(not os.path.lexists(local / ".bce-c25-wrapper-lock"),
                 "legacy wrapper lock requires manual recovery")
    with core.lease(local / ".bce-c25-wrapper-lease"):
        if args.action not in ("uninstall", "cleanup") and os.path.lexists(root / ".uninstall.json"):
            raise ValueError("uninstall pending; resume same uninstall first")
        if args.action == "install":
            core.require(core.no_link(args.inventory).st_size <= core.MAX_MANIFEST,
                         "inventory length")
            raw = inventory.prepare(args.source, args.inventory.read_bytes(),
                                    args.inventory_sha, args.version)
            core.require(core.digest(raw) == args.manifest_sha, "approved manifest mismatch")
            install(root, link, args.source, raw, args.manifest_sha,
                    Path(sys.executable), args.wrapper_sha,
                    lambda p: startup_check(p, system32),
                    lambda p, t: native_link(p, t, system32))
        elif args.action in ("install-candidate", "recover-candidate"):
            obj, raw = assembly.verify_candidate(args.directory, args.candidate_sha)
            install(root, link, args.directory/"payload", raw, obj["manifest_sha256"],
                    Path(sys.executable), obj["wrapper_sha256"],
                    lambda p: startup_check(p, system32),
                    lambda p, t: native_link(p, t, system32),
                    resume=args.action == "recover-candidate")
        elif args.action == "rollback":
            core.require(check_shortcut(root, link), "owned shortcut missing")
            core.activate(root, args.version, args.manifest_sha,
                          lambda p: startup_check(p, system32))
        elif args.action == "uninstall":
            uninstall(root, link, args.version, args.manifest_sha)
        elif args.action == "cleanup":
            cleanup(root, link, Path(sys.executable), args.wrapper_sha)
        else:
            core.require(Path(sys.executable).absolute() == root / WRAPPER, "wrong launcher")
            launch(root, local, system32)


if __name__ == "__main__":
    main()

