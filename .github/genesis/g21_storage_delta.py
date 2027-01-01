"""One bounded Windows storage command. Operate on a verified RC byte map only."""
import json

import g21_rc_delivery as parent

HD = "docs/ann/hardware_discovery.py"
ATLAS = parent.delta.D + "atlas_dynamic.py"
COLD = parent.delta.COLD
RESOURCE = parent.delta.RESOURCE
CHANGED = {HD, ATLAS, COLD, RESOURCE}
SHA = parent.old.sha
check = parent.check

# Match the existing WindowsProbe.collect invocation without changing its script,
# injection interface, output bound, normalization or subprocess error handling.
DEADLINE = b'''timeout=(30 if name == "powershell.exe" and len(args) == 5
                                      and args[:4] == ["-NoLogo", "-NoProfile", "-NonInteractive", "-Command"]
                                      and "$v=Get-Volume -FilePath $path;" in args[4]
                                      and "$d=@(Get-Partition -Volume $v | Get-Disk);" in args[4]
                                      and "$p=@(Get-PhysicalDisk |" in args[4] else 8), check=True'''


def derive(original, source):
    files = dict(original)
    raw = files.pop("manifest.json")
    check(SHA(raw) == parent.MANIFEST)
    m = json.loads(raw)
    check(m["source"] == parent.SOURCE and m["files"] == parent.delta.entries(files))
    change = parent.delta.change
    files[HD] = change(files[HD], b"timeout=8, check=True", DEADLINE)
    for target, dependency in ((ATLAS, HD), (COLD, HD), (RESOURCE, ATLAS), (RESOURCE, COLD)):
        files[target] = change(files[target], SHA(original[dependency]).encode(),
                               SHA(files[dependency]).encode())
    check({key for key, data in files.items() if data != original[key]} == CHANGED)
    for key in CHANGED:
        compile(files[key], key, "exec")
    m.update(files=parent.delta.entries(files), source=source)
    files["manifest.json"] = (json.dumps(m, sort_keys=True, indent=2)+"\n").encode()
    return files
