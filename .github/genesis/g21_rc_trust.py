"""Standard library only. Load this file by independently reviewed digest in a fresh host."""
import hashlib
import json
from pathlib import Path
import stat
import sys
from types import ModuleType


def require(ok):
    if not ok:
        raise ValueError("HOLD_TRUST")


def source(path, expected):
    s = path.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_ino
            and not getattr(s,"st_file_attributes",0)&1024 and 0 < s.st_size <= 1024**2)
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==expected)
    return raw


def verified_launcher(head, pin):
    """The reviewed plan pin is supplied out of band. Do not import checkout code first."""
    require(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
            and sys.version_info[:2]==(3,12) and not any(k.startswith("g21_") for k in sys.modules))
    here = Path(__file__).absolute().parent
    plan = here.parents[1]/"docs/nexus-x10/PORTABLE-CPU-DISCOVERY-PLAN.json"
    files = json.loads(source(plan,pin))["inputs"]
    source(Path(__file__),files["g21_rc_trust.py"])
    path = here/"g21_rc_launcher.py"
    raw = source(path,files[path.name])
    module = ModuleType("g21_rc_launcher")
    module.__file__ = str(path)
    exec(compile(raw,str(path),"exec"), vars(module))
    require(module.lineage(head,pin)==len(files)+1)
    return module
