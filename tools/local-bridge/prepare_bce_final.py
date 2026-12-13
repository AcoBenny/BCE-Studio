"""Reproduce the final private BCE kit from the qualified Panda intermediate."""

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path

from local_delivery import sha256

BASE_SHA = "90d1b46afc360c8c5b08ad8ed92fdd4d467e859b1d248ebbf07d642a0a2a6a1f"
FINAL_SHA = "3f7c982a463b7fe02e722ee16daa5c18dba4c7de3d23d72edc0302722ed649b4"
MANIFEST = "payload/manifest.json"
SDM = "SDM.ps1"
ARCHIVE = "BCE-Studio-0.7-Windows-x64-PS7-Panda-Bootstrap.zip"
# Retained solely to reproduce these qualified bytes. Registration is resolved
# dynamically first, and the launcher verifies the signature of every candidate.
FALLBACK = (
    r"C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1209-1414-0_"
    r"26.1209.1414.0_x64__3k8sg7r9htsxt\dependencies\native\powershell\pwsh.exe"
)


def launcher(manifest_pin, sdm_pin, observed_host=FALLBACK):
    family = r"^OpenAI\.CodexPrimaryRuntime\.v[0-9-]+_[0-9.]+_x64__3k8sg7r9htsxt$"
    if not all(re.fullmatch(r"[a-f0-9]{64}", pin) for pin in (manifest_pin, sdm_pin)):
        raise ValueError("Invalid installer pins")
    # Windows PowerShell discovers the host. The actual SDM script runs in the
    # Authenticode-verified PowerShell 7 executable under its usual policy.
    bootstrap = " ".join((
        "$ErrorActionPreference='Stop';",
        "$pf=[Environment]::GetFolderPath('ProgramFiles');",
        "$windowsApps=Join-Path $pf 'WindowsApps';",
        "$items=@(@{exe=(Join-Path $pf 'PowerShell\\7\\pwsh.exe');source='standard'});",
        "try {",
        "foreach($p in (Get-AppxPackage -Name 'OpenAI.CodexPrimaryRuntime.*' -ErrorAction Stop | Sort-Object Version -Descending)){",
        f"if($p.PublisherId -eq '3k8sg7r9htsxt' -and [IO.Path]::GetDirectoryName($p.InstallLocation) -ieq $windowsApps -and [IO.Path]::GetFileName($p.InstallLocation) -cmatch '{family}'){{",
        "$items+=@{exe=(Join-Path $p.InstallLocation 'dependencies\\native\\powershell\\pwsh.exe');source='codex-registration'}",
        "}}} catch { Write-Host 'BCE: current-user Codex registration unavailable.' };",
        "$items+=@{exe=$env:BCE_OBSERVED_HOST;source='verified-fallback'};",
        "$script=Join-Path $env:BCE_ROOT 'SDM.ps1';",
        f"if(!(Test-Path -LiteralPath $script -PathType Leaf) -or (Get-FileHash -LiteralPath $script -Algorithm SHA256).Hash -ine '{sdm_pin}'){{throw 'BCE HOLD - SDM.ps1 missing or SHA-256 mismatch.'}};",
        "foreach($item in $items){",
        "$exe=$item.exe;",
        "if([IO.File]::Exists($exe)){",
        "$sig=Get-AuthenticodeSignature -LiteralPath $exe;",
        "if($sig.Status -eq 'Valid' -and $sig.SignerCertificate -and $sig.SignerCertificate.GetNameInfo([Security.Cryptography.X509Certificates.X509NameType]::SimpleName,$false) -ceq 'Microsoft Corporation' -and (Get-Item -LiteralPath $exe).VersionInfo.ProductMajorPart -eq 7){",
        "Write-Host ('BCE_PWSH_SOURCE '+$item.source);",
        "$args7=@('-NoLogo','-NoProfile');",
        "if($env:BCE_BOOT_MODE -eq 'Preflight'){$args7+='-NonInteractive'};",
        "$args7+=@('-File',$script,'-Mode',$env:BCE_BOOT_MODE,'-Payload',(Join-Path $env:BCE_ROOT 'payload'),'-ManifestSha',$env:BCE_BOOT_MANIFEST);",
        "& $exe @args7; exit $LASTEXITCODE",
        "}}};",
        "throw 'BCE HOLD - Microsoft-signed PowerShell 7 was not found.'",
    ))
    return "\r\n".join((
        "@echo off",
        "setlocal DisableDelayedExpansion",
        'set "PSModulePath="',
        'set "BCE_ROOT=%~dp0"',
        f'set "BCE_OBSERVED_HOST={observed_host}"',
        f'set "BCE_BOOT_MANIFEST={manifest_pin}"',
        'set "BCE_BOOT_MODE=Install"',
        'if /i "%~1"=="--preflight" set "BCE_BOOT_MODE=Preflight"',
        'if not "%~1"=="" if /i not "%~1"=="--preflight" if /i not "%~1"=="--report-install" (echo BCE HOLD - unsupported argument. & pause & exit /b 1)',
        f'"%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -NoLogo -NoProfile -NonInteractive -Command "{bootstrap}"',
        'set "BCE_RESULT=%ERRORLEVEL%"',
        'if /i "%~1"=="--preflight" exit /b %BCE_RESULT%',
        'if /i "%~1"=="--report-install" exit /b %BCE_RESULT%',
        'if not "%BCE_RESULT%"=="0" echo BCE HOLD - see the diagnostic above.',
        "pause",
        "exit /b %BCE_RESULT%",
        "",
    )).encode("ascii")


def prepare(original, stage):
    if sha256(original) != BASE_SHA:
        raise ValueError("Qualified Panda source ZIP identity mismatch")
    stage.mkdir(exist_ok=False, parents=True)
    target = stage / ARCHIVE
    guard = Path(__file__).with_name("bce_panda_rule.py").read_text(encoding="utf-8").encode("utf-8")
    with zipfile.ZipFile(original) as base, zipfile.ZipFile(target, "x") as candidate:
        names = base.namelist()
        if len(set(name.casefold() for name in names)) != len(names):
            raise ValueError("Duplicate archive names")
        if not base.read("payload/sdm/runtime_probe.py").startswith(guard + b"\n\n"):
            raise ValueError("The Panda qualification rule differs from the documented source")
        new_launcher = launcher(hashlib.sha256(base.read(MANIFEST)).hexdigest(),
                                hashlib.sha256(base.read(SDM)).hexdigest())
        for entry in base.infolist():
            data = new_launcher if entry.filename == "INSTALL.cmd" else base.read(entry)
            candidate.writestr(entry, data)
    with zipfile.ZipFile(original) as base, zipfile.ZipFile(target) as candidate:
        if base.namelist() != candidate.namelist() or {
            name for name in base.namelist() if base.read(name) != candidate.read(name)
        } != {"INSTALL.cmd"}:
            raise ValueError("The launcher repair changed other kit entries")
    final_hash = sha256(target)
    if final_hash != FINAL_SHA:
        raise ValueError(f"Final ZIP differs from the tested build: {final_hash}")
    target.with_suffix(".zip.sha256").write_text(f"{final_hash}  {target.name}\n", encoding="ascii")
    print(json.dumps({"zip_sha256": final_hash, "changed_entries": ["INSTALL.cmd"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qualified_panda_zip", type=Path)
    parser.add_argument("new_staging_directory", type=Path)
    args = parser.parse_args()
    prepare(args.qualified_panda_zip, args.new_staging_directory)
