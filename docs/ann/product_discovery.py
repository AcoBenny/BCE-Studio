"""Bounded opt-in local candidates; discovery never confers execution authority."""
import os
from pathlib import Path
import stat
import time

import hardware_discovery as hd

MAX_ENTRIES = 10000
MAX_RESULTS = 128
MAX_DEPTH = 5
PINNED_NAME = "llama-b13667-bin-win-cpu-x64.zip"

def plain_path(value):
    if type(value) is not str or not value or len(value)>4096:
        raise ValueError("HOLD_DISCOVERY_ROOT")
    p=Path(value)
    if not p.is_absolute() or ".." in p.parts or value.startswith(("\\\\","//")):
        raise ValueError("HOLD_DISCOVERY_ROOT")
    for item in [*reversed(p.parents),p]:
        s=item.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s,"st_file_attributes",0)&1024:
            raise ValueError("HOLD_DISCOVERY_REPARSE")
    if not p.is_dir():
        raise ValueError("HOLD_DISCOVERY_ROOT")
    return p

def discover(root):
    root=plain_path(root)
    pending=[(root,0)]
    found=[]; visited=0; skipped=0; partial=False; depth_limited=False
    deadline=time.monotonic()+3
    while pending and not partial:
        folder,depth=pending.pop()
        try:
            with os.scandir(plain_path(str(folder))) as entries:
                for e in entries:
                    if visited>=MAX_ENTRIES or len(found)>=MAX_RESULTS or time.monotonic()>=deadline:
                        partial=True;break
                    visited+=1
                    try:
                        s=e.stat(follow_symlinks=False)
                        if stat.S_ISLNK(s.st_mode) or getattr(s,"st_file_attributes",0)&1024:
                            skipped+=1;continue
                        if stat.S_ISDIR(s.st_mode):
                            if depth<MAX_DEPTH:pending.append((Path(e.path),depth+1))
                            else: depth_limited=True
                            continue
                        if not stat.S_ISREG(s.st_mode):continue
                        name=e.name.lower()
                        if name.endswith(".gguf"):kind="GGUF"
                        elif name==PINNED_NAME:kind="PINNED_ARCHIVE_CANDIDATE"
                        elif name.startswith("llama") and name.endswith((".exe",".zip")):kind="OTHER_RUNTIME_HOLD"
                        else:continue
                        found.append(dict(name=e.name,path=e.path,bytes=s.st_size,kind=kind,status="NOT_VALIDATED"))
                    except OSError:skipped+=1
        except (OSError,ValueError):skipped+=1
    return dict(status="DISCOVERY_PARTIAL" if partial or skipped or depth_limited else "DISCOVERY_COMPLETE",
                candidates=sorted(found,key=lambda r:(r["kind"],r["name"].casefold())),
                entries=visited,skipped=skipped,real_dispatches=0)

def hardware(root):
    root=plain_path(root)
    r=hd.discover(root)
    return dict(status="HOST_METADATA_ONLY",cpu=r["cpu"],ram=r["ram"],
                storage={k:r["storage"].get(k) for k in ("medium","free_bytes","total_bytes")},
                gpu=[{k:x.get(k) for k in ("name","vram_total","vram_free")} for x in (r["accelerators"]["nvidia_metadata"] or [])],
                sample_at=r["sample_at"],admission="HOLD",real_dispatches=0)
