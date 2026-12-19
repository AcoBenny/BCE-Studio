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
        with tempfile.TemporaryDirectory(prefix=".wrapper-", dir=root) as tmp:
            stage = Path(tmp) / WRAPPER
            shutil.copyfile(source, stage)
            core.require(core.file_hash(stage)[1] == expected, "wrapper copy mismatch")
            os.link(stage, target)  # create-only; same volume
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
    if check_shortcut(root, link):
        return False
    with tempfile.TemporaryDirectory(prefix=".bce-link-", dir=link.parent) as tmp:
        candidate = Path(tmp) / LINK
        make_link(candidate, target)
        checksum = core.file_hash(candidate)[1]
        record = {"path": str(link), "sha256": checksum}
        receipt = root / "shortcut.json"
        with receipt.open("xb") as f:
            f.write(core.canonical(record))
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(candidate, link)  # never overwrite unrelated user shortcuts
        except OSError:
            receipt.unlink()
            raise
    core.require(check_shortcut(root, link), "shortcut publication failed")
    return True


def remove_shortcut(root, link):
    if check_shortcut(root, link):
        link.unlink()
        (root / "shortcut.json").unlink()


def native_link(candidate, target, system32):
    native()
    powershell = core.safe_dir(system32 / "WindowsPowerShell" / "v1.0") / "powershell.exe"
    core.no_link(powershell)
    # Paths only in environment, never interpolated into script.
    script = """$ErrorActionPreference='Stop'
$w=New-Object -ComObject WScript.Shell
$s=$w.CreateShortcut($env:BCE_LINK)
$s.TargetPath=$env:BCE_TARGET
$s.Arguments='launch'
$s.WorkingDirectory=[System.IO.Path]::GetDirectoryName($env:BCE_TARGET)
$s.Description='BCE Studio'
$s.Save()
$r=$w.CreateShortcut($env:BCE_LINK)
if ($r.TargetPath -ne $env:BCE_TARGET -or $r.Arguments -ne 'launch' -or $r.WorkingDirectory -ne [System.IO.Path]::GetDirectoryName($env:BCE_TARGET)) { throw 'Shortcut readback mismatch' }
"""
    env = clean_env(target.parent.parent, system32)
    env.update(BCE_LINK=str(candidate), BCE_TARGET=str(target))
    subprocess.run([str(powershell), "-NoProfile", "-NonInteractive", "-Command", script],
                   cwd=target.parent, env=env, timeout=30, check=True)


def install(root, link, source, raw, expected, wrapper, wrapper_sha, probe, make_link):
    # Caller serializes the whole wrapper operation (not merely each core operation).
    manifest = core.parse_manifest(raw, expected)
    core.require(any(f["path"] == "BCE-Studio.exe" for f in manifest["files"]), "Studio missing")
    if not os.path.lexists(root):
        core.init(root)
    core.checked_root(root)
    check_shortcut(root, link)
    target = ensure_wrapper(root, wrapper, wrapper_sha)
    ver = manifest["version"]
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
    # Installed data outside root are never touched. Keep stable wrapper/owner root
    # for explicit repair; final cleanup of running wrapper needs native installer.
    current = core.active(root)
    removing_active = current == {"version": ver, "manifest_sha256": expected}
    if removing_active:
        check_shortcut(root, link)
        core.deactivate(root, ver, expected)
    core.uninstall_inactive(root, ver, expected)
    if removing_active:
        remove_shortcut(root, link)


def main(argv=None):
    native()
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
    candidate = sub.add_parser("install-candidate")
    candidate.add_argument("directory", type=Path)
    candidate.add_argument("candidate_sha")
    for action in ("rollback", "uninstall"):
        p = sub.add_parser(action)
        p.add_argument("version")
        p.add_argument("manifest_sha")
    sub.add_parser("launch")
    args = parser.parse_args(argv)
    # Serialize wrapper operations across core calls. A stale lock requires manual
    # recovery; no auto-adoption of a shortcut or retry after partial failure.
    lock = local / ".bce-c25-wrapper-lock"
    with lock.open("xb"):
        pass
    try:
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
        elif args.action == "install-candidate":
            obj, raw = assembly.verify_candidate(args.directory, args.candidate_sha)
            install(root, link, args.directory/"payload", raw, obj["manifest_sha256"],
                    Path(sys.executable), obj["wrapper_sha256"],
                    lambda p: startup_check(p, system32),
                    lambda p, t: native_link(p, t, system32))
        elif args.action == "rollback":
            core.require(check_shortcut(root, link), "owned shortcut missing")
            core.activate(root, args.version, args.manifest_sha,
                          lambda p: startup_check(p, system32))
        elif args.action == "uninstall":
            uninstall(root, link, args.version, args.manifest_sha)
        else:
            core.require(Path(sys.executable).absolute() == root / WRAPPER, "wrong launcher")
            launch(root, local, system32)
    finally:
        lock.unlink()


if __name__ == "__main__":
    main()
