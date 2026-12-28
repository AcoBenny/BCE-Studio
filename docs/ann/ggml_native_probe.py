"""One pinned llama.cpp CPU release: real native ABI/device/allocator evidence, no model."""
import argparse
import ctypes as C
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import stat
import tempfile
import zipfile

import hardware_governor as h
import pilot_qualification as pilot

SCHEMA="BCE-ANN-GGML-NATIVE-PROBE-1"
TAG="b13667"
ASSET="llama-b13667-bin-win-cpu-x64.zip"
ARCHIVE_SHA="1210d24cd62458225181108ebd71fb80ae58765ff018ebd0865d6577dce6cd91"
ASSET_URL="https://github.com/ggml-org/llama.cpp/releases/download/"+TAG+"/"+ASSET
MAX_ARCHIVE=128*h.MIB
MAX_EXPANDED=512*h.MIB
PROBE_BYTES=h.MIB
TYPES={0:"CPU",1:"GPU_DEDICATED",2:"GPU_SHARED",3:"ACCELERATOR",4:"META"}


def file_sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


VULKAN_SHA="7e429f4cf81a30dc14952d61caf9e202950f22fadcc9acbc46ef3819578bafc8"


def extract_verified(archive, folder, *, vulkan=False):
    """Only exact upstream release bytes; bounded archive extraction into a new private dir."""
    expected=VULKAN_SHA if vulkan else ARCHIVE_SHA
    archive=Path(archive)
    h.require(0<archive.stat().st_size<=MAX_ARCHIVE,"HOLD_ARCHIVE_SIZE")
    # Open and hash the same handle used by ZipFile. Never accept checksum supplied by archive.
    with archive.open("rb") as f:
        h.require(hashlib.file_digest(f,"sha256").hexdigest()==expected,"HOLD_ARCHIVE_DIGEST")
        f.seek(0)
        with zipfile.ZipFile(f) as z:
            infos=z.infolist()
            h.require(0<len(infos)<=1024 and sum(i.file_size for i in infos)<=MAX_EXPANDED,
                      "HOLD_ARCHIVE_ENVELOPE")
            seen=set()
            for item in infos:
                name=item.filename
                p=PurePosixPath(name)
                h.require(not p.is_absolute() and "\\" not in name and ":" not in name
                          and not any(x in (".","..") or x.endswith((".", " ")) for x in p.parts)
                          and bool(p.parts) and not stat.S_ISLNK(item.external_attr>>16)
                          and name.casefold().rstrip("/") not in seen,
                          "HOLD_ARCHIVE_MEMBER")
                seen.add(name.casefold().rstrip("/"))
                h.require(not name.lower().endswith((".gguf",".safetensors",".pt",".pth",".onnx")),
                          "HOLD_UNEXPECTED_MODEL_ASSET")
                dest=Path(folder).joinpath(*p.parts)
                if item.is_dir():
                    dest.mkdir(parents=True,exist_ok=True)
                    continue
                dest.parent.mkdir(parents=True,exist_ok=True)
                with z.open(item) as source, dest.open("xb") as target:
                    shutil.copyfileobj(source,target,1024*1024)
                h.require(dest.stat().st_size==item.file_size,"HOLD_ARCHIVE_MEMBER_SIZE")
        f.seek(0)
        h.require(hashlib.file_digest(f,"sha256").hexdigest()==expected,"HOLD_ARCHIVE_CHANGED")
    matches=list(Path(folder).rglob("ggml.dll"))
    h.require(len(matches)==1 and all((matches[0].parent/name).is_file() for name in ("llama.dll","ggml-base.dll")),"HOLD_RELEASE_LAYOUT")
    return matches[0].parent


def function(lib,name,args,result):
    try:
        f=getattr(lib,name)
    except AttributeError as exc:
        raise ValueError("HOLD_MISSING_EXPORT:"+name) from exc
    f.argtypes=args
    f.restype=result
    return f


def memory(dev, mem):
    free,total=C.c_size_t(),C.c_size_t()
    mem(dev,C.byref(free),C.byref(total))
    if not (0<total.value<=2**60 and 0<=free.value<=total.value):
        return dict(status="UNKNOWN",free_bytes=None,total_bytes=None,scope="GGML_DEVICE_REPORT")
    return dict(status="OBSERVED",free_bytes=free.value,total_bytes=total.value,
                scope="GGML_DEVICE_REPORT_NOT_MODEL_BUDGET")


