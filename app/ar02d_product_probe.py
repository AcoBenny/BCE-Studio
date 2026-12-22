"""Targeted Windows integration probe; disposable workspace and owned C25 stage."""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import urllib.request
import shutil
import re

import launch
import start_center
import arena_service
import native_runtime
core=launch.core
ROOT=launch.REPO
sys.path.insert(0,str(ROOT/"research/mb2-neural/c25"))
import assembly

def check(payload,engine):
    r=sp.run([sys.executable,"-I","-B",str(payload/"app/launch.py"),"--selftest","--engine",engine],
        stdout=sp.PIPE,stderr=sp.STDOUT,text=True,timeout=90)
    print(r.stdout,flush=True)
    return r.returncode==0 and "BCE SELFTEST" in r.stdout and ("Rust native" if engine=="native" else "Python reference") in r.stdout

def main():
    assert os.name=="nt"
    assert native_runtime.available()
    assert next(iter(start_center.MODES.values()))==("symbolic","native")
    assert set(start_center.MODES.values())=={("symbolic","native"),("symbolic","reference"),("c17",None),("hybrid",None),("gguf",None)}
    with tempfile.TemporaryDirectory(prefix="bce-product-") as temp:
        t=Path(temp); workspace=t/"workspace"; workspace.mkdir()
        args=start_center.command_for({"mode":"Symbolic — native","workspace":str(workspace)})
        assert args[-2:]==["--engine","native"]
        assert start_center.command_for({"mode":"Symbolic — reference","workspace":str(workspace)})[-2:]==["--engine","reference"]
        active=start_center.Session(args)
        try:
            event,url=active.events.get(timeout=90)
            assert event=="ready", (event,url)
            with urllib.request.urlopen(url+"arena-info",timeout=10) as res:
                info=json.load(res)
            assert info["backend"]=="Rust native" and info["native_available"] and info["native_qualified"],info
        finally:
            active.stop()
            try: active.proc.wait(timeout=45)
            except sp.TimeoutExpired:
                active.proc.kill(); active.proc.wait(); raise
            assert active.finish()==0
        payload=t/"payload"; payload.mkdir()
        roles=assembly.attach_arena_application(payload,ROOT,converter=True,native=True)
        # Owned application payload only. No claim to a complete runtime or wrapper EXE.
        (payload/"installer").mkdir()
        shutil.copyfile(ROOT/"research/mb2-neural/c25/install_core.py",payload/"installer/install_core.py")
        roles["installer/install_core.py"]="launcher"
        ver="0.0.21-ar02d"
        manifest=core.make_manifest(payload,ver,roles); md=core.digest(manifest)
        root=core.init(t/"installed")
        core.stage(root,payload,manifest,md)
        core.activate(root,ver,md,lambda p:check(p,"native"))
        version,_=core.verify_installed(root,ver,md)
        installed=version/"payload"
        assert check(installed,"reference")
        exe=installed/"app/native/engine.exe"; original=exe.read_bytes()
        try:
            exe.write_bytes(original[:-1]+bytes([original[-1]^1]))
            try: core.verify_installed(root,ver,md)
            except (ValueError,OSError): pass
            else: raise AssertionError("Tampered installed manifest accepted")
            result=sp.run([sys.executable,"-I","-B",str(installed/"app/launch.py"),"--selftest","--engine","native"],capture_output=True,timeout=30)
            assert result.returncode!=0 and b"AR02" in result.stderr and b"BCE READY" not in result.stdout
        finally:
            exe.write_bytes(original)
        core.verify_installed(root,ver,md)
        core.deactivate(root,ver,md); core.uninstall_inactive(root,ver,md)
        assert not version.exists() and workspace.exists()
        (ROOT/"app/native-c25-manifest.json").write_bytes(manifest)
        evidence={"status":"PASS_IN_SCOPE","scope":"owned C25 application payload with hosted Python; no wrapper build","checks":["start_center_native_default","explicit_reference","converter_route_inventory","native_authenticated_arena","native_installed_launch","reference_installed_launch","tampered_manifest_refused","tampered_launch_refused","owned_uninstall"],"manifest_sha256":md,"independent":"HOLD","physical":"HOLD"}
        (ROOT/"app/native-product-evidence.json").write_bytes(core.canonical(evidence))
        print("AR02D PRODUCT_PASS "+json.dumps(evidence),flush=True)
if __name__=="__main__": main()
