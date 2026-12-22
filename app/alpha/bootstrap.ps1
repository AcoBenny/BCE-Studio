# Native Windows PowerShell 5.1+, no admin, registry/PATH edits, WSL or global Python.
param([switch]$DiagnosticOnly,[string]$RecoveryStage,[switch]$ReuseParentRuntime,[switch]$ApproveDependencyDownload,[switch]$VerifyRuntimeOnly,[switch]$DeltaDiagnostic,[switch]$AcquireRuntimeOnly)
$ErrorActionPreference = 'Stop'
# Do not inherit PowerShell 7 module paths when executed by Windows PowerShell 5.1.
$env:PSModulePath = Join-Path $PSHOME 'Modules'
Set-StrictMode -Version Latest
# Recovery launcher is placed at the root of the original preview. It never
# replaces the previously hash-pinned preview files.
$root = if ($RecoveryStage) { [IO.Path]::GetFullPath($PSScriptRoot) } else { [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..')) }
$alphaRoot = Join-Path $root 'app\alpha'
$lockFile = Join-Path $alphaRoot 'bootstrap-lock.json'
$spec = $null
$lockHash = 'UNAVAILABLE'
$runtime = $null
$runId = [Guid]::NewGuid().ToString('N')
$report = Join-Path $root ('BCE_Diagnostic_' + $runId + '.zip')
$lease = $null
$parentLease = $null
$stage = $null
$phase = 'preflight'
$nativeOutput = ''
$nativeExit = $null
function Assert-Plain([string]$Path) {
    $p = [IO.Path]::GetFullPath($Path)
    while ($p) {
        if (Test-Path -LiteralPath $p) {
            $item = Get-Item -LiteralPath $p -Force
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked path refused' }
        }
        $next = [IO.Path]::GetDirectoryName($p)
        if ($next -eq $p) { break }
        $p = $next
    }
}
function Hash([string]$Path) {
    $stream = [IO.File]::Open($Path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    try {
        $sha = [Security.Cryptography.SHA256]::Create()
        try { ([BitConverter]::ToString($sha.ComputeHash($stream))).Replace('-','').ToLowerInvariant() }
        finally { $sha.Dispose() }
    } finally { $stream.Dispose() }
}
function Invoke-Checked([string]$Exe,[string[]]$Arguments) {
    $script:nativeOutput = ''
    $script:nativeExit = $null
    # Native stderr is not a PowerShell terminating error; capture its original text.
    $oldPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & $Exe @Arguments 2>&1 | ForEach-Object {
            $line = [string]$_
            Write-Host $line
            $script:nativeOutput += ($line + [Environment]::NewLine)
            if ($script:nativeOutput.Length -gt 8192) {
                $script:nativeOutput = $script:nativeOutput.Substring($script:nativeOutput.Length - 8192)
            }
        }
        $script:nativeExit = $LASTEXITCODE
    } finally { $ErrorActionPreference = $oldPreference }
    if ($script:nativeExit -ne 0) { throw ('Dependency command failed (exit ' + $script:nativeExit + ')') }
}
function Download-Verified([string]$Url,[string]$Path,[string]$Expected) {
    if ($Url -notmatch '^https://files\.pythonhosted\.org/packages/' -or $Expected -notmatch '^[a-f0-9]{64}$') { throw 'Invalid download pin' }
    if (Test-Path -LiteralPath $Path) { throw 'Download destination exists' }
    Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $Path -TimeoutSec 180
    if ((Get-Item -LiteralPath $Path).Length -gt 30000000 -or (Hash $Path) -ne $Expected) { throw 'Dependency digest/size refused' }
}
function Inventory([string]$Base) {
    Assert-Plain $Base
    $pending = New-Object 'System.Collections.Generic.Stack[string]'
    $pending.Push($Base)
    $out = New-Object 'System.Collections.Generic.List[object]'
    while ($pending.Count -gt 0) {
        $dir = $pending.Pop()
        foreach ($item in (Get-ChildItem -LiteralPath $dir -Force)) {
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw ('Linked runtime entry refused: ' + $item.FullName.Substring($Base.Length + 1)) }
            if ($item.PSIsContainer) { $pending.Push($item.FullName) }
            else {
                $rel = $item.FullName.Substring($Base.Length + 1).Replace('\','/')
                $out.Add([pscustomobject]@{path=$rel; size=$item.Length; sha256=(Hash $item.FullName)})
                if ($out.Count -gt 30000) { throw 'Runtime inventory too large' }
            }
        }
    }
    @($out | Sort-Object path)
}
function Probe([string]$Python) {
    Assert-Plain $Python
    Invoke-Checked $Python @('-I','-B','-c',"import sys,struct,tkinter,numpy; assert sys.version.split()[0]=='$($spec.python_version)' and struct.calcsize('P')==8 and numpy.__version__=='$($spec.numpy_version)'; t=tkinter.Tcl(); assert t.call('info','patchlevel'); print('Private runtime verified')")
}
# Only the exact version directory is published. uv's sibling minor-version
# junction is never followed, copied, removed or included in the live runtime.
function Publish-ExactRuntime([string]$Source,[switch]$PreserveSource) {
    Assert-Plain $Source
    $before = @(Inventory $Source)
    if ($before.Count -eq 0) { throw 'Empty exact Python runtime' }
    $publication = Join-Path $root ('.bce-alpha-publish-'+$runId)
    if (Test-Path -LiteralPath $publication) { throw 'Publication destination exists' }
    $pythonRoot = Join-Path $publication 'python'
    [IO.Directory]::CreateDirectory($pythonRoot) | Out-Null
    $exact = Join-Path $pythonRoot $spec.python_key
    if ($PreserveSource) {
        Write-Host 'Recovering verified-path Python files; original stage preserved.'
        [IO.Directory]::CreateDirectory($exact) | Out-Null
        foreach ($entry in $before) {
            $src = Join-Path $Source $entry.path
            $dst = Join-Path $exact $entry.path
            Assert-Plain $src
            Assert-Plain $dst
            [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dst)) | Out-Null
            [IO.File]::Copy($src,$dst,$false)
        }
    } else {
        [IO.Directory]::Move($Source,$exact)
    }
    $after = @(Inventory $exact)
    if ($after.Count -ne $before.Count) { throw 'Exact runtime inventory changed' }
    for ($i=0; $i -lt $after.Count; $i++) {
        if ($after[$i].path -cne $before[$i].path -or $after[$i].size -ne $before[$i].size -or $after[$i].sha256 -cne $before[$i].sha256) { throw 'Exact runtime copy verification failed' }
    }
    # Probe after relocation and before publication. Receipt matches the
    # original preview Check-Runtime format (relative to python root).
    Probe (Join-Path $exact 'python.exe')
    $files = @(Inventory $pythonRoot)
    @{schema='BCE-ALPHA-RUNTIME-1';lock_sha256=$lockHash;files=$files} | ConvertTo-Json -Depth 5 -Compress | Set-Content -LiteralPath (Join-Path $publication 'receipt.json') -Encoding UTF8
    [IO.Directory]::Move($publication,$runtime)
}
function Check-Runtime([string]$Base) {
    Assert-Plain $Base
    $receipt = Join-Path $Base 'receipt.json'
    Assert-Plain $receipt
    $r = Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json
    if ($r.schema -ne 'BCE-ALPHA-RUNTIME-1' -or $r.lock_sha256 -ne $lockHash) { throw 'Unknown runtime; preserve' }
    $actual = @(Inventory (Join-Path $Base 'python'))
    if ($actual.Count -ne @($r.files).Count) { throw 'Runtime inventory changed; preserve' }
    for ($i=0; $i -lt $actual.Count; $i++) {
        $a=$actual[$i]; $b=$r.files[$i]
        if ($a.path -cne $b.path -or $a.size -ne $b.size -or $a.sha256 -cne $b.sha256) { throw 'Runtime integrity mismatch; preserve' }
    }
    $p = Join-Path $Base ('python\'+$spec.python_key+'\python.exe')
    Probe $p
}
try {
    if ($env:OS -ne 'Windows_NT' -or -not [Environment]::Is64BitOperatingSystem -or -not [Environment]::Is64BitProcess -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'Windows x64 native required' }
    if ($DeltaDiagnostic -and (-not $DiagnosticOnly -or $VerifyRuntimeOnly)) { throw 'Delta diagnostic requires diagnostic-only mode' }
    if ($AcquireRuntimeOnly -and (-not $ApproveDependencyDownload -or $RecoveryStage -or $ReuseParentRuntime -or $VerifyRuntimeOnly -or $DiagnosticOnly -or $DeltaDiagnostic)) { throw 'Acquire-only requires explicit fresh dependency approval' }
    if ($VerifyRuntimeOnly -and (-not $ReuseParentRuntime -or $RecoveryStage -or $ApproveDependencyDownload)) { throw 'Verify-only requires parent runtime reuse without download approval' }
    Assert-Plain $root
    Assert-Plain $lockFile
    $spec = Get-Content -LiteralPath $lockFile -Raw | ConvertFrom-Json
    $lockHash = (Hash $lockFile)
    $runtimeName = '.bce-alpha-runtime-' + $lockHash.Substring(0,16)
    $runtime = Join-Path $root $runtimeName
    if ($ReuseParentRuntime) {
        if ($RecoveryStage) { throw 'Choose one recovery mode' }
        $runtime = Join-Path ([IO.Path]::GetDirectoryName($root)) $runtimeName
        if (-not (Test-Path -LiteralPath $runtime)) { throw 'Recovered parent runtime absent; no download attempted' }
    }
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $preview = Join-Path $root 'PREVIEW_MANIFEST.json'
    if (Test-Path -LiteralPath $preview) {
        Assert-Plain $preview
        $manifest = Get-Content -LiteralPath $preview -Raw | ConvertFrom-Json
        foreach ($entry in $manifest.files.PSObject.Properties) {
            if ($entry.Name -notmatch '^[A-Za-z0-9_./-]+$' -or $entry.Name -match '(^|/)\.\.(/|$)' -or $entry.Name.StartsWith('/')) { throw 'Unsafe preview manifest' }
            $f = Join-Path $root $entry.Name; Assert-Plain $f
            if ((Hash $f) -ne $entry.Value) { throw 'Preview source integrity mismatch' }
        }
    }
    if ($spec.schema -ne 'BCE-ALPHA-DEPS-1' -or $spec.platform -ne 'windows-x64') { throw 'Wrong dependency policy' }
    $leasePath = Join-Path $root '.bce-alpha-bootstrap.lock'
    Assert-Plain $leasePath
    $lease = [IO.File]::Open($leasePath,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    if ($ReuseParentRuntime) {
        $parentLock = Join-Path ([IO.Path]::GetDirectoryName($root)) '.bce-alpha-bootstrap.lock'
        Assert-Plain $parentLock
        $parentLease = [IO.File]::Open($parentLock,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    }
    # Do not let inherited package-manager override flags or Python paths select a different interpreter/index.
    Get-ChildItem Env: | Where-Object { $_.Name -match '^(UV_|PIP_|PYTHON)' } | ForEach-Object { Remove-Item -LiteralPath ('Env:'+$_.Name) }
    $env:PYTHONDONTWRITEBYTECODE='1'
    $env:HF_HUB_OFFLINE='1'; $env:TRANSFORMERS_OFFLINE='1'
    if (Test-Path -LiteralPath $runtime) {
        $phase='verify_existing'; Check-Runtime $runtime
    } elseif ($RecoveryStage) {
        $phase='recover_existing_stage'
        if ($RecoveryStage -notmatch '^[a-f0-9]{32}$') { throw 'Invalid recovery stage ID' }
        if (-not (Test-Path -LiteralPath $preview) -or $manifest.source_commit -cne 'fa409d636d9a99055578c224d30013b5c874e149') { throw 'Recovery requires original verified Alpha preview' }
        $old = Join-Path $root ('.bce-alpha-stage-'+$RecoveryStage)
        Assert-Plain $old
        foreach ($pin in @(@{name=$spec.uv_wheel;hash=$spec.uv_sha256},@{name=$spec.numpy_wheel;hash=$spec.numpy_sha256})) {
            $artifact = Join-Path $old $pin.name
            Assert-Plain $artifact
            if ((Hash $artifact) -cne $pin.hash) { throw 'Recovery dependency digest mismatch' }
        }
        $source = Join-Path (Join-Path $old 'python') $spec.python_key
        Publish-ExactRuntime $source -PreserveSource
        Check-Runtime $runtime
    } else {
        $phase='consent'
        Write-Host 'BCE will download pinned uv, Python and NumPy into this private folder (no global install).'
        if (-not $ApproveDependencyDownload -and (Read-Host 'Continue? [Y/N]') -notmatch '^[Yy]$') { throw 'Dependency download declined' }
        $stage = Join-Path $root ('.bce-alpha-stage-'+$runId)
        [IO.Directory]::CreateDirectory($stage) | Out-Null
        $phase='download_uv'
        $wheel = Join-Path $stage $spec.uv_wheel
        Download-Verified $spec.uv_url $wheel $spec.uv_sha256
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $zip=[IO.Compression.ZipFile]::OpenRead($wheel)
        try {
            $entries=@($zip.Entries | Where-Object { $_.FullName -match '^uv-[^/]+\.data/scripts/uv\.exe$' })
            if ($entries.Count -ne 1 -or $entries[0].Length -gt 80000000) { throw 'Unexpected uv wheel layout' }
            $uv=Join-Path $stage 'uv.exe'
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entries[0],$uv,$false)
        } finally { $zip.Dispose() }
        $phase='python_install'
        # Check the immutable uv release's own managed-Python URL before delegating its
        # download/extraction/integrity policy. No caller-supplied mirror or metadata.
        $metadata = & $uv --no-config --offline python list --all-platforms --all-versions --only-downloads --output-format json
        if ($LASTEXITCODE -ne 0) { throw 'uv metadata unavailable' }
        $row = @((($metadata -join "`n") | ConvertFrom-Json) | Where-Object { $_.key -eq $spec.python_key })
        if ($row.Count -ne 1 -or $row[0].url -cne $spec.python_url) { throw 'Managed Python pin mismatch' }
        $pydir=Join-Path $stage 'python'
        $cache=Join-Path $stage 'cache'
        Invoke-Checked $uv @('--no-config','--cache-dir',$cache,'python','install',$spec.python_version,'--install-dir',$pydir,'--no-bin','--no-registry')
        $python=Join-Path $pydir ($spec.python_key+'\python.exe')
        Assert-Plain $python
        $phase='numpy_install'
        $np=Join-Path $stage $spec.numpy_wheel
        Download-Verified $spec.numpy_url $np $spec.numpy_sha256
        # No uv pip environment discovery/resolver/installation; the private
        # interpreter extracts the exact verified wheel, offline, with create-only writes.
        Invoke-Checked $python @('-I','-B',(Join-Path $alphaRoot 'install_numpy.py'),'--wheel',$np,'--private-python',(Split-Path -Parent $python),'--lock',$lockFile)
        $phase='publish_exact_runtime'
        Publish-ExactRuntime (Split-Path -Parent $python)
        Check-Runtime $runtime
    }
    if ($AcquireRuntimeOnly) { Write-Host 'Private runtime acquired and verified; no source diagnostic replay'; return }
    if ($VerifyRuntimeOnly) { Write-Host 'Verified parent runtime; no download or diagnostic replay'; return }
    $phase='diagnostic'
    $nativeOutput = ''; $nativeExit = $null
    $env:BCE_ALPHA_RUNTIME_LOCK_SHA256=$lockHash
    $python=Join-Path $runtime ('python\'+$spec.python_key+'\python.exe')
    $diagArgs = @('-I','-B',(Join-Path $alphaRoot 'diagnostic.py'),'--report',$report)
    if ($DeltaDiagnostic) { $diagArgs += '--delta-only' }
    & $python @diagArgs
    $code=$LASTEXITCODE
    Write-Host ('Diagnostic: '+$report)
    if ($code -ne 0) { throw ('Diagnostic did not pass (exit '+$code+')') }
    if (-not $DiagnosticOnly) {
        $phase='start_center'
        Invoke-Checked $python @('-I','-B',(Join-Path $root 'app\start_center.py'))
    }
} catch {
    Write-Host ('BCE HOLD: '+$phase+' — '+$_.Exception.Message)
    # Even absent Python, return a structured, privacy-minimal failure report.
    # Preserve all partial stage contents; runtime and user files are never deleted.
    $failureErrorType=$_.Exception.GetType().Name
    $failureMessage=$_.Exception.Message.Replace($root,'<BCE_ROOT>')
    $failureNative=$nativeOutput.Replace($root,'<BCE_ROOT>')
    if ($env:USERPROFILE) { $failureMessage=$failureMessage.Replace($env:USERPROFILE,'<USER_HOME>'); $failureNative=$failureNative.Replace($env:USERPROFILE,'<USER_HOME>') }
    if ($env:TEMP) { $failureMessage=$failureMessage.Replace($env:TEMP,'<TEMP>'); $failureNative=$failureNative.Replace($env:TEMP,'<TEMP>') }
    if ($failureMessage.Length -gt 500) { $failureMessage=$failureMessage.Substring(0,500) }
    if (Test-Path -LiteralPath $report) { $priorReport=$report; $report=Join-Path $root ('BCE_Diagnostic_Error_'+$runId+'.zip') } else { $priorReport=$null }
    if (-not (Test-Path -LiteralPath $report)) {
        try {
            $failure = Join-Path $root ('.bce-alpha-failure-'+$runId)
            [IO.Directory]::CreateDirectory($failure) | Out-Null
            @{schema='BCE-ALPHA-DIAGNOSTIC-1';status='HOLD';phase=$phase;error_type=$failureErrorType;detail=$failureMessage;native_exit=$nativeExit;native_output=$failureNative;lock_sha256=$lockHash} |
                ConvertTo-Json | Set-Content -LiteralPath (Join-Path $failure 'report.json') -Encoding UTF8
            $items=@((Join-Path $failure 'report.json'))
            if ($priorReport) { $items+=@($priorReport) }
            Compress-Archive -LiteralPath $items -DestinationPath $report
            Write-Host ('Diagnostic: '+$report)
        } catch { Write-Host 'Automatic failure report unavailable; preserve console error.' }
    }
    exit 2
} finally { if ($null -ne $parentLease) { $parentLease.Dispose() }; if ($null -ne $lease) { $lease.Dispose() } }
