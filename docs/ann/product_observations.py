"""Read-only bounded advisory statistics for already exported measured receipts."""
import json
import os
import stat
from statistics import median

import hardware_governor as h
import local_preflight as export

MAX_ENTRIES=512
MAX_OBSERVATIONS=64
SCOPE=("model_sha256","map_sha256","runtime_sha256","strategy_sha256",
       "hardware_sha256","volume_sha256","role")


def baseline(folder, identity):
    # Caller verifies the same host/SSD scope before invoking. Never promote/route.
    values=[];seen=set();examined=0;partial=False
    if not all(h.digest(identity.get(k)) for k in SCOPE[:-1]) or identity.get("role") not in h.ROLES:
        return dict(status="HOLD_OBSERVATION_IDENTITY",authority=False,count=0)
    with os.scandir(folder) as entries:
        for i,entry in enumerate(entries):
            if i>=MAX_ENTRIES or examined>=MAX_OBSERVATIONS:
                partial=True;break
            if not entry.name.startswith("bce-ann-preflight-") or not entry.name.endswith(".json"):continue
            examined+=1
            try:
                # Reject links and use the same held descriptor for the whole bounded read.
                # Windows DirEntry.stat reports zero device/inode; use path stat for identity.
                st=os.stat(entry.path,follow_symlinks=False)
                if not stat.S_ISREG(st.st_mode) or getattr(st,"st_file_attributes",0)&1024 or st.st_size>export.MAX_REPORT:continue
                with open(entry.path,"rb") as f:
                    actual=os.fstat(f.fileno())
                    if not stat.S_ISREG(actual.st_mode) or getattr(actual,"st_file_attributes",0)&1024:continue
                    if not st.st_ino or (actual.st_dev,actual.st_ino,actual.st_size)!=(st.st_dev,st.st_ino,st.st_size):continue
                    raw=f.read(export.MAX_REPORT+1)
                if len(raw)>export.MAX_REPORT:continue
                envelope=json.loads(raw);r=envelope["report"];digest=envelope["sha256"]
                if digest in seen or h.identity(r)!=digest:continue
                if (r.get("schema")!="BCE-ANN-MEASURED-OBSERVATION-1" or r.get("origin")!="MEASURED_NOT_EQUIVALENCE"
                    or r.get("authority") is not False or r.get("policy_promotion") is not False
                    or r.get("release")!="OWNED_JOB_EXIT" or any(r.get(k)!=identity[k] for k in SCOPE)):continue
                elapsed=r["wall_us"];tokens=r["tokens"]["tokens_predicted"]
                if not h.integer(elapsed) or elapsed<=0 or type(tokens) is not int or not 1<=tokens<=2048:continue
                values.append((elapsed,tokens));seen.add(digest)
            except (OSError,ValueError,TypeError,KeyError,AttributeError):continue
    return dict(status="ADVISORY_MEASURED_HISTORY" if values else "NO_MEASURED_HISTORY",
                count=len(values),partial=partial,median_wall_us=median(v[0] for v in values) if values else None,
                median_tokens_per_second=round(median(v[1]*1e6/v[0] for v in values),2) if values else None,
                authority=False,equivalence="NOT_ESTABLISHED",promotion=False)
