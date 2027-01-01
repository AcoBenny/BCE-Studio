"""One typed media projection on the verified system Storage derivative."""
import json

import g21_discovery_delivery as parent
from g21_discovery_delta import HD, ATLAS, COLD, RESOURCE, SHA, CHANGED, check

# Check the actual provider object before JSON erases CIM and CLR types.
# No lookup by name, second provider call or conversion of strings to numbers.
PROJECTION = rb"""  $media=@{state='INVALID_TYPE'}
  $disk=$p[0]
  if ($disk -is [Microsoft.Management.Infrastructure.CimInstance]) {
    $meta=$disk.CimSystemProperties
    if ($meta.Namespace -is [string] -and $meta.ClassName -ieq 'MSFT_PhysicalDisk' -and
        $meta.Namespace.Replace('/','\') -ieq 'root\Microsoft\Windows\Storage') {
      $prop=$p[0].CimInstanceProperties['MediaType']
      if ($null -eq $prop -or $null -eq $prop.Value) {
        $media=@{state='MISSING'}
      } elseif ($prop.CimType -eq [Microsoft.Management.Infrastructure.CimType]::UInt16 -and
                $prop.Value -is [UInt16]) {
        $label=[string]$p[0].MediaType
        if ($label.Length -gt 16) {$label=''}
        $media=@{state='UINT16';code=$prop.Value;label=$label}
      }
    }
  }"""

# Keep the code/label pair private to the subprocess boundary. The owner
# observer and the ordinary classifier receive only the resulting enum.
CLASSIFY = rb'''def cim_medium(media):
    if media is None or media == {"state":"MISSING"}:
        return "MISSING"
    if (type(media) is not dict or set(media) != {"state","code","label"}
            or media["state"] != "UINT16" or type(media["code"]) is not int
            or not 0 <= media["code"] <= 65535):
        return "INVALID_TYPE"
    code, label = media["code"], media["label"]
    name = {0:"Unspecified", 3:"HDD", 4:"SSD", 5:"SCM"}.get(code)
    if type(label) is not str or (label != str(code) and label != name):
        return "CONFLICT"
    return name.upper() if name else "OTHER"


def parse_json(raw, *, storage=False):
    try:
        data = json.loads(raw) if raw else None
        if storage and type(data) is dict:
            data["media"] = cim_medium(data.get("media"))
        return data'''


def probe(data):
    change = parent.delta.change
    data = change(data, b'  $media=[string]$p[0].MediaType', PROJECTION)
    data = change(data, b'$d[0].BusType}|ConvertTo-Json -Compress',
                  b'$d[0].BusType}|ConvertTo-Json -Depth 3 -Compress')
    data = change(data, b'def parse_json(raw):\n    try:\n        return json.loads(raw) if raw else None',
                  CLASSIFY)
    data = change(data, b'def ps(script):', b'def ps(script, *, storage=False):')
    data = change(data, b'"-Command",script]))', b'"-Command",script]), storage=storage)')
    return change(data, b'ps(STORAGE.replace("@FOLDER@",encoded))',
                  b'ps(STORAGE.replace("@FOLDER@",encoded), storage=True)')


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
