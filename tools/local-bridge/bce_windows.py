"""Build and qualify the frozen BCE Studio 0.7 R2-SDM candidate on Windows x64."""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from local_delivery import Delivery, Hold, sha256

SLUG = "AcoBenny/BCE-Studio"
BRANCH = "research/bce-sdm-002"
CHECKPOINT = "64d923f97e736f50085937f34ae554e79135cceb"
TARGET = "x86_64-pc-windows-msvc"
TOOLCHAIN = f"1.100.1-{TARGET}"
RUST_COMMIT = "20ddd01716a87c0fcf06ae4752d85a4abc15bcdf"
PYTHON_ZIP = "python-3.14.11-embed-amd64.zip"
PYTHON_SHA = "52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964"
KIT = "BCE-Studio-0.7-Windows-x64.zip"
FROZEN = "research/bce-executable-memory"
GENERATE = (
    "import json,pathlib,sys; sys.path.insert(0,'BCE-022-R2.1'); "
    "import prepare_r21; actual=prepare_r21.build(); "
    "expected=json.loads(pathlib.Path('BCE-022-R2.1/generated.json').read_text()); "
    "sys.exit(0 if actual==expected else 1)"
)
FIXTURES = (
    "BCE-023-B/test_portability_gate.py",
    "BCE-023-B/test_runtime_probe.py",
    "BCE-023-B/test_portability_entry.py",
    "BCE-SDM-002/test_sdm_entry.py",
    "BCE-023-B/test_release_gate.py",
    "BCE-023/test_package.py",
)


def hardlinks(work):
    with tempfile.TemporaryDirectory(dir=work, prefix="hardlink-") as directory:
        path = Path(directory)
        source = path / "source"
        alias = path / "alias"
        source.write_bytes(b"BCE host prerequisite")
        try:
            os.link(source, alias)
        except OSError as exc:
            if getattr(exc, "winerror", None) in (1, 5, 50):
                return False
            raise
        return source.samefile(alias)


def configure_msvc(delivery, env):
    vswhere = (Path(os.environ["ProgramFiles(x86)"])
               / "Microsoft Visual Studio/Installer/vswhere.exe")
    if not vswhere.is_file():
        return None
    log, _ = delivery.command("msvc-discovery", [
        vswhere, "-latest", "-products", "*", "-requires",
        "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath", "-utf8",
    ])
    installed = log.read_text(encoding="utf-8-sig").strip()
    if not installed:
        return None
    developer = Path(installed) / "Common7/Tools/VsDevCmd.bat"
    if not developer.is_file():
        return None
    script = delivery.work / "msvc-environment.cmd"
    wanted = ("PATH", "INCLUDE", "LIB", "LIBPATH", "VCToolsInstallDir", "VSINSTALLDIR",
              "WindowsSdkDir", "WindowsSDKVersion", "UniversalCRTSdkDir", "UCRTVersion",
              "VSCMD_ARG_TGT_ARCH", "VSCMD_ARG_HOST_ARCH")
    script.write_text(
        '@echo off\ncall "%BCE_VSDEV%" -no_logo -arch=x64 -host_arch=x64 >nul\n'
        'if errorlevel 1 exit /b 1\n' + "\n".join(f"set {name}" for name in wanted) + "\nexit /b 0\n",
        encoding="ascii",
    )
    log, _ = delivery.command("msvc-environment", [
        Path(os.environ["SystemRoot"]) / "System32/cmd.exe", "/d", "/u", "/c", script.name,
    ], env=dict(env, BCE_VSDEV=str(developer)), timeout=120)
    names = {name.upper() for name in wanted}
    for line in log.read_text(encoding="utf-16-le", errors="replace").splitlines():
        name, sep, value = line.partition("=")
        if sep and name.upper() in names:
            env[name.upper()] = value
    if not env.get("WINDOWSSDKDIR") or not env.get("WINDOWSSDKVERSION") or not env.get("LIB"):
        return None
    sdk = Path(env["WINDOWSSDKDIR"]) / "Lib" / env["WINDOWSSDKVERSION"].strip("\\/")
    if not all((sdk / lib).is_file() for lib in ("um/x64/kernel32.lib", "ucrt/x64/libucrt.lib")):
        return None
    if not all(shutil.which(exe, path=env["PATH"]) for exe in ("cl.exe", "link.exe", "dumpbin.exe")):
        return None
    return Path(shutil.which("dumpbin.exe", path=env["PATH"]))


def locate_rust(args):
    if args.rust_sysroot:
        return args.rust_sysroot.resolve()
    rustup_home = Path(os.environ.get("RUSTUP_HOME", Path.home() / ".rustup"))
    candidates = (args.cache / "rustup" / "toolchains" / TOOLCHAIN,
                  rustup_home / "toolchains" / TOOLCHAIN)
    return next((root for root in candidates if (root / "bin/rustc.exe").is_file()), None)


