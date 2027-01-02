"""One disposable CPU experiment. Never assert SSD or permit a policy write on CIM 0."""
import json
import g21_cim_delivery as parent
from g21_discovery_delta import HD, ATLAS, COLD, RESOURCE, SHA, check

D = parent.delta.D
PILOT, MEMORY, OBS = ("docs/ann/"+k+".py" for k in ("alpha_pilot","policy_memory","product_controller"))
START, CTRL, STORE = (D+"g21_"+k+".py" for k in ("policy_store","portable_controller","portable_store"))
CHANGED = {HD, PILOT, MEMORY, OBS, START, CTRL, STORE, ATLAS, COLD, RESOURCE}


def derive(original, source):
    files = dict(original)
    raw = files.pop("manifest.json")
    check(SHA(raw) == parent.MANIFEST)
    m = json.loads(raw)
    check(m["source"] == parent.SOURCE and m["files"] == parent.delta.entries(files))

    def edit(key, old, new):
        files[key] = parent.delta.change(files[key], old.encode(), new.encode())

    # parse_json(storage=True) has already validated type, value and label.
    edit(HD, 'storage = dict(medium=data.get("media")', 'storage = dict(trial_zero=data.get("media")=="UNSPECIFIED", medium=data.get("media")')
    files[HD] += b'''

def trial_storage(host):
    s = host["storage"]
    return s["medium"] == "SSD" or (
        s["medium"] == "UNKNOWN" and s.get("trial_zero") is True
        and s.get("identity_source") == "WINDOWS_NATIVE_GUID_SERIAL"
        and s.get("source") == "Windows Storage volume/disk association")
'''
    edit(START, 'host["storage"]["medium"] == "SSD" and product.h.digest', 'product.hd.trial_storage(host) and product.h.digest')
    edit(CTRL, 'host["storage"]["medium"] == work_host["storage"]["medium"] == "SSD"',
         'host["storage"]["medium"] == work_host["storage"]["medium"] and ps.product.hd.trial_storage(host) and ps.product.hd.trial_storage(work_host)')
    edit(PILOT, 'and host["storage"]["medium"]=="SSD"):',
         'and (host["storage"]["medium"]=="SSD" or (cpu_only and hd.trial_storage(host)))):')
    edit(PILOT, 'result["storage_verified"]=True',
         'result["trial_zero"]=host["storage"]["medium"]=="UNKNOWN"\n                result["storage_verified"]=True')
    edit(PILOT, 'current=sample_host(source.path.parent,hardware,volume,medium,scope)',
         'current=sample_host(source.path.parent,hardware,volume,medium,scope)\n                        current["trial_zero"]=not gpu and medium=="UNKNOWN" and hd.trial_storage(host) and hd.trial_storage(work_host)')
    edit(MEMORY, 'snapshot.get("storage_medium") == "SSD" and snapshot.get("volume_sha256")',
         '(snapshot.get("storage_medium") == "SSD" or (not write and snapshot.get("storage_medium")=="UNKNOWN" and snapshot.get("trial_zero") is True)) and snapshot.get("volume_sha256")')
    edit(STORE, 'result["medium"] == "SSD"', '(result["medium"] == "SSD" or (result["medium"]=="UNKNOWN" and result.get("trial_zero") is True))')
    edit(OBS, 'host.get("storage",{}).get("medium")!="SSD"',
         'not hd.trial_storage(host) or host["storage"]["medium"]!=r["policy"]["medium"]')
    for target, deps in ((ATLAS,(HD,PILOT)),(COLD,(HD,PILOT,MEMORY,OBS)),(RESOURCE,(ATLAS,COLD))):
        for dep in deps:
            edit(target,SHA(original[dep]),SHA(files[dep]))
    check({key for key, data in files.items() if data != original[key]} == CHANGED)
    for key in CHANGED:
        compile(files[key], key, "exec")
    m.update(files=parent.delta.entries(files), source=source)
    files["manifest.json"] = (json.dumps(m, sort_keys=True, indent=2)+"\n").encode()
    return files
