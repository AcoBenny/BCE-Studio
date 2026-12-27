"""Portable, metadata-only host discovery; never a backend allocator/admission source."""
import argparse
import base64
import csv
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import subprocess
import time

import hardware_governor as h
from cog004_resources import sample as os_resources
import backend_bridge as bridge

SCHEMA = "BCE-ANN-HOST-PREFLIGHT-1"
MAX_DEVICES = 64
MAX_OUTPUT = 1024 * 1024
API_NAMES = ("CPU", "CUDA", "ROCm", "Vulkan", "Metal", "DirectML", "Other")


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8").strip() or None
    except (OSError, UnicodeError):
        return None


def command(name, args):
    """Fixed local metadata commands only; no shell, installations or backend execution."""
    exe = shutil.which(name)
    if not exe:
        return None
    try:
        out = subprocess.run([exe, *args], stdin=subprocess.DEVNULL, capture_output=True,
                             timeout=8, check=True)
        return out.stdout if len(out.stdout) <= MAX_OUTPUT else None
    except (OSError, subprocess.SubprocessError):
        return None


def parse_json(raw):
    try:
        return json.loads(raw) if raw else None
    except (ValueError, UnicodeError):
        return None


def rows(value, bound=MAX_DEVICES):
    if isinstance(value, dict):
        value = [value]
    return value if isinstance(value, list) and len(value) <= bound and all(
        isinstance(x, dict) for x in value) else None


def positive(value):
    return value if h.integer(value) and value > 0 else None


def hashed(value):
    return h.identity(value) if value else None


def nvidia_metadata(run=command):
    raw = run("nvidia-smi", ["--query-gpu=uuid,name,pci.bus_id,driver_version,memory.total,memory.free",
                              "--format=csv,noheader,nounits"])
    if raw is None:
        return None
    try:
        result = []
        for row in csv.reader(raw.decode("utf-8").splitlines()):
            uid, name, bus, driver, total, free = [x.strip() for x in row]
            t, f = positive(int(total)*h.MIB), int(free)*h.MIB
            if not t or not h.integer(f) or f > t or not all((uid,name,bus,driver)):
                return None
            result.append(dict(device_sha256=hashed(uid), name=name, bus=bus, driver=driver,
                               vram_total=t, vram_free=f, budget_scope="OS_ONLY",
                               memory_kind="UNVERIFIED", source="nvidia-smi"))
        return sorted(result, key=lambda x:x["device_sha256"]) if (
            len(result) <= MAX_DEVICES and len({x["device_sha256"] for x in result}) == len(result)) else None
    except (ValueError, UnicodeError, csv.Error):
        return None


def linux_devices(root=Path("/sys/bus/pci/devices")):
    """PCI display and accelerator classes; not proof of API support or all SoC devices."""
    try:
        paths = sorted(root.iterdir())
        if len(paths) > 4096:
            return None
        devices = []
        for p in paths:
            cls = read(p/"class")
            if not cls:
                return None
            if cls[:4] not in ("0x03", "0x12"):
                continue
            vendor, device = read(p/"vendor"), read(p/"device")
            if not vendor or not device:
                return None
            # Driver module version alone may not be visible; OS release also bound.
            driver = (p/"driver").resolve().name if (p/"driver").exists() else None
            devices.append(dict(device_sha256=hashed([p.name,vendor,device]), name=vendor+":"+device,
                                bus=p.name, driver=driver, source="linux-pci", vram_total=None,
                                vram_free=None, memory_kind="UNKNOWN"))
        return devices if len(devices) <= MAX_DEVICES else None
    except OSError:
        return None


def linux_storage(folder):
    """Resolve the actual volume; layered/virtual/unknown storage stays UNKNOWN."""
    try:
        dev = folder.stat().st_dev
        block = Path("/sys/dev/block") / ("%s:%s" % (os.major(dev), os.minor(dev)))
        if not block.exists():
            return {}
        target = block.resolve(strict=True)
        disk = target.parent if (target/"partition").exists() else target
        if not (disk/"device").exists() or "virtio" in str(disk) or any((disk/"slaves").iterdir()):
            return {}
        rotational = read(disk/"queue/rotational")
        medium = {"0":"SSD", "1":"HDD"}.get(rotational,"UNKNOWN")
        # A nonrotating local block device is SSD-class, not an asserted NVMe protocol.
        uuid_path = Path("/dev/disk/by-uuid")
        ids = sorted(p.name for p in uuid_path.iterdir() if p.resolve().name == target.name)
        return dict(medium=medium, volume_sha256=hashed(ids[0]) if len(ids)==1 else None,
                    source="linux-block-rotational", transport="NVME" if disk.name.startswith("nvme") else "UNKNOWN")
    except (OSError, ValueError):
        return {}


