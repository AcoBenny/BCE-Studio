"""Deterministic Windows Storage discovery on a verified RC byte map only."""
import json

import g21_rc_delivery as parent

HD = "docs/ann/hardware_discovery.py"
ATLAS = parent.delta.D + "atlas_dynamic.py"
COLD = parent.delta.COLD
RESOURCE = parent.delta.RESOURCE
CHANGED = {HD, ATLAS, COLD, RESOURCE}
SHA = parent.old.sha
check = parent.check

# A single implementation in the derived hardware_discovery, including worker calls.
# Only the base64-encoded directory varies. stderr carries fixed ASCII frames.
WINDOWS = rb'''
def system_probe(storage):
    import stat
    buf = C.create_unicode_buffer(32768)
    get = C.WinDLL("kernel32", use_last_error=True).GetSystemDirectoryW
    get.argtypes, get.restype = [W.LPWSTR, W.UINT], W.UINT
    if not 0 < get(buf, len(buf)) < len(buf) or C.sizeof(C.c_void_p) != 8:
        raise OSError
    system = Path(buf.value)
    if (not system.is_absolute() or not re.fullmatch("[A-Za-z]:",system.drive)
            or system.name.casefold() != "system32" or ";" in str(system)):
        raise OSError
    home = system/"WindowsPowerShell"/"v1.0"
    exe = home/"powershell.exe"
    modules = home/"Modules"
    inputs = [exe, modules/"Storage"/"Storage.psd1"] if storage else [exe]
    for item in inputs:
        for part in (*reversed(item.parents),item):
            meta = part.lstat()
            expected = stat.S_ISREG if part == item else stat.S_ISDIR
            if not expected(meta.st_mode) or meta.st_file_attributes & 1024:
                raise OSError
        if item.resolve(strict=True) != item:
            raise OSError
    # Keep the owner restricted even when launched outside Actions.
    env = {k:os.environ[k] for k in (
        "TEMP","TMP","USERPROFILE","LOCALAPPDATA","APPDATA","PROGRAMDATA",
        "ProgramFiles","ProgramFiles(x86)","PROCESSOR_ARCHITECTURE","NUMBER_OF_PROCESSORS",
        "HOMEDRIVE","HOMEPATH") if k in os.environ}
    env.update(SystemRoot=str(system.parent), WINDIR=str(system.parent),
               SystemDrive=system.drive, COMSPEC=str(system/"cmd.exe"),
               PATH=os.pathsep.join(map(str,(system,system.parent,system/"Wbem",home))),
               PSModulePath=str(modules))
    return str(exe),dict(cwd=str(home),env=env)


PS_ENV = r"$env:PSModulePath=$PSHOME+'\Modules';"
STORAGE = r"""
$ErrorActionPreference='Stop'
$WarningPreference='SilentlyContinue'
$ProgressPreference='SilentlyContinue'
$diag=[Console]::OpenStandardError()
function mark([string]$tag) {
  $bytes=[Text.Encoding]::ASCII.GetBytes($tag)
  $diag.Write($bytes,0,$bytes.Length)
  $diag.Flush()
}
try {
  mark 'S-;'
  mark 'I+;'
  Import-Module -Name ($PSHOME+'\Modules\Storage\Storage.psd1') -ErrorAction Stop
  mark 'I-;'
  mark 'F+;'
  $path=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('@FOLDER@'))
  if (![IO.Directory]::Exists($path) -or [IO.Path]::GetFullPath($path) -ne $path) {mark 'F!;';exit 2}
  mark 'F-;'
  mark 'V+;'
  $volumes=@(Storage\Get-Volume -FilePath $path)
  mark 'V-;'
  if ($volumes.Count -ne 1 -or !$volumes[0].UniqueId) {mark 'V!;';exit 3}
  $v=$volumes[0]
  mark 'P+;'
  $parts=@(Storage\Get-Partition -Volume $v)
  mark 'P-;'
  if ($parts.Count -ne 1) {mark 'P!;';exit 4}
  mark 'D+;'
  $d=@($parts | Storage\Get-Disk)
  mark 'D-;'
  if ($d.Count -ne 1 -or [string]::IsNullOrWhiteSpace($d[0].UniqueId)) {mark 'D!;';exit 5}
  mark 'H+;'
  $physical=@(Storage\Get-PhysicalDisk)
  mark 'H-;'
  mark 'U+;'
  $p=@($physical | Where-Object {$_.UniqueId -and $_.UniqueId -eq $d[0].UniqueId})
  mark 'U-;'
  if ($p.Count -ne 1) {mark 'U!;';exit 6}
  mark 'M+;'
  $media=[string]$p[0].MediaType
  mark 'M-;'
  mark 'J+;'
  $json=@{volume=$v.UniqueId;media=$media;bus=[string]$d[0].BusType}|ConvertTo-Json -Compress
  [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
  [Console]::Out.Write($json)
  [Console]::Out.Flush()
  mark 'J-;'
} catch {exit 1}
"""
'''

COMMAND = rb'''    storage = name == "powershell.exe" and args[-1].startswith(PS_ENV + STORAGE.split("@FOLDER@")[0])
    deadline = time.monotonic() + (30 if storage else 8)
    marks = b""
    exe = None
    try:
        if name == "powershell.exe":
            exe, options = system_probe(storage)
        else:
            exe, options = shutil.which(name), {}
        if not exe:
            return None
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(name,0)
        if storage:
            marks = b"S+;"
        out = subprocess.run([exe, *args], stdin=subprocess.DEVNULL, capture_output=True,
                             timeout=remaining, check=True, **options)
        if storage:
            marks += out.stderr[:61]
        return out.stdout if len(out.stdout) <= MAX_OUTPUT else None
    except (OSError, subprocess.SubprocessError) as error:
        # Windows run() kills the child and drains both pipes via communicate()
        # before re-raising TimeoutExpired. Never forward arbitrary stderr.
        if storage:
            marks += (getattr(error,"stderr",None) or b"")[:61]
        return None


'''


def probe(data):
    change = parent.delta.change
    start = data.index(b"    exe = shutil.which(name)")
    end = data.index(b"def parse_json(", start)
    data = change(data, data[start:end], COMMAND)
    data = change(data, b"def command(", WINDOWS+b"\n\ndef command(")
    data = change(data,b"def ps(script):",b"def ps(script):\n            script = PS_ENV + script")
    start = data.index(b'            data = ps("$ErrorActionPreference', data.index(b'class WindowsProbe:'))
    end = data.index(b'            if isinstance(data,dict):', start)
    return change(data,data[start:end],b'            data = ps(STORAGE.replace("@FOLDER@",encoded))\n')


def derive(original, source):
    files = dict(original)
    raw = files.pop("manifest.json")
    check(SHA(raw) == parent.MANIFEST)
    m = json.loads(raw)
    check(m["source"] == parent.SOURCE and m["files"] == parent.delta.entries(files))
    change = parent.delta.change
    files[HD] = probe(files[HD])
    for target, dependency in ((ATLAS, HD), (COLD, HD), (RESOURCE, ATLAS), (RESOURCE, COLD)):
        files[target] = change(files[target], SHA(original[dependency]).encode(),
                               SHA(files[dependency]).encode())
    check({key for key, data in files.items() if data != original[key]} == CHANGED)
    for key in CHANGED:
        compile(files[key], key, "exec")
    m.update(files=parent.delta.entries(files), source=source)
    files["manifest.json"] = (json.dumps(m, sort_keys=True, indent=2)+"\n").encode()
    return files