def native_probe(folder):
    """Load only the verified Windows CPU bundle into this disposable probe process."""
    h.require(platform.system()=="Windows" and pilot.ARCH.get(platform.machine().lower())=="x86_64",
              "HOLD_PINNED_BUILD_HOST")
    folder=Path(folder).resolve()
    dlls={name:folder/name for name in ("ggml-base.dll","ggml.dll","llama.dll")}
    fingerprints={}
    for name,path in dlls.items():
        with path.open("rb") as f:
            header=pilot.native_header(f,path.stat().st_size)
        h.require(pilot.native_match(header,"Windows",platform.machine()) and header["kind"]=="LIBRARY",
                  "HOLD_NATIVE_DLL_HEADER")
        fingerprints[name]=file_sha(path)
    # Official pinned bundle, absolute DLL paths, process-local DLL search scope.
    with os.add_dll_directory(str(folder)):
        core=C.CDLL(str(dlls["ggml-base.dll"]))
        gg=C.CDLL(str(dlls["ggml.dll"]))
        llama=C.CDLL(str(dlls["llama.dll"]))
        ptr=C.c_void_p
        size=C.c_size_t
        init_llama=function(llama,"llama_backend_init",[],None)
        free_llama=function(llama,"llama_backend_free",[],None)
        load=function(gg,"ggml_backend_load_all_from_path",[C.c_char_p],None)
        count=function(gg,"ggml_backend_dev_count",[],size)
        get=function(gg,"ggml_backend_dev_get",[size],ptr)
        kind=function(core,"ggml_backend_dev_type",[ptr],C.c_int)
        mem=function(core,"ggml_backend_dev_memory",[ptr,C.POINTER(size),C.POINTER(size)],None)
        init=function(core,"ggml_backend_dev_init",[ptr,C.c_char_p],ptr)
        free=function(core,"ggml_backend_free",[ptr],None)
        allocate=function(core,"ggml_backend_alloc_buffer",[ptr,size],ptr)
        buffer_size=function(core,"ggml_backend_buffer_get_size",[ptr],size)
        clear=function(core,"ggml_backend_buffer_clear",[ptr,C.c_uint8],None)
        buffer_free=function(core,"ggml_backend_buffer_free",[ptr],None)
        # Registry load & init do not open a model, allocate weights, start a server or infer.
        load(str(folder).encode("utf-8"))
        init_llama()
        result=None
        try:
            n=count()
            h.require(0<n<=64,"HOLD_DEVICE_REGISTRY")
            devices=[]; cpu=None
            for i in range(n):
                dev=get(i)
                h.require(bool(dev),"HOLD_DEVICE_HANDLE")
                t=kind(dev)
                devices.append(dict(index=i,kind=TYPES.get(t,"UNKNOWN"),memory=memory(dev,mem)))
                if t==0 and cpu is None:
                    cpu=dev
            h.require(cpu is not None,"HOLD_CPU_DEVICE")
            backend=init(cpu,None)
            h.require(bool(backend),"HOLD_CPU_INIT")
            try:
                buf=allocate(backend,PROBE_BYTES)
                h.require(bool(buf),"HOLD_ALLOCATOR_PROBE")
                try:
                    actual=buffer_size(buf)
                    h.require(PROBE_BYTES<=actual<=16*h.MIB,"HOLD_ALLOCATOR_SIZE")
                    clear(buf,0)  # exercise real backing allocation without any tensor/model computation
                finally:
                    buffer_free(buf)
            finally:
                free(backend)
            result=dict(schema=SCHEMA,status="NATIVE_CPU_ABI_ALLOCATOR_PASS",release=TAG,
                        archive_sha256=ARCHIVE_SHA,dll_sha256=fingerprints,devices=devices,
                        allocated_bytes=actual,requested_bytes=PROBE_BYTES,buffer_clear="RETURNED",
                        buffer_free="RETURNED",backend_free="RETURNED",
                        model_residency="NOT_TESTED",engine_model_budget="HOLD_MODEL_WORKLOAD_UNQUALIFIED",
                        gpu_qualification="NOT_RUN",qualification="SCOPED_CPU_ABI_ONLY",
                        model_loads=0,real_dispatches=0,authority=False)
        finally:
            free_llama()
        result["llama_backend_free"]="RETURNED"
        return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path,required=True,help="exact pinned official runtime ZIP; no automatic download")
    parser.add_argument("--work-dir",type=Path,required=True,help="existing private working directory; extracted subdir retained until process exits")
    a=parser.parse_args(argv)
    try:
        # Never load an arbitrary user DLL or modify a local installed provider.
        h.require(a.work_dir.is_dir(),"HOLD_WORK_DIRECTORY")
        work=tempfile.mkdtemp(prefix="bce-ann-native-",dir=a.work_dir)
        folder=extract_verified(a.archive,work)
        r=native_probe(folder)
        print(json.dumps(r,sort_keys=True,allow_nan=False))
        return 0
    except (OSError,ValueError,TypeError,AttributeError,zipfile.BadZipFile) as exc:
        print(json.dumps(dict(schema=SCHEMA,status="HOLD_NATIVE_PROBE",error_type=type(exc).__name__,
                              reason=str(exc) if isinstance(exc,ValueError) else None,
                              model_loads=0,real_dispatches=0,authority=False)))
        return 2


if __name__=="__main__":
    raise SystemExit(main())
