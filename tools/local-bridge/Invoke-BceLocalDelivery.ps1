[CmdletBinding()]
param(
    [string] $Repo,
    [string] $Work = (Join-Path $env:LOCALAPPDATA 'AEGIS/BCE-Studio/runs'),
    [string] $Cache = (Join-Path $env:LOCALAPPDATA 'AEGIS/BCE-Studio/cache'),
    [string] $Downloads = (Join-Path $env:USERPROFILE 'Downloads'),
    [switch] $Offline,
    [switch] $CheckOnly,
    [switch] $AllowInstall
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
if ($env:OS -ne 'Windows_NT' -or [Environment]::OSVersion.Version.Build -lt 22000) {
    throw 'Windows 11 x64 is required.'
}
if ($Offline -and $AllowInstall) { throw 'Offline mode requires already-provisioned prerequisites.' }

function Find-Application([string] $Name) {
    (Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1).Source
}

function Read-VsInstallation {
    if (Test-Path -LiteralPath $vswhere -PathType Leaf) {
        & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
        if ($LASTEXITCODE -ne 0) { throw 'Visual Studio discovery failed.' }
    }
}

function Install-FreePackage([string] $Id) {
    $winget = Find-Application 'winget.exe'
    if (!$winget) { throw "Windows Package Manager is required to provision $Id." }
    & $winget install --id $Id --exact --source winget --interactive --no-upgrade
    if ($LASTEXITCODE -ne 0) { throw "Installation of $Id failed with exit $LASTEXITCODE." }
    # Imports the updated process PATH without modifying user or machine settings.
    $env:Path = @(
        $env:Path
        [Environment]::GetEnvironmentVariable('Path', 'User')
        [Environment]::GetEnvironmentVariable('Path', 'Machine')
    ) -join ';'
}

if (!(Find-Application 'git.exe')) {
    $desktop = Join-Path $env:LOCALAPPDATA 'GitHubDesktop'
    $git = Get-ChildItem -Path (Join-Path $desktop 'app-*/resources/app/git/cmd/git.exe') -File -ErrorAction SilentlyContinue |
        Sort-Object { [version]($_.Directory.Parent.Parent.Parent.Parent.Name -replace '^app-', '') } -Descending |
        Select-Object -First 1
    if ($git) { $env:Path = "$($git.DirectoryName);$env:Path" }
}
if (!(Find-Application 'git.exe')) { throw 'Git was unavailable in PATH and GitHub Desktop.' }

$py = Find-Application 'py.exe'
$python = if ($py) {
    & $py -3.14 -I -c 'import sys; print(sys.executable)' 2>$null
    if ($LASTEXITCODE -ne 0) { $null }
}
if (!$python) { $python = Find-Application 'python.exe' }
if ($python -like '*\Microsoft\WindowsApps\python.exe') { $python = $null }
if (!$python -and $AllowInstall) {
    Install-FreePackage 'Python.Python.3.14'
    $py = Find-Application 'py.exe'
    if ($py) { $python = & $py -3.14 -I -c 'import sys; print(sys.executable)' }
}
if (!$python) { throw 'A local Python 3.12+ installation is required.' }

if (!(Find-Application 'node.exe')) {
    try {
        $codexRuntime = Get-AppxPackage -Name 'OpenAI.CodexPrimaryRuntime*' -ErrorAction Stop |
            Sort-Object Version -Descending | Select-Object -First 1
        if ($codexRuntime) {
            $nodeDirectory = Join-Path $codexRuntime.InstallLocation 'dependencies/node/bin'
            if (Test-Path -LiteralPath (Join-Path $nodeDirectory 'node.exe') -PathType Leaf) {
                $env:Path = "$nodeDirectory;$env:Path"
            }
        }
    } catch {
        Write-Verbose 'The installed Codex runtime could not be enumerated from this process.'
    }
}
if (!(Find-Application 'node.exe') -and $AllowInstall) {
    Install-FreePackage 'OpenJS.NodeJS.LTS'
}
if (!(Find-Application 'node.exe')) {
    throw 'Node.js is required. Start from Codex where Node is already available or provision Node.js LTS.'
}

$Cache = [IO.Path]::GetFullPath($Cache)
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
$visualStudio = Read-VsInstallation
$sdkLibs = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits/10/Lib'
$hasSdk = Get-ChildItem -LiteralPath $sdkLibs -Directory -ErrorAction SilentlyContinue |
    Where-Object {
        (Test-Path -LiteralPath (Join-Path $_.FullName 'um/x64/kernel32.lib') -PathType Leaf) -and
        (Test-Path -LiteralPath (Join-Path $_.FullName 'ucrt/x64/libucrt.lib') -PathType Leaf)
    } | Select-Object -First 1
if ((!$visualStudio -or !$hasSdk) -and $AllowInstall) {
    $null = New-Item -ItemType Directory -Force -Path $Cache
    $bootstrap = Join-Path $Cache 'vs_Community.exe'
    if (!(Test-Path -LiteralPath $bootstrap -PathType Leaf)) {
        Invoke-WebRequest -Uri 'https://aka.ms/vs/17/release/vs_community.exe' -OutFile $bootstrap -TimeoutSec 60
    }
    $signature = Get-AuthenticodeSignature -LiteralPath $bootstrap
    if ($signature.Status -ne 'Valid' -or !$signature.TimeStamperCertificate -or
        $signature.SignerCertificate.Subject -notmatch '(^|, )O=Microsoft Corporation(,|$)') {
        throw 'Microsoft Visual Studio bootstrapper signature verification failed.'
    }
    $vsArgs = @('--passive', '--wait', '--norestart', '--add',
        'Microsoft.VisualStudio.Component.VC.Tools.x86.x64', '--add', 'Microsoft.VisualStudio.Component.Windows11SDK.26100')
    if ($visualStudio) { $vsArgs = @('modify', '--installPath', ('"' + $visualStudio + '"')) + $vsArgs }
    $install = Start-Process -FilePath $bootstrap -ArgumentList $vsArgs -Verb RunAs -WindowStyle Hidden -PassThru
    $install.WaitForExit()
    if ($install.ExitCode -ne 0) { throw "Visual Studio Community installation returned $($install.ExitCode)." }
}

$toolchain = '1.100.1-x86_64-pc-windows-msvc'
$rustupHome = Join-Path $Cache 'rustup'
$cargoHome = Join-Path $Cache 'cargo'
$sysroot = Join-Path $rustupHome "toolchains/$toolchain"
$userRustup = if ($env:RUSTUP_HOME) { $env:RUSTUP_HOME } else { Join-Path $env:USERPROFILE '.rustup' }
$userSysroot = Join-Path $userRustup "toolchains/$toolchain"
if (!(Test-Path -LiteralPath (Join-Path $sysroot 'bin/rustc.exe') -PathType Leaf) -and
    !(Test-Path -LiteralPath (Join-Path $userSysroot 'bin/rustc.exe') -PathType Leaf) -and $AllowInstall) {
    $null = New-Item -ItemType Directory -Force -Path (Join-Path $cargoHome 'bin')
    $uri = 'https://static.rust-lang.org/rustup/dist/x86_64-pc-windows-msvc/rustup-init.exe'
    $pin = ((Invoke-RestMethod -Uri "$uri.sha256" -TimeoutSec 30).Trim() -split '\s+')[0]
    $rustup = Join-Path $cargoHome 'bin/rustup.exe'
    $stage = Join-Path $Cache ('rustup-' + [guid]::NewGuid().ToString('N') + '.exe')
    try {
        Invoke-WebRequest -Uri $uri -OutFile $stage -TimeoutSec 60
        if ($pin -notmatch '^[a-fA-F0-9]{64}$' -or (Get-FileHash -LiteralPath $stage).Hash -ine $pin) {
            throw 'Rustup installer digest mismatch.'
        }
        Copy-Item -LiteralPath $stage -Destination $rustup
    } finally {
        if (Test-Path -LiteralPath $stage -PathType Leaf) { Remove-Item -LiteralPath $stage }
    }
    $env:RUSTUP_HOME = $rustupHome
    $env:CARGO_HOME = $cargoHome
    foreach ($name in @('RUSTUP_DIST_SERVER','RUSTUP_UPDATE_ROOT','RUSTUP_TOOLCHAIN','RUSTUP_OVERRIDE_HOST_TRIPLE')) {
        Remove-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue
    }
    & $rustup toolchain install $toolchain --profile minimal --no-self-update
    if ($LASTEXITCODE -ne 0) { throw 'The pinned Rust toolchain installation failed.' }
}

$arguments = @('-B', (Join-Path $PSScriptRoot 'bce_windows.py'), '--work', $Work, '--cache', $Cache,
    '--downloads', $Downloads)
if ($Repo) { $arguments += @('--repo', $Repo) }
if ($Offline) { $arguments += '--offline' }
if ($CheckOnly) { $arguments += '--check-only' }
& $python @arguments
exit $LASTEXITCODE