def build(args, delivery, checks):
    if sys.platform != "win32" or platform.machine().upper() != "AMD64" or sys.getwindowsversion().build < 22000:
        raise Hold("Windows 11 x64 is required")
    if sys.version_info < (3, 12):
        raise Hold("Host Python 3.12 or newer is required")
    node = shutil.which("node")
    if not node:
        raise Hold("Node.js is required for the frozen theme fixtures")
    checks["windows_build"] = sys.getwindowsversion().build
    checks["host_python"] = platform.python_version()
    checks["hardlink"] = "PASS" if hardlinks(delivery.work) else "HOLD"

    candidates = (args.repo, Path.cwd(), Path.cwd() / "BCE-Studio",
                  Path.home() / "Documents/GitHub/BCE-Studio",
                  Path.home() / "Documents/Projects/BCE-Studio")
    delivery.acquire(SLUG, BRANCH, candidates, args.offline)
    research = delivery.checkout / FROZEN
    env = {k.upper(): v for k, v in os.environ.items() if not k.upper().startswith(
        ("CARGO_", "RUST", "PYTHON", "CL_", "CC_", "CFLAGS", "CXXFLAGS", "VCPKG", "BCE_"))}
    for key in ("CL", "_CL_", "CC", "CXX", "AR", "LINK", "LIBSQLITE3_SYS_USE_PKG_CONFIG",
                "SQLITE3_LIB_DIR", "SQLITE3_INCLUDE_DIR", "SQLITE3_STATIC", "INCLUDE", "LIB", "LIBPATH"):
        env.pop(key, None)
    env.update(TEMP=str(delivery.work), TMP=str(delivery.work))
    system32 = Path(env["SYSTEMROOT"]) / "System32"

    def py(name, *values, **kwargs):
        settings = {"cwd": research, "env": env, **kwargs}
        return delivery.command(name, [sys.executable, "-B", *values], **settings)

    dumpbin = configure_msvc(delivery, env)
    checks["msvc_x64_sdk"] = "PASS" if dumpbin else "HOLD"
    if dumpbin:
        versions = {"msvc_version": Path(env.get("VCTOOLSINSTALLDIR", "")).name,
                    "windows_sdk": env["WINDOWSSDKVERSION"].strip("\\/")}
        checks.update({name: version for name, version in versions.items()
                       if re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,4}", version)})
    py("frozen-source", "BCE-013/restore_frozen.py")
    py("generated-r21", "-c", GENERATE)
    for fixture in FIXTURES:
        py(Path(fixture).stem.replace("_", "-"), fixture)
    py("derived-portability", "BCE-023-B/portability_entry.py", "check")
    py("derived-sdm", "BCE-SDM-002/sdm_entry.py", "check")
    delivery.command("theme", [node, "BCE-023/test_theme.js"], cwd=research, env=env)
    power = system32 / "WindowsPowerShell/v1.0/powershell.exe"
    delivery.command("powershell-parser", [power, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
        '$t=$null; $e=$null; $null=[System.Management.Automation.Language.Parser]::ParseFile('
        '(Join-Path (Get-Location) "BCE-SDM-002/SDM.ps1"),[ref]$t,[ref]$e); '
        'if($e.Count){$e | Write-Output; exit 1}'], cwd=research, env=env)
    if checks["hardlink"] == "PASS":
        py("defender-fixtures", "BCE-SDM-002/test_defender_trust.py")
    else:
        delivery.record("defender-fixtures", "HOLD")
    discovery, _ = py("defender-discovery", "BCE-SDM-002/test_defender_trust.py", "--discover-only")
    for line in discovery.read_text(encoding="utf-8").splitlines():
        if line.startswith("BCE_SDM_AMSI_DISCOVERY "):
            provider = json.loads(line.split(" ", 1)[1])
            if provider["view"] == 64:
                checks["defender_discovery_64"] = provider["status"]

    sysroot = locate_rust(args)
    checks["rust_1_100_1"] = "HOLD"
    if not sysroot or not all((sysroot / "bin" / exe).is_file() for exe in ("cargo.exe", "rustc.exe")):
        raise Hold("The pinned Rust x64 MSVC toolchain is missing")
    env["PATH"] = str(sysroot / "bin") + os.pathsep + env["PATH"]
    rustc, cargo = (sysroot / "bin" / name for name in ("rustc.exe", "cargo.exe"))
    log, _ = delivery.command("rust-identity", [rustc, "-Vv"], env=env)
    identity = log.read_text(encoding="utf-8").splitlines()
    if not {f"host: {TARGET}", "release: 1.100.1", f"commit-hash: {RUST_COMMIT}"} <= set(identity):
        raise RuntimeError("Rust identity differs from the frozen compiler")
    checks["rust_1_100_1"] = "PASS"
    python_zip = args.python_zip.resolve() if args.python_zip else args.cache / PYTHON_ZIP
    curl = system32 / "curl.exe"
    if not python_zip.is_file() and not args.offline and not args.python_zip:
        download = delivery.work / PYTHON_ZIP
        delivery.command("python-fetch", [curl, "-fS", "--proto", "=https", "--max-time", "90",
                         "-o", download,
                         f"https://www.python.org/ftp/python/3.14.11/{PYTHON_ZIP}"], env=env)
        if sha256(download) != PYTHON_SHA:
            raise RuntimeError("CPython archive does not match the pinned SHA-256")
        python_zip.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(download, python_zip)
    if not python_zip.is_file():
        raise Hold("The pinned CPython archive is unavailable")
    if sha256(python_zip) != PYTHON_SHA:
        raise RuntimeError("CPython archive does not match the pinned SHA-256")
    py("embedded-python-pe", "BCE-023-B/portability_gate.py", "--python-zip", python_zip,
       "--system32", system32, "--out", delivery.work / "python-pe.json")
    manifest = research / "BCE-022-R2/native/BCE-011-D/Cargo.toml"
    cache = args.cargo_home.resolve() if args.cargo_home else args.cache / "cargo"
    cache.mkdir(parents=True, exist_ok=True)
    env.update(CARGO_HOME=str(cache), CARGO_NET_RETRY="0", CARGO_HTTP_TIMEOUT="30", CARGO_TERM_COLOR="never")
    cargo_manifest = [cargo, "fetch", "--manifest-path", manifest, "--locked"]
    _, code = delivery.command("cargo-cache", [*cargo_manifest, "--offline"], cwd=research, env=env, allowed=(0, 101))
    if code != 0:
        if args.offline:
            raise Hold("Cargo lock dependencies are incomplete in the offline cache")
        delivery.command("cargo-fetch", cargo_manifest, cwd=research, env=env, timeout=180)
    notices = delivery.work / "notices"
    py("license-receipt", "BCE-023-B/release_gate.py", "--lock", manifest.with_name("Cargo.lock"),
       "--cache", cache / "registry/cache", "--sysroot", sysroot, "--python-zip", python_zip, "--out", notices)
    receipt = json.loads((notices / "license_receipt.json").read_text(encoding="utf-8"))
    checks["locked_crates"] = len(receipt["crates"])
    if args.check_only:
        if not dumpbin or checks["hardlink"] != "PASS":
            raise Hold("One or more mandatory Windows host prerequisites are unavailable")
        return "READY"
    if not dumpbin:
        raise Hold("MSVC x64 or the Windows SDK is unavailable")
    target_dir = delivery.work / "target"
    env.update(RUSTFLAGS="-C target-feature=+crt-static", CARGO_NET_OFFLINE="true",
               CARGO_TARGET_DIR=str(target_dir))
    log, _ = delivery.command("rust-static-crt", [rustc, "--print", "cfg", "--target", TARGET,
                              "-C", "target-feature=+crt-static"], env=env)
    if 'target_feature="crt-static"' not in log.read_text(encoding="utf-8").splitlines():
        raise RuntimeError("Static CRT feature was not observed")
    delivery.command("native-build", [cargo, "build", "--manifest-path", manifest, "--target", TARGET,
                     "--locked", "--offline", "--release"], cwd=research, env=env, timeout=900)
    engine = target_dir / TARGET / "release" / "bce-native-runtime.exe"
    pe_args = ["BCE-023-B/portability_gate.py", "--python-zip", python_zip, "--system32", system32]
    built_pe = delivery.work / "build-pe.json"
    py("engine-pe", *pe_args, "--engine", engine, "--out", built_pe)
    log, _ = delivery.command("dumpbin-dependencies", [dumpbin, "/DEPENDENTS", engine], env=env)
    dependencies = set(re.findall(r"^\s+([\w.-]+\.dll)\s*$",
                                  log.read_text(errors="replace").lower(), flags=re.MULTILINE))
    engine_pe = json.loads(built_pe.read_text(encoding="utf-8"))["engine"]
    if not dependencies or dependencies != set(engine_pe["imports"] + engine_pe["delay"]):
        raise RuntimeError("PE and dumpbin dependency disagreement")
    checks["engine_sha256"] = sha256(engine)
    dist = delivery.work / "staging"
    dist.mkdir()
    archive = dist / KIT
    notice = notices / "THIRD_PARTY_NOTICES.txt"
    py("assemble-kit", "BCE-SDM-002/sdm_entry.py", "build", "--python-zip", python_zip,
       "--python-sha256", PYTHON_SHA, "--engine", engine, "--engine-sha256", checks["engine_sha256"],
       "--notices", notice, "--notices-sha256", sha256(notice), "--out", archive)
    if archive.stat().st_size > 60 * 1024**2:
        raise RuntimeError("ZIP exceeds the candidate limit")
    kit = delivery.work / "extracted"
    py("extract-kit", "-m", "zipfile", "-e", archive, kit)
    payload = kit / "payload"
    packaged_pe = dist / "portability_receipt.json"
    py("packaged-pe", *pe_args, "--payload", payload, "--out", packaged_pe)
    if json.loads(packaged_pe.read_text(encoding="utf-8"))["engine"]["sha256"] != checks["engine_sha256"]:
        raise RuntimeError("Packaged engine differs from the inspected engine")
    checksum = archive.with_suffix(".zip.sha256")
    staged_sha = sha256(archive)
    if checksum.read_text(encoding="ascii").split()[0] != staged_sha:
        raise RuntimeError("ZIP digest differs from its manifest")
    checks["staged_zip_sha256"] = staged_sha
    clean = dict(env, PATH=os.pathsep.join((str(system32), env["SYSTEMROOT"])))
    embedded = payload / "runtime/python.exe"
    tests = [
        ("installed-lifecycle", [sys.executable, "-B", research / "BCE-SDM-002/sdm_entry.py",
                                 "qualify", "--payload", payload], research, clean, 600),
        ("packaged-native-qa", [embedded, "-B", "-I", "-S", research / "BCE-023-B/packaged_qa.py",
                                "--app", payload / "app"], payload, clean, 600),
        ("packaged-manifest", [embedded, "-B", "-I", "-S", payload / "package.py", "verify"],
         payload, clean, 180),
    ]
    if checks["hardlink"] == "PASS":
        tests.append(("sdm-preflight", [sys.executable, "-B", research / "BCE-SDM-002/qualify_sdm.py",
                     "--kit", kit, "--zip", archive], research, env, 900))
    else:
        delivery.record("sdm-preflight", "HOLD")
        tests.append(("sdm-healthy", [power, "-NoLogo", "-NoProfile", "-NonInteractive", "-File", kit / "SDM.ps1",
                     "-Mode", "Preflight", "-Hosted", "-Payload", payload,
                     "-ManifestSha", sha256(payload / "manifest.json")], kit, env, 300))
    logs = {}
    failed = []
    for name, command, folder, test_env, timeout in tests:
        try:
            logs[name], _ = delivery.command(name, command, cwd=folder, env=test_env, timeout=timeout)
        except RuntimeError:
            failed.append(name)
    if failed:
        raise RuntimeError("Qualification failed in: " + ", ".join(failed))
    if sha256(archive) != staged_sha:
        raise RuntimeError("ZIP changed during core qualification")
    if checks["hardlink"] != "PASS":
        raise Hold("Local kit staged privately. Mandatory Windows hardlink qualification is unavailable")
    _, code = py("defender-process-receipts", "BCE-SDM-002/test_defender_trust.py", "--native",
                 logs["sdm-preflight"], logs["installed-lifecycle"], allowed=(0, 2), timeout=300)
    if code == 2:
        raise Hold("Core QA passed. Defender provenance was not observed in the required processes")
    if checksum.read_text(encoding="ascii").split()[0] != staged_sha or sha256(archive) != staged_sha:
        raise RuntimeError("ZIP or sidecar changed during Defender qualification")
    delivery.verify_tracked()
    result = delivery.publish([archive, checksum, notices / "license_receipt.json", packaged_pe], 64 * 1024**2)
    print(f"Qualified personal-use kit: {result}", flush=True)
    return "PASS_IN_SCOPE"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "AEGIS/BCE-Studio"
    parser.add_argument("--repo", type=Path)
    parser.add_argument("--work", type=Path, default=root / "runs")
    parser.add_argument("--cache", type=Path, default=root / "cache")
    parser.add_argument("--downloads", type=Path, default=Path.home() / "Downloads")
    parser.add_argument("--rust-sysroot", type=Path)
    parser.add_argument("--python-zip", type=Path)
    parser.add_argument("--cargo-home", type=Path)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    args.cache = args.cache.resolve()
    delivery = Delivery("BCE-Studio", CHECKPOINT, args.work, args.downloads)
    checks = {"interactive_browser": "NOT_RUN", "public_binary": "OUT_OF_SCOPE"}
    status = "FAIL"
    try:
        status = build(args, delivery, checks)
    except Hold as exc:
        status = "HOLD"
        print(f"HOLD: {exc}", file=sys.stderr)
    finally:
        receipt = delivery.report(status, checks)
        print(f"{status} | reviewed-public-data candidate: {receipt}", flush=True)
    return {"PASS_IN_SCOPE": 0, "READY": 0, "HOLD": 2, "FAIL": 1}[status]


if __name__ == "__main__":
    sys.exit(main())