class LinuxProbe:
    def collect(self, folder, run):
        cpu = read("/proc/cpuinfo") or ""
        names = sorted(set(line.split(":",1)[1].strip() for line in cpu.splitlines()
                           if ":" in line and line.split(":",1)[0].strip() in ("model name","Hardware")))
        return dict(cpu_model=names or None, host_sha256=hashed(read("/etc/machine-id")),
                    devices=linux_devices(), storage=linux_storage(folder),
                    inventory_scope="PCI_DISPLAY_ACCELERATOR_ONLY")


def windows_volume(folder):
    """Native resolved local volume GUID + serial; no drive-letter identity."""
    if platform.system()!="Windows":
        return None
    try:
        kernel=C.WinDLL("kernel32",use_last_error=True)
        root=C.create_unicode_buffer(32768)
        guid=C.create_unicode_buffer(1024)
        serial=W.DWORD()
        path=kernel.GetVolumePathNameW
        path.argtypes=[W.LPCWSTR,W.LPWSTR,W.DWORD];path.restype=W.BOOL
        volume=kernel.GetVolumeNameForVolumeMountPointW
        volume.argtypes=[W.LPCWSTR,W.LPWSTR,W.DWORD];volume.restype=W.BOOL
        info=kernel.GetVolumeInformationW
        info.argtypes=[W.LPCWSTR,W.LPWSTR,W.DWORD,C.POINTER(W.DWORD),
                       C.POINTER(W.DWORD),C.POINTER(W.DWORD),W.LPWSTR,W.DWORD]
        info.restype=W.BOOL
        if not path(str(folder),root,len(root)) or not volume(root.value,guid,len(guid)):
            return None
        if not guid.value.lower().startswith("\\\\?\\volume{") or not info(root.value,None,0,C.byref(serial),None,None,None,0):
            return None
        return h.identity(["windows-volume-guid-serial-v1",guid.value.casefold(),serial.value])
    except (OSError,ValueError,AttributeError):
        return None


def windows_cpu_fallback():
    """Read immutable local registry identifiers if CIM is unavailable."""
    if platform.system()!="Windows":
        return None,None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SOFTWARE\Microsoft\Cryptography",0,
                            winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as key:
            machine=winreg.QueryValueEx(key,"MachineGuid")[0]
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            cpu=winreg.QueryValueEx(key,"ProcessorNameString")[0]
            ident=winreg.QueryValueEx(key,"Identifier")[0]
        if all(type(v) is str and v.strip() for v in (machine,cpu,ident)):
            return hashed(machine),[cpu.strip()]
    except (OSError,ValueError,ImportError):
        pass
    return None,None


class WindowsProbe:
    def collect(self, folder, run):
        # No caller-supplied script. Drive letter validated; UNC/mount points stay unknown.
        def ps(script):
            return parse_json(run("powershell.exe", ["-NoLogo","-NoProfile","-NonInteractive",
                                                    "-Command",script]))
        info = ps("$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                  "$p=@(Get-CimInstance Win32_Processor | Select-Object Name,ProcessorId);"
                  "$g=$null;try{$g=@(Get-CimInstance Win32_VideoController | Select-Object Name,PNPDeviceID,DriverVersion)}catch{};"
                  "$m=(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Cryptography').MachineGuid;"
                  "@{cpu=$p;gpu=$g;machine=$m}|ConvertTo-Json -Depth 4 -Compress")
        info = info if isinstance(info,dict) else {}
        cpus, gpus = rows(info.get("cpu")), rows(info.get("gpu"))
        devices = None
        if gpus is not None and all(x.get("PNPDeviceID") and x.get("Name") and x.get("DriverVersion") for x in gpus):
            devices = [dict(device_sha256=hashed(x["PNPDeviceID"]),name=x["Name"],
                            driver=x["DriverVersion"],vram_total=None,vram_free=None,
                            memory_kind="UNKNOWN",source="Win32_VideoController") for x in gpus]
        storage = {}
        drive = folder.drive
        # Get-Volume -FilePath handles mounted folders, not merely the root drive letter.
        # Encode user path as base64 ASCII; PowerShell never interprets it as script.
        if re.fullmatch(r"[A-Za-z]:",drive):
            encoded = base64.b64encode(str(folder).encode("utf-8")).decode("ascii")
            data = ps("$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                      "$path=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('"+encoded+"'));"
                      "$v=Get-Volume -FilePath $path;"
                      "$d=@(Get-Partition -Volume $v | Get-Disk);"
                      "$p=@(Get-PhysicalDisk | Where-Object {$d.Count -eq 1 -and $_.UniqueId -and $_.UniqueId -eq $d[0].UniqueId});"
                      "@{volume=$v.UniqueId;media=$(if($p.Count -eq 1){[string]$p[0].MediaType});"
                      "bus=$(if($d.Count -eq 1){[string]$d[0].BusType})}|ConvertTo-Json -Compress")
            if isinstance(data,dict):
                storage = dict(medium=data.get("media") if data.get("media") in ("SSD","HDD") else "UNKNOWN",
                               volume_sha256=hashed(data.get("volume")),transport=data.get("bus") or "UNKNOWN",
                               source="Windows Storage volume/disk association")
        native_volume=windows_volume(folder)
        if native_volume:
            storage.update(volume_sha256=native_volume,identity_source="WINDOWS_NATIVE_GUID_SERIAL")
        cpu_model=[x.get("Name") for x in cpus] if cpus and all(x.get("Name") for x in cpus) else None
        host_sha=hashed(info.get("machine"))
        if not host_sha or not cpu_model:
            fallback_host,fallback_cpu=windows_cpu_fallback()
            host_sha=host_sha or fallback_host
            cpu_model=cpu_model or fallback_cpu
        return dict(cpu_model=cpu_model,
                    host_sha256=host_sha,devices=devices,storage=storage,
                    inventory_scope="WINDOWS_VIDEO_CONTROLLERS")


