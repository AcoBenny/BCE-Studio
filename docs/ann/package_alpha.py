"""Model-free ANN packaging, manifest validation, native-launcher/no-model smoke."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zipfile
import product_runtime as engine

ROOT=Path(__file__).resolve().parents[2]
ANN=ROOT/"docs/ann"
MODULES=("alpha_pilot","gpu_offload","backend_bridge","hardware_governor","hardware_discovery","ggml_native_probe",
         "pilot_qualification","local_preflight","local_registration","provider_observer","model_map",
         "navigator","policy_memory","real_model_probe","product_controller","product_server","product_discovery","product_settings","product_chat","product_observations","product_runtime","product_diagnostic")
EXTRA=("ann_ui.html","ann_ui.css","ann_ui.js","ALPHA_PRODUCT.md")
DEPS=("research/bce-executable-memory/BCE-RACA/cognitive_frames.py",
      "research/bce-executable-memory/BCE-RACA/cog004_resources.py",
      "research/bce-executable-memory/BCE-FCR015/gguf_inspector.py",
      "research/bce-executable-memory/BCE-FCR015/conversion_contracts.py")


def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def manifest(folder,source,kind):
    rows={p.relative_to(folder).as_posix():digest(p) for p in sorted(folder.rglob("*")) if p.is_file()}
    return dict(schema="BCE-ANN-ALPHA-PACKAGE-1",source=source,kind=kind,
                python=platform.python_version(),files=rows,model_included=False)


def verify(folder):
    m=json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
    actual={p.relative_to(folder).as_posix():digest(p) for p in folder.rglob("*")
            if p.is_file() and p!=folder/"manifest.json"}
    if actual!=m["files"] or any(p.lower().endswith((".gguf",".safetensors",".onnx")) for p in actual):
        raise RuntimeError("HOLD_PACKAGE_MANIFEST")
    return m


def pe_x64(path):
    with path.open("rb") as f:
        if f.read(2)!=b"MZ":raise RuntimeError("HOLD_PE")
        f.seek(60);offset=struct.unpack("<I",f.read(4))[0]
        f.seek(offset)
        if f.read(6)!=b"PE\0\0\x64\x86":raise RuntimeError("HOLD_PE_X64")


def stage(folder,source,windows,alpha2=False,alpha21=False,engine_archive=None,engine_license=None,alpha22=False,alpha23=False,vulkan=None):
    if vulkan:alpha23=True
    folder.mkdir()
    dest=folder/"docs/ann";dest.mkdir(parents=True)
    for name in [m+".py" for m in MODULES]+list(EXTRA):
        shutil.copy2(ANN/name,dest/name)
    for path in DEPS:
        target=folder/path;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ROOT/path,target)
    shutil.copy2(ANN/"ALPHA_PRODUCT.md",folder/"README.md")
    launcher_cmd=(ANN/"Start_BCE_ANN.cmd").read_text().replace("\r\n","\n")
    if alpha21 or alpha22 or alpha23:
        if engine_archive is None or engine_license is None:raise RuntimeError("HOLD_CPU_ENGINE_CUSTODY")
        engine.stage_engine(engine_archive,engine_license,folder/"engine")
        if vulkan:engine.stage_vulkan(vulkan,folder/"engine")
        launcher_cmd=launcher_cmd.replace("BCE-ANN-Alpha.exe","BCE-ANN-Alpha24.exe" if vulkan else "BCE-ANN-Alpha23.exe" if alpha23 else "BCE-ANN-Alpha22.exe" if alpha22 else "BCE-ANN-Alpha21.exe")
    elif alpha2:launcher_cmd=launcher_cmd.replace("BCE-ANN-Alpha.exe","BCE-ANN-Alpha2.exe")
    (folder/"Start_BCE_ANN.cmd").write_bytes(launcher_cmd.replace("\n","\r\n").encode())
    if windows:
        if platform.system()!="Windows" or struct.calcsize("P")!=8 or sys.version_info[:2]!=(3,12):
            raise RuntimeError("HOLD_WINDOWS_PYTHON_312_X64")
        base=Path(sys.base_prefix)
        runtime=folder/"runtime";runtime.mkdir()
        for p in base.iterdir():
            if p.is_file() and (p.suffix.lower() in (".exe",".dll",".pyd") or p.name.lower().startswith(("license","notice"))):
                shutil.copy2(p,runtime/p.name)
        for directory in ("Lib","DLLs"):
            shutil.copytree(base/directory,runtime/directory,
                         ignore=shutil.ignore_patterns("__pycache__","site-packages","test","tests","*.pyc"))
        if not (runtime/"python.exe").is_file() or not (runtime/"LICENSE.txt").is_file():
            raise RuntimeError("HOLD_PYTHON_BUNDLE_OR_LICENSE")
        csc=Path(os.environ["WINDIR"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        if not csc.is_file():raise RuntimeError("HOLD_CSC_MISSING")
        launcher=folder/("BCE-ANN-Alpha24.exe" if vulkan else "BCE-ANN-Alpha23.exe" if alpha23 else "BCE-ANN-Alpha22.exe" if alpha22 else "BCE-ANN-Alpha21.exe" if alpha21 else "BCE-ANN-Alpha2.exe" if alpha2 else "BCE-ANN-Alpha.exe")
        subprocess.run([str(csc),"/nologo","/target:winexe","/platform:x64",
                        "/reference:System.Windows.Forms.dll","/out:"+str(launcher),str(ANN/"alpha_launcher.cs")],check=True)
        pe_x64(launcher)
    m=manifest(folder,source,"WINDOWS_X64" if windows else "SOURCE_REQUIRES_PYTHON")
    if alpha21 or alpha22 or alpha23:m.update(product="BCE_ANN_ALPHA23" if alpha23 else "BCE_ANN_ALPHA22" if alpha22 else "BCE_ANN_ALPHA21",engine_archive_sha256=engine.native.ARCHIVE_SHA)
    elif alpha2:m["product"]="BCE_ANN_ALPHA2"
    if vulkan:m.update(product="BCE_ANN_ALPHA24",vulkan_sha256=engine.native.VULKAN_SHA)
    (folder/"manifest.json").write_text(json.dumps(m,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    verify(folder)


def smoke(folder,windows,alpha2=False,alpha21=False,alpha22=False,alpha23=False,vulkan=None):
    if vulkan:alpha23=True
    with tempfile.TemporaryDirectory(prefix="ann smoke ") as tmp:
        temp=Path(tmp);tokenfile=temp/"private-session.json"
        exe=[str(folder/("BCE-ANN-Alpha24.exe" if vulkan else "BCE-ANN-Alpha23.exe" if alpha23 else "BCE-ANN-Alpha22.exe" if alpha22 else "BCE-ANN-Alpha21.exe" if alpha21 else "BCE-ANN-Alpha2.exe" if alpha2 else "BCE-ANN-Alpha.exe"))] if windows else [sys.executable,"-E","-s","-B",str(folder/"docs/ann/product_server.py")]
        proc=subprocess.Popen(exe+["--session-only","--no-browser","--api-token-file",str(tokenfile)],cwd=temp,
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            end=time.monotonic()+20
            while not tokenfile.exists() and proc.poll() is None and time.monotonic()<end:time.sleep(.1)
            if not tokenfile.exists():raise RuntimeError("HOLD_SMOKE_START")
            # File is created exclusively then written; tolerate bounded publication delay.
            while True:
                try:auth=json.loads(tokenfile.read_text(encoding="utf-8"));break
                except ValueError:
                    if time.monotonic()>=end:raise
                    time.sleep(.1)
            port=int(auth["base_url"].rsplit(":",1)[1])
            def request(method,path,body=None,authenticated=True):
                headers={"Authorization":"Bearer "+auth["token"]} if authenticated else {}
                if body is not None:headers["Content-Type"]="application/json";body=json.dumps(body)
                c=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
                try:
                    c.request(method,path,body,headers);r=c.getresponse();return r.status,r.read()
                finally:c.close()
            checks={}
            checks["ui"]=request("GET","/")[0]==200 and request("GET","/ann_ui.js")[0]==200 and request("GET","/ann_ui.css")[0]==200
            checks["auth"]=request("GET","/api/status",authenticated=False)[0]==401
            checks["no_model"]=json.loads(request("GET","/api/status")[1])["status"]=="NOT_CONFIGURED"
            checks["no_dispatch"]=json.loads(request("POST","/api/generate",{})[1])["status"]=="HOLD_NOT_CONFIGURED"
            checks["hermes_empty"]=json.loads(request("GET","/v1/models")[1])["data"]==[]
            if alpha2 or alpha21 or alpha22 or alpha23:
                checks["provider_identity"]=json.loads(request("GET","/api/provider")[1])["status"]==("CPU_ARCHIVE_IDENTITY_MATCH_NOT_ADMITTED" if alpha21 or alpha22 or alpha23 else "HOLD_NOT_CONFIGURED")
                checks["map_hold"]=json.loads(request("POST","/api/map",{"role":"Rapid"})[1])["status"]=="HOLD_SELECTED_ROLE_UNAVAILABLE"
                checks["hermes_stream_no_model"]=request("POST","/v1/chat/completions",{"model":"Rapid","messages":[{"role":"user","content":"test"}],"stream":True})[0]==409
            if alpha21 or alpha22 or alpha23:
                cfg=json.loads(request("GET","/api/config")[1])
                checks["auto_runtime"]=cfg["runtime_status"]=="CPU_ARCHIVE_IDENTITY_MATCH_NOT_ADMITTED"
                checks["private_defaults"]=bool(cfg["defaults"]["work_dir"]) and cfg["defaults"]["archive"]==""
                # Empty file is a configuration fixture only, never dispatched.
                model=temp/"fixture.gguf";model.touch()
                status,response=request("POST","/api/config",{"models":{"Rapid":str(model)}})
                checks["single_role_no_zip"]=status==200 and json.loads(response)["status"]=="CONFIGURED_NOT_ADMITTED"
                if vulkan:
                    checks["dual_runtime"]=cfg["vulkan_status"]=="VULKAN_VERIFIED" and digest(folder/"engine"/engine.VULKAN_ASSET)==engine.native.VULKAN_SHA
                    checks["diagnostic_guard"]=request("POST","/api/diagnostic",{})[0]==409
                    checks["diagnostic_ui"]=b'id="diagnose"' in request("GET","/")[1]
                else:checks["gpu_explicit_hold"]=json.loads(request("POST","/api/generate",{"device":"GPU","authorize":True})[1])["status"]=="HOLD_NO_ENGINE_GPU_ADMISSION"
            if alpha22 or alpha23:
                status,body=request("GET","/api/status")
                checks["context_profiles"]=status==200 and json.loads(body)["capabilities"]["context_profiles"]==[256,512,1024,2048,4096]
                status,body=request("POST","/api/generate",{"authorize":True,"prompt":"test","role":"Rapid","context_tokens":1024,"max_tokens":513})
                checks["context_bound"]=status==409 and json.loads(body)["status"]=="HOLD_REQUEST_BOUND"
            if alpha23:
                status,body=request("GET","/")
                checks["live_activity_ui"]=status==200 and b'id="live-activity"' in body and b'id="hash-progress"' in body
                status,body=request("GET","/api/status")
                checks["live_activity_contract"]=status==200 and json.loads(body)["capabilities"]["live_activity"]=="MEASURED_HOST_AND_HASH_PROGRESS"
            checks["shutdown"]=request("POST","/api/shutdown",{})[0]==200 and proc.wait(timeout=15)==0
            if not all(checks.values()):raise RuntimeError("HOLD_SMOKE "+str(checks))
            return checks
        finally:
            if proc.poll() is None:
                # Model-free smoke only. No inference has been authorized or dispatched.
                proc.terminate();proc.wait(timeout=10)


def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True)
    p.add_argument("--source",required=True);p.add_argument("--windows",action="store_true")
    p.add_argument("--alpha2",action="store_true",help="Versioned Alpha 2 package")
    p.add_argument("--alpha21",action="store_true")
    p.add_argument("--alpha22",action="store_true")
    p.add_argument("--alpha24",type=Path,help="verified Vulkan ZIP for dual build")
    p.add_argument("--alpha23",action="store_true")
    p.add_argument("--engine-archive",type=Path)
    p.add_argument("--engine-license",type=Path)
    a=p.parse_args()
    if a.alpha24:a.alpha23=True
    if sum((a.alpha21,a.alpha2,a.alpha22,a.alpha23))>1:p.error("choose one version")
    if bool(a.engine_archive)!=bool(a.engine_license):p.error("engine archive and license must be specified together")
    if len(a.source)!=40 or any(c not in "0123456789abcdef" for c in a.source):raise ValueError("source SHA")
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    name="BCE-ANN-Alpha-Windows-x64.zip" if a.windows else "BCE-ANN-Alpha-Source-Portable.zip"
    if a.alpha24:name=name.replace("BCE-ANN-Alpha-","BCE-ANN-Alpha24-")
    elif a.alpha23:name=name.replace("BCE-ANN-Alpha-","BCE-ANN-Alpha23-")
    elif a.alpha22:name=name.replace("BCE-ANN-Alpha-","BCE-ANN-Alpha22-")
    elif a.alpha21:name=name.replace("BCE-ANN-Alpha-","BCE-ANN-Alpha21-")
    elif a.alpha2:name=name.replace("BCE-ANN-Alpha-","BCE-ANN-Alpha2-")
    target=out/name
    if target.exists():raise FileExistsError(target)
    with tempfile.TemporaryDirectory(prefix="ann package ") as tmp:
        archive=a.engine_archive.resolve() if a.engine_archive else None
        license_path=a.engine_license.resolve() if a.engine_license else None
        if (a.alpha21 or a.alpha22 or a.alpha23) and archive is None:
            custody=ANN/"runtime-assets"
            archive=engine.assemble_custody(custody,Path(tmp)/engine.native.ASSET)
            license_path=custody/"LICENSE-llama.cpp.txt"
        folder=Path(tmp)/"stage";stage(folder,a.source,a.windows,a.alpha2,a.alpha21,archive,license_path,alpha22=a.alpha22,alpha23=a.alpha23,vulkan=a.alpha24)
        with zipfile.ZipFile(target,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
            for file in sorted(folder.rglob("*")):
                if file.is_file():z.write(file,file.relative_to(folder).as_posix())
        clean=Path(tmp)/"clean extracted";clean.mkdir()
        with zipfile.ZipFile(target) as z:z.extractall(clean)
        verify(clean)
        checks=smoke(clean,a.windows,a.alpha2,a.alpha21,a.alpha22,a.alpha23,vulkan=a.alpha24)
        verify(clean)
        if a.alpha24 and a.windows:
            launcher=clean/"BCE-ANN-Alpha24.exe"
            pe_x64(launcher)
            shutil.copyfile(launcher,out/launcher.name)
            (out/(launcher.name+".sha256")).write_text(digest(launcher)+"  "+launcher.name+"\n")
    result=dict(source=a.source,artifact=name,sha256=digest(target),bytes=target.stat().st_size,
                checks=checks,windows_native=a.windows,actual_inference="NOT_RUN",gpu="BUNDLED_NOT_EXECUTED" if a.alpha24 else "HOLD")
    (out/"build-evidence.json").write_text(json.dumps(result,indent=2)+"\n")
    (out/(name+".sha256")).write_text(result["sha256"]+"  "+name+"\n")
    print(json.dumps(result))
    return 0

if __name__=="__main__":raise SystemExit(main())
