# Windows PowerShell 5.1; no Python prerequisite for integrity/recovery.
[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$Payload,
 [Parameter(Mandatory=$true)][ValidatePattern('^[a-fA-F0-9]{64}$')][string]$ManifestSha,
 [ValidateSet('Install','Preflight')][string]$Mode='Install',
 [string]$RecoveryZip='', [string]$RecoverySha='',
 [switch]$Hosted
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$stage=$null
$phase='platform'
function Need([bool]$ok,[string]$code) { if (-not $ok) { throw $code } }
# In-box .NET Framework compiler; if policy prohibits it, HOLD, never bypass.
function InitializeNative {
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
public static class BceSdmNative {
 [StructLayout(LayoutKind.Sequential)] public struct Info {
  public uint attr, c1,c2,a1,a2,w1,w2,vol,sizeHi,sizeLo,links,indexHi,indexLo;
 }
 [DllImport("kernel32.dll",SetLastError=true)]
 static extern bool GetFileInformationByHandle(SafeFileHandle h,out Info info);
 [DllImport("kernel32.dll")] static extern void GetNativeSystemInfo(IntPtr p);
 public static bool IsAmd64() {
  IntPtr p=Marshal.AllocHGlobal(64);
  try { GetNativeSystemInfo(p); return Marshal.ReadInt16(p)==9; }
  finally { Marshal.FreeHGlobal(p); }
 }
 public static bool IsSingleFile(FileStream f) {
  Info i; if(!GetFileInformationByHandle(f.SafeFileHandle,out i))
   throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
  return i.links==1 && (i.attr & 0x410)==0;
 }
}
'@
}
function LocalPath([string]$p) {
 $full=[IO.Path]::GetFullPath($p)
 Need ($full -match '^[A-Za-z]:\\' -and $full.Substring(2) -notmatch ':') 'LOCAL_PATH_REQUIRED'
 $drive=[IO.DriveInfo]::new($full.Substring(0,3))
 Need ($drive.DriveType -in @([IO.DriveType]::Fixed,[IO.DriveType]::Removable)) 'LOCAL_DRIVE_REQUIRED'
 $full
}
function SafePath([string]$p) {
 $full=LocalPath $p
 $item=Get-Item -LiteralPath $full -Force
 Need (-not ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'REPARSE_POINT'
 $parent=if ($item.PSIsContainer) {$item.Parent} else {$item.Directory}
 while ($null -ne $parent) {
  Need (-not ($parent.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'REPARSE_ANCESTOR'
  $parent=$parent.Parent
 }
 $item
}
function SafeRelative([string]$n) {
 Need ($n.Length -gt 0 -and $n.Length -le 240) 'PATH_LENGTH'
 foreach ($part in $n.Split('/')) {
  Need ($part -match '^[A-Za-z0-9._-]+$' -and $part -notin @('.','..') -and -not $part.EndsWith('.')) 'UNSAFE_RELATIVE_PATH'
  Need ($part -notmatch '^(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)') 'DEVICE_PATH'
 }
}
function HashFile([string]$p,[long]$max) {
 $item=SafePath $p
 Need (-not $item.PSIsContainer -and $item.Length -le $max) 'FILE_BOUND'
 $f=[IO.File]::Open($item.FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 try {
  Need ([BceSdmNative]::IsSingleFile($f)) 'HARDLINK_OR_REPARSE'
  Need ($f.Length -le $max) 'FILE_BOUND'
  $hash=[Security.Cryptography.SHA256]::Create()
  try { [BitConverter]::ToString($hash.ComputeHash($f)).Replace('-','').ToLowerInvariant() }
  finally { $hash.Dispose() }
 } finally { $f.Dispose() }
}
function CheckPayload([string]$root) {
 $root=(SafePath $root).FullName.TrimEnd('\')
 Need ((Get-Item -LiteralPath $root).PSIsContainer) 'PAYLOAD_DIRECTORY'
 $mp=Join-Path $root 'manifest.json'
 Need ((HashFile $mp 131072) -eq $ManifestSha.ToLowerInvariant()) 'MANIFEST_PIN'
 $m=Get-Content -LiteralPath $mp -Raw -Encoding UTF8 | ConvertFrom-Json
 Need ($m.version -ceq '0.7-candidate') 'MANIFEST_VERSION'
 $expected=[Collections.Generic.Dictionary[string,object]]::new([StringComparer]::OrdinalIgnoreCase)
 $dirs=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
 foreach ($entry in $m.files.PSObject.Properties) {
  SafeRelative $entry.Name
  Need (-not $expected.ContainsKey($entry.Name) -and $entry.Name -ne 'manifest.json') 'MANIFEST_COLLISION'
  Need ($entry.Value.sha256 -cmatch '^[a-f0-9]{64}$' -and $entry.Value.size -ge 0 -and $entry.Value.size -le 268435456) 'MANIFEST_ENTRY'
  $expected.Add($entry.Name,$entry.Value)
  $pieces=$entry.Name.Split('/')
  for ($j=1;$j -lt $pieces.Length;$j++) { $null=$dirs.Add(($pieces[0..($j-1)] -join '/')) }
 }
 Need ($expected.Count -gt 0 -and $expected.Count -le 512) 'MANIFEST_COUNT'
 foreach ($n in @('runtime/python.exe','runtime/python314.dll','runtime/vcruntime140.dll','app/engine.exe','package.py','START.cmd','sdm/runtime_probe.py','sdm/smoke.py')) {
  Need ($expected.ContainsKey($n)) 'REQUIRED_COMPONENT'
 }
 $todo=[Collections.Generic.Stack[string]]::new()
 $todo.Push($root); $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
 [long]$total=0; $scanned=0
 while ($todo.Count -gt 0) {
  foreach ($entry in Get-ChildItem -LiteralPath ($todo.Pop()) -Force) {
   Need (-not ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'REPARSE_POINT'
   $scanned++; Need ($scanned -le 1024) 'PAYLOAD_TREE_BOUND'
   $name=$entry.FullName.Substring($root.Length+1).Replace('\','/')
   SafeRelative $name
   if ($entry.PSIsContainer) {Need ($dirs.Contains($name)) 'EXTRA_DIRECTORY';$todo.Push($entry.FullName);continue}
   if ($name -ceq 'manifest.json') {continue}
   Need ($expected.ContainsKey($name) -and $seen.Add($name)) 'EXTRA_OR_DUPLICATE_FILE'
   $v=$expected[$name]; $total+=$entry.Length
   Need ($total -le 268435456 -and $entry.Length -eq $v.size) 'PAYLOAD_SIZE'
   Need ((HashFile $entry.FullName 268435456) -ceq $v.sha256) 'PAYLOAD_HASH'
  }
 }
 Need ($seen.Count -eq $expected.Count) 'MISSING_COMPONENT'
 Need ((HashFile $mp 131072) -eq $ManifestSha.ToLowerInvariant()) 'MANIFEST_CHANGED'
 $root
}
function RecoverPayload([string]$zip,[string]$sha,[string]$dest) {
 Need ($sha -match '^[a-fA-F0-9]{64}$') 'RECOVERY_SHA_REQUIRED'
 $zip=(SafePath $zip).FullName
 Need ((HashFile $zip 62914560) -eq $sha.ToLowerInvariant()) 'RECOVERY_ZIP_HASH'
 Add-Type -AssemblyName System.IO.Compression
 Add-Type -AssemblyName System.IO.Compression.FileSystem
 # Keep the verified bytes open without write/delete sharing through extraction.
 $f=[IO.File]::Open($zip,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
 try {
  Need ([BceSdmNative]::IsSingleFile($f) -and $f.Length -le 62914560) 'RECOVERY_FILE'
  $h=[Security.Cryptography.SHA256]::Create()
  try { $actual=[BitConverter]::ToString($h.ComputeHash($f)).Replace('-','').ToLowerInvariant() }
  finally {$h.Dispose()}
  Need ($actual -eq $sha.ToLowerInvariant()) 'RECOVERY_CHANGED'
  $f.Position=0
  $z=[IO.Compression.ZipArchive]::new($f,[IO.Compression.ZipArchiveMode]::Read,$true)
  try {
   Need ($z.Entries.Count -le 520) 'ZIP_COUNT'
   $names=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
   [long]$total=0
   foreach ($e in $z.Entries) {
    SafeRelative $e.FullName
    Need ($names.Add($e.FullName)) 'ZIP_COLLISION'
    $total+=$e.Length
    Need ($total -le 268435456) 'ZIP_EXPANSION_LIMIT'
    if (-not $e.FullName.StartsWith('payload/',[StringComparison]::Ordinal)) {continue}
    $name=$e.FullName.Substring(8)
    $out=Join-Path $dest ($name.Replace('/','\'))
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($out)) | Out-Null
    $src=$e.Open()
    try {
     $dst=[IO.File]::Open($out,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
     try {
      $buffer=New-Object byte[] 65536; [long]$count=0
      while (($n=$src.Read($buffer,0,$buffer.Length)) -gt 0) {
       $count+=$n; Need ($count -le $e.Length) 'ZIP_ENTRY_OVERFLOW';$dst.Write($buffer,0,$n)
      }
      Need ($count -eq $e.Length) 'ZIP_ENTRY_TRUNCATED'
     } finally {$dst.Dispose()}
    } finally {$src.Dispose()}
   }
  } finally {$z.Dispose()}
 } finally {$f.Dispose()}
 CheckPayload $dest
}
function RunProbe([string]$root) {
 $exe=Join-Path $root 'runtime\python.exe'
 $i=[Diagnostics.ProcessStartInfo]::new()
 $i.FileName=$exe; $i.WorkingDirectory=$root; $i.UseShellExecute=$false
 $i.Arguments='-B -I -S sdm\runtime_probe.py --runtime runtime --app app --smoke sdm\smoke.py'
 $i.EnvironmentVariables['PATH']=$env:SystemRoot+'\System32;'+$env:SystemRoot
 foreach ($k in @('PYTHONPATH','PYTHONHOME','PYTHONSTARTUP','PYTHONUSERBASE')) {$i.EnvironmentVariables.Remove($k)}
 $proc=[Diagnostics.Process]::Start($i)
 try {
  if (-not $proc.WaitForExit(180000)) { $proc.Kill(); $proc.WaitForExit(); throw 'PROBE_TIMEOUT' }
  Need ($proc.ExitCode -eq 0) ('RUNTIME_PROBE_EXIT_'+$proc.ExitCode)
 } finally {$proc.Dispose()}
}
try {
 InitializeNative
 Need (-not $Hosted -or $Mode -eq 'Preflight') 'HOSTED_PREFLIGHT_ONLY'
 Need ([Environment]::Is64BitProcess -and [BceSdmNative]::IsAmd64()) 'NATIVE_AMD64_REQUIRED'
 $os=Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
 $build=[int]$os.CurrentBuildNumber
 if ($Hosted) {Need ($build -ge 17763) 'HOST_BUILD'}
 else {
  Need ($os.InstallationType -eq 'Client' -and $build -ge 22000) 'WINDOWS_11_X64_REQUIRED'
  # Association presence only; interactive browser launch is separately qualified.
  $choice=Get-ItemProperty -LiteralPath 'HKCU:\Software\Microsoft\Windows\Shell\Associations\UrlAssociations\http\UserChoice' -ErrorAction SilentlyContinue
  $prog=if ($null -ne $choice -and $choice.PSObject.Properties['ProgId']) {$choice.ProgId} else {'http'}
  Need ($prog -match '^[A-Za-z0-9._-]+$') 'BROWSER_ASSOCIATION'
  $key=[Microsoft.Win32.Registry]::ClassesRoot.OpenSubKey($prog+'\shell\open\command')
  Need ($null -ne $key) 'BROWSER_REQUIRED'
  try {Need (-not [string]::IsNullOrWhiteSpace([string]$key.GetValue(''))) 'BROWSER_REQUIRED'} finally {$key.Dispose()}
 }
 $phase='integrity'
 $recovered=$false
 try { $root=CheckPayload $Payload } catch {
  Write-Host 'SDM: local payload missing or damaged; no external download.'
  if ($Mode -eq 'Install' -and -not $RecoveryZip) {
   if ((Read-Host 'Recover from the original trusted ZIP? Type YES to continue') -cne 'YES') {throw 'RECOVERY_DECLINED'}
   $RecoveryZip=Read-Host 'Local ZIP path (without surrounding quotes)'
   $RecoverySha=Read-Host 'SHA-256 from the independent trusted delivery receipt'
  }
  Need (-not [string]::IsNullOrWhiteSpace($RecoveryZip)) 'TRUSTED_LOCAL_KIT_REQUIRED'
  $phase='local-recovery'
  $temp=(SafePath ([IO.Path]::GetTempPath())).FullName
  Need (([IO.DriveInfo]::new([IO.Path]::GetPathRoot($temp))).AvailableFreeSpace -ge 268435456) 'RECOVERY_DISK_SPACE'
  $stage=Join-Path $temp ('BCE-SDM-'+[Guid]::NewGuid().ToString('N'))
  Need (-not (Test-Path -LiteralPath $stage)) 'STAGE_COLLISION'
  [IO.Directory]::CreateDirectory($stage) | Out-Null
  $dest=Join-Path $stage 'payload'
  [IO.Directory]::CreateDirectory($dest) | Out-Null
  $root=RecoverPayload $RecoveryZip $RecoverySha $dest
  $recovered=$true
 }
 $phase='native-probe'
 $null=CheckPayload $root
 RunProbe $root
 $null=CheckPayload $root
 Write-Host ('BCE_SDM_PREFLIGHT_PASS recovered='+$recovered+' hosted='+[bool]$Hosted)
 if ($Mode -eq 'Install') {
  $phase='existing-lifecycle'
  $local=(SafePath $env:LOCALAPPDATA).FullName
  $drive=[IO.DriveInfo]::new([IO.Path]::GetPathRoot($local))
  Need ($drive.DriveType -eq [IO.DriveType]::Fixed -and $drive.AvailableFreeSpace -ge 268435456) 'INSTALL_DISK_OR_PATH'
  $product=Join-Path $local 'BCEStudio'
  foreach ($candidate in @($product,(Join-Path $product 'workspace'),(Join-Path $product 'app-0.7-candidate'))) {
   if (Test-Path -LiteralPath $candidate) {Need ((SafePath $candidate).PSIsContainer) 'INSTALL_PATH'}
  }
  $env:PATH=$env:SystemRoot+'\System32;'+$env:SystemRoot
  Push-Location -LiteralPath $root
  try {
   & (Join-Path $root 'runtime\python.exe') -B -I -S (Join-Path $root 'package.py') install
   Need ($LASTEXITCODE -eq 0) 'INSTALL_REFUSED_OR_FAILED'
  } finally {Pop-Location}
  Write-Host 'SDM: install command completed; browser readiness is separate.'
 }
 exit 0
} catch {
 # No arbitrary remote instructions, downloads, elevation or global runtime repair.
 Write-Host ('BCE_SDM_HOLD phase='+$phase+' reason='+$_.Exception.Message)
 exit 1
} finally {
 if ($null -ne $stage -and (Test-Path -LiteralPath $stage)) {
  # Only private staging generated by this invocation, never an installed app/workspace.
  $stageItem=Get-Item -LiteralPath $stage -Force
  try {
   $null=SafePath $stage
   $pending=[Collections.Generic.Stack[string]]::new();$pending.Push($stage)
   $n=0
   while ($pending.Count -gt 0) {
    foreach ($item in Get-ChildItem -LiteralPath ($pending.Pop()) -Force) {
     $n++;Need ($n -le 1024 -and -not ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'CLEANUP_UNSAFE'
     if ($item.PSIsContainer) {$pending.Push($item.FullName)}
    }
   }
   Remove-Item -LiteralPath $stage -Recurse -Force
  } catch {Write-Host 'SDM: temporary recovery stage retained; review manually.'}
 }
}