class MacProbe:
    def collect(self, folder, run):
        def sysctl(key):
            raw = run("sysctl",["-n",key])
            return raw.decode("utf-8",errors="replace").strip() if raw else None
        cpu = sysctl("machdep.cpu.brand_string") or sysctl("hw.model")
        raw = run("diskutil",["info","-plist",str(folder)])
        try:
            d = plistlib.loads(raw) if raw else {}
        except (ValueError, plistlib.InvalidFileException, TypeError):
            d = {}
        medium = {True:"SSD",False:"HDD"}.get(d.get("SolidState"),"UNKNOWN") if isinstance(d,dict) else "UNKNOWN"
        d = d if isinstance(d,dict) else {}
        display = parse_json(run("system_profiler",["SPDisplaysDataType","-json"]))
        entries = rows(display.get("SPDisplaysDataType")) if isinstance(display,dict) else None
        devices = [dict(device_sha256=hashed([x.get("sppci_model"),x.get("_name"),i]),
                        name=x.get("sppci_model") or x.get("_name"),driver=None,
                        vram_total=None,vram_free=None,memory_kind="UNKNOWN",source="system_profiler")
                   for i,x in enumerate(entries)] if entries is not None else None
        # Dedicated vs unified memory and GPU identity not asserted on macOS yet.
        return dict(cpu_model=[cpu] if cpu else None,host_sha256=None,devices=devices,
                    ram_total=int(t) if (t:=sysctl("hw.memsize")) and t.isdecimal() else None,
                    storage=dict(medium=medium,volume_sha256=hashed(d.get("VolumeUUID")),
                                 transport="UNKNOWN",source="diskutil"),
                    inventory_scope="HOLD_MAC_GPU_IDENTITY")


PROBES = {"Windows":WindowsProbe,"Linux":LinuxProbe,"Darwin":MacProbe}


