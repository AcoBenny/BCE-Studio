"""Explicit caller-controlled selection and attachment; not a host hook."""
from pathlib import Path
import importlib
import re
import sys

VERSION = "0.9.0-rc.1"
HERE = Path(__file__).resolve().parent

def select(selector, *, auto_cap=3):
    if not isinstance(selector,str) or not re.fullmatch(r"RCA(?:-(?:OFF|AUTO|[0-9]|10))?",selector.strip().upper()):
        raise ValueError("one explicit RCA selector required")
    if type(auto_cap) is not int or not 1<=auto_cap<=10:
        raise ValueError("AUTO cap outside 1..10")
    chosen=selector.strip().upper()
    mode="3" if chosen=="RCA" else chosen[4:]
    mode="0" if mode=="OFF" else mode
    cap=auto_cap if mode=="AUTO" else int(mode)
    return {"version":VERSION,"selector":chosen,"mode":mode,"cap":cap,
            "enabled":cap>0,"assurance":"EXPLICIT_LOCAL_SELECTION_ONLY","host_activation":"NOT_VERIFIED"}

def attach(selector, journal, contract, scope, checkpoint, *, verifier_id,
           auto_cap=3, dependencies=(), expected_digest=None):
    """Call only from an already-authorized AEGIS coordinator."""
    s=select(selector,auto_cap=auto_cap)
    home=HERE/"RCA-beta-0.9"
    sys.path.insert(0,str(home))
    bridge=importlib.import_module("bridge")
    if Path(bridge.__file__).resolve()!=home/"bridge.py":
        raise RuntimeError("HOLD: bridge shadowing")
    obj=bridge.Bridge(journal,contract,scope,checkpoint,verifier_id=verifier_id,
                      mode=s["mode"],auto_cap=auto_cap,dependencies=dependencies,
                      expected_digest=expected_digest)
    return s,obj