def discover(folder, *, probe=None, run=command, resources=os_resources, system=None):
    """Injectable platform contract; production selects current OS, no laptop profile."""
    folder = Path(folder).resolve(strict=True)
    h.require(folder.is_dir(),"HOLD_STORAGE_FOLDER")
    system = system or platform.system()
    adapter = probe or (PROBES[system]() if system in PROBES else None)
    try:
        raw = adapter.collect(folder,run) if adapter else {}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        raw = {}
    try:
        budget = resources(folder)
    except (OSError, ValueError, TypeError, KeyError):
        budget = {}
    total = positive(budget.get("ram_total")) or positive(raw.get("ram_total"))
    free = budget.get("ram")
    free = free if h.integer(free) and total and free <= total else None
    disk = shutil.disk_usage(folder)
    storage = dict(raw.get("storage") or {})
    medium = storage.get("medium") if storage.get("medium") in ("SSD","HDD") else "UNKNOWN"
    storage.update(medium=medium,total_bytes=disk.total,free_bytes=disk.free)
    devices = rows(raw.get("devices"))
    if devices is not None and (not all(h.digest(x.get("device_sha256")) for x in devices)
            or len({x["device_sha256"] for x in devices}) != len(devices)):
        devices = None
    nvidia = nvidia_metadata(run)
    # Exact visible inventory fingerprint excludes mutable free capacity; raw host IDs never exported.
    static_devices = lambda xs: sorted([{k:v for k,v in x.items() if k != "vram_free"} for x in xs],
                                      key=lambda x:x["device_sha256"]) if xs is not None else None
    cpu = dict(architecture=platform.machine() or None,model=raw.get("cpu_model"),
               logical_cpus=positive(os.cpu_count()),process_cpus=positive(len(os.sched_getaffinity(0)))
               if hasattr(os,"sched_getaffinity") else None)
    os_info = dict(system=system,release=platform.release(),version=platform.version())
    stable = dict(os=os_info,cpu=cpu,host_sha256=raw.get("host_sha256"),ram_total=total,
                  devices=static_devices(devices),nvidia=static_devices(nvidia),
                  inventory_scope=raw.get("inventory_scope"))
    # Missing NVIDIA telemetry on a detected NVIDIA device cannot be treated as absence.
    nvidia_detected = any("nvidia" in str(x.get("name","")).lower() or
                          str(x.get("name","")).startswith("0x10de:") for x in devices or [])
    cpu_complete = bool(cpu["architecture"] and cpu["model"] and cpu["logical_cpus"] and total
                        and h.digest(raw.get("host_sha256")))
    complete = cpu_complete and devices is not None and (not nvidia_detected or bool(nvidia))
    cpu_identity=h.identity({k:stable[k] for k in ("os","cpu","host_sha256","ram_total")}) if cpu_complete else None
    volume = storage.get("volume_sha256")
    return dict(schema=SCHEMA, origin="HOST_METADATA_ONLY",os=os_info,cpu=cpu,
                ram=dict(total_bytes=total,available_bytes=free,origin=budget.get("origin","UNKNOWN")),
                storage=storage,accelerators=dict(platform_devices=devices,nvidia_metadata=nvidia,
                    inventory_scope=raw.get("inventory_scope","UNKNOWN"),
                    api_capabilities={name:"NOT_QUALIFIED" for name in API_NAMES}),
                hardware_sha256=h.identity(stable) if complete else None,
                cpu_hardware_sha256=cpu_identity,
                identity_presence=dict(cpu=bool(cpu_identity),host=h.digest(raw.get("host_sha256")),
                                       volume=h.digest(volume),gpu_inventory=devices is not None,
                                       gpu_telemetry=bool(nvidia)),
                identity_status="VISIBLE_METADATA_BOUND" if complete else "HOLD_PARTIAL_IDENTITY",
                volume_sha256=volume if h.digest(volume) else None,
                engine_budget="UNKNOWN",admission="HOLD",real_dispatches=0,
                qualification="NOT_RUN",sample_at=time.time())


def preflight(folder, *, model=None, full_hash=False, runtime=None, runtime_sha256=None, provider=None):
    h.require((runtime is None and runtime_sha256 is None and provider is None) or
              (runtime is not None and runtime_sha256 is not None and provider is not None),
              "runtime requires exact path, digest and provider")
    h.require(model is not None or not full_hash,"full hash requires model")
    host = discover(folder)
    checks = {}
    for key, call in (("model",lambda:bridge.metadata_probe(model,full_hash)),
                      ("runtime",lambda:bridge.runtime_probe(runtime,runtime_sha256,provider))):
        if (model if key=="model" else runtime) is None:
            checks[key] = {"status":"NOT_REQUESTED"}
        else:
            try:
                checks[key] = call()
            except (OSError,ValueError,TypeError,KeyError,RuntimeError) as exc:
                checks[key] = {"status":"HOLD_METADATA","error_type":type(exc).__name__}
    return dict(schema=SCHEMA,status="HOLD_REAL_BACKEND_NOT_QUALIFIED",host=host,checks=checks,
                catalog=bridge.catalog(),selection_modes=["AUTO","MANUAL","HYBRID"],
                policy_memory="SSD_SCOPE_ONLY" if host["storage"]["medium"]=="SSD"
                and host["volume_sha256"] and host["hardware_sha256"] else "HOLD_STORE_SCOPE",
                real_dispatches=0,neural_inference="NOT_RUN")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path,required=True)
    parser.add_argument("--model",type=Path)
    parser.add_argument("--full-hash",action="store_true")
    parser.add_argument("--runtime",type=Path)
    parser.add_argument("--runtime-sha256")
    parser.add_argument("--provider",choices=tuple(bridge.CATALOG))
    parser.add_argument("--output",type=Path,help="new local JSON file; never overwrite")
    a = parser.parse_args(argv)
    try:
        report = preflight(a.folder,model=a.model,full_hash=a.full_hash,runtime=a.runtime,
                           runtime_sha256=a.runtime_sha256,provider=a.provider)
        encoded = json.dumps(report,sort_keys=True,ensure_ascii=True,allow_nan=False)
        if a.output:
            with a.output.open("x",encoding="utf-8") as f:
                f.write(encoded+"\n")
        print(encoded)
        return 2  # metadata report available; execution deliberately HOLD
    except (ValueError,OSError,TypeError,KeyError) as exc:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD_PREFLIGHT","error_type":type(exc).__name__}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
