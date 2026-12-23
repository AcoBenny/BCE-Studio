"""Bounded process and system sampling; unavailable counters are never fabricated."""
import ctypes as C
from ctypes import wintypes as W
import os
from pathlib import Path
import platform
import shutil
import subprocess
import threading
import time

def windows_process(pid):
    k = C.WinDLL("kernel32", use_last_error=True)
    p = C.WinDLL("psapi", use_last_error=True)
    class Memory(C.Structure):
        _fields_ = [("cb", W.DWORD), ("faults", W.DWORD)] + [
            (n,C.c_size_t) for n in ("peak_ws","ws","peak_paged","paged","peak_nonpaged",
                                     "nonpaged","pagefile","peak_pagefile","private")]
    class Io(C.Structure):
        _fields_ = [(n,C.c_ulonglong) for n in ("reads","writes","other","read_bytes","write_bytes","other_bytes")]
    k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]; k.OpenProcess.restype=W.HANDLE
    k.CloseHandle.argtypes=[W.HANDLE]; k.CloseHandle.restype=W.BOOL
    p.GetProcessMemoryInfo.argtypes=[W.HANDLE,C.POINTER(Memory),W.DWORD];p.GetProcessMemoryInfo.restype=W.BOOL
    k.GetProcessIoCounters.argtypes=[W.HANDLE,C.POINTER(Io)];k.GetProcessIoCounters.restype=W.BOOL
    k.GetProcessTimes.argtypes=[W.HANDLE,*([C.POINTER(W.FILETIME)]*4)];k.GetProcessTimes.restype=W.BOOL
    h=k.OpenProcess(0x410,False,pid)
    if not h: return {}
    try:
        out={}
        m=Memory();m.cb=C.sizeof(m)
        if p.GetProcessMemoryInfo(h,C.byref(m),m.cb):
            out.update(rss_bytes=m.ws,peak_working_set_bytes=m.peak_ws,private_bytes=m.private,
                       page_faults_total=m.faults)
        io=Io()
        if k.GetProcessIoCounters(h,C.byref(io)):
            out.update(process_read_bytes=io.read_bytes,process_write_bytes=io.write_bytes)
        times=[W.FILETIME() for _ in range(4)]
        if k.GetProcessTimes(h,*(C.byref(x) for x in times)):
            out["process_cpu_seconds"]=sum((x.dwHighDateTime<<32)+x.dwLowDateTime for x in times[2:])/1e7
        return out
    finally:
        k.CloseHandle(h)

def linux_process(pid):
    out={}
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            key,_,value=line.partition(":")
            names={"VmRSS":"rss_bytes","VmHWM":"peak_working_set_bytes",
                   "RssAnon":"rss_anon_bytes","RssFile":"rss_file_bytes"}
            if key in names:
                out[names[key]]=int(value.split()[0])*1024
        fields=Path(f"/proc/{pid}/stat").read_text().rsplit(")",1)[1].split()
        out["process_cpu_seconds"]=(int(fields[11])+int(fields[12]))/os.sysconf("SC_CLK_TCK")
        # /proc stat starts at field 3 after the parenthesized comm.
        out["page_faults_minor"]=int(fields[7])
        out["page_faults_major"]=int(fields[9])
        out["page_faults_total"]=out["page_faults_minor"]+out["page_faults_major"]
        for line in Path(f"/proc/{pid}/io").read_text().splitlines():
            key,_,value=line.partition(":")
            names={"rchar":"process_read_bytes","wchar":"process_write_bytes",
                   "read_bytes":"process_storage_read_bytes","write_bytes":"process_storage_write_bytes"}
            if key in names:
                out[names[key]]=int(value)
    except (OSError,ValueError,IndexError): pass
    return out

def process_sample(pid):
    try:
        if os.name=="nt": return windows_process(pid)
        if platform.system()=="Linux": return linux_process(pid)
    except (OSError,ValueError,AttributeError): pass
    return {}

def memory():
    if os.name=="nt":
        class Status(C.Structure):
            _fields_=[("length",W.DWORD),("load",W.DWORD)]+[(n,C.c_ulonglong) for n in
                ("total","available","page_total","page_available","virtual_total","virtual_available","extended")]
        s=Status();s.length=C.sizeof(s)
        k=C.WinDLL("kernel32",use_last_error=True)
        k.GlobalMemoryStatusEx.argtypes=[C.POINTER(Status)];k.GlobalMemoryStatusEx.restype=W.BOOL
        if k.GlobalMemoryStatusEx(C.byref(s)): return {"total_ram_bytes":s.total,"available_ram_bytes":s.available}
    elif platform.system()=="Linux":
        try:
            values={k:int(v.split()[0])*1024 for k,v in (line.split(":",1) for line in Path("/proc/meminfo").read_text().splitlines()) if k in ("MemTotal","MemAvailable")}
            return {"total_ram_bytes":values["MemTotal"],"available_ram_bytes":values["MemAvailable"]}
        except (OSError,KeyError,ValueError): pass
    return {}

def gpu():
    if os.name!="nt": return {"status":"UNAVAILABLE","scope":"device-wide"}
    # Only explicit system/vendor paths, never cwd or user PATH.
    paths=[Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32/nvidia-smi.exe",
           Path(os.environ.get("ProgramFiles",r"C:\Program Files"))/"NVIDIA Corporation/NVSMI/nvidia-smi.exe"]
    exe=next((x for x in paths if x.is_file()),None)
    if exe is None: return {"status":"UNAVAILABLE","scope":"device-wide"}
    fields=("name","memory.total","memory.used","utilization.gpu","temperature.gpu","power.draw")
    try:
        r=subprocess.run([str(exe),"--query-gpu="+",".join(fields),"--format=csv,noheader,nounits"],
                         capture_output=True,text=True,timeout=3,check=True)
        rows=[]
        for line in r.stdout.splitlines()[:16]:
            cells=[x.strip() for x in line.split(",")]
            if len(cells)!=len(fields): continue
            row={"name":cells[0][:100]}
            for key,cell in zip(fields[1:],cells[1:]):
                try: row[key]=float(cell)
                except ValueError: row[key]=None
            rows.append(row)
        return {"status":"MEASURED" if rows else "UNAVAILABLE","scope":"device-wide; not BCE attribution",
                "units":{"memory.total":"MiB","memory.used":"MiB","utilization.gpu":"percent","temperature.gpu":"C","power.draw":"W"},"devices":rows}
    except (OSError,subprocess.SubprocessError): return {"status":"UNAVAILABLE","scope":"device-wide"}

def system_cpu():
    if os.name=="nt":
        k=C.WinDLL("kernel32",use_last_error=True)
        k.GetSystemTimes.argtypes=[C.POINTER(W.FILETIME)]*3;k.GetSystemTimes.restype=W.BOOL
        clocks=[W.FILETIME() for _ in range(3)]
        if k.GetSystemTimes(*(C.byref(x) for x in clocks)):
            idle,kernel,user=[((x.dwHighDateTime<<32)+x.dwLowDateTime)/1e7 for x in clocks]
            return {"system_cpu_total_seconds":kernel+user,"system_cpu_idle_seconds":idle}
    elif platform.system()=="Linux":
        try:
            values=[int(x) for x in Path("/proc/stat").read_text().splitlines()[0].split()[1:9]]
            hz=os.sysconf("SC_CLK_TCK")
            return {"system_cpu_total_seconds":sum(values)/hz,"system_cpu_idle_seconds":sum(values[3:5])/hz}
        except (OSError,ValueError,IndexError): pass
    return {}

def hardware(path):
    d=shutil.disk_usage(path)
    return {"os":platform.system(),"release":platform.release(),"machine":platform.machine(),
            "cpu_logical":os.cpu_count(),"cpu_model":platform.processor() or None,
            "disk_total_bytes":d.total,"disk_free_bytes":d.free,**memory(),"gpu":gpu()}

class Sampler:
    """Single exact service child. No process enumeration or private user data."""
    def __init__(self,pid,interval=.2,max_samples=1500):
        self.pid=pid; self.interval=interval;self.max_samples=max_samples
        self.samples=[];self.gpu_samples=[];self.stop_event=threading.Event();self.begin=time.perf_counter()
        self.thread=threading.Thread(target=self._run,daemon=True)
        self.gpu_thread=threading.Thread(target=self._gpu_run,daemon=True)
    def _sample(self):
        if len(self.samples)>=self.max_samples: return
        values=process_sample(self.pid)
        if values: self.samples.append({"seconds":round(time.perf_counter()-self.begin,6),**values,**memory(),**system_cpu()})
    def _run(self):
        while not self.stop_event.is_set():
            self._sample()
            self.stop_event.wait(self.interval)
    def _gpu_run(self):
        for _ in range(min(self.max_samples,300)):
            if self.stop_event.is_set(): break
            self.gpu_samples.append({"seconds":round(time.perf_counter()-self.begin,6),**gpu()})
            if self.stop_event.wait(1): break
    def start(self):
        self.thread.start()
        if os.name=="nt": self.gpu_thread.start()
        return self
    def stop(self):
        self.stop_event.set();self.thread.join(3)
        if self.gpu_thread.is_alive(): self.gpu_thread.join(4)
        return self.summary()
    def summary(self):
        cols={}
        for key in ("rss_bytes","peak_working_set_bytes","private_bytes","process_cpu_seconds",
                    "process_read_bytes","process_write_bytes","available_ram_bytes",
                    "rss_anon_bytes","rss_file_bytes","page_faults_total","page_faults_minor","page_faults_major",
                    "process_storage_read_bytes","process_storage_write_bytes"):
            nums=[x[key] for x in self.samples if key in x]
            if nums: cols[key]={"initial":nums[0],"last":nums[-1],"max":max(nums),"mean":sum(nums)/len(nums),"delta":nums[-1]-nums[0],"count":len(nums)}
            else: cols[key]={"status":"UNAVAILABLE"}
        elapsed=self.samples[-1]["seconds"]-self.samples[0]["seconds"] if len(self.samples)>1 else 0
        cpu=cols["process_cpu_seconds"]
        cpu_percent=100*cpu["delta"]/elapsed if elapsed>0 and cpu.get("count",0)>1 and cpu["delta"]>=0 else None
        system_pct=None
        clocks=[x for x in self.samples if "system_cpu_total_seconds" in x and "system_cpu_idle_seconds" in x]
        if len(clocks)>1:
            total=clocks[-1]["system_cpu_total_seconds"]-clocks[0]["system_cpu_total_seconds"]
            idle=clocks[-1]["system_cpu_idle_seconds"]-clocks[0]["system_cpu_idle_seconds"]
            if total>0 and 0<=idle<=total: system_pct=100*(total-idle)/total
        gpu_summary={}
        for sample in self.gpu_samples:
            for index,device in enumerate(sample.get("devices",[])):
                key=str(index)+":"+device.get("name","GPU")
                values=gpu_summary.setdefault(key,{})
                for field in ("memory.used","utilization.gpu","temperature.gpu","power.draw"):
                    v=device.get(field)
                    if isinstance(v,(int,float)): values.setdefault(field,[]).append(v)
        gpu_summary={k:{f:{"max":max(v),"mean":sum(v)/len(v),"count":len(v)} for f,v in fields.items()} for k,fields in gpu_summary.items()}
        return {"scope":"exact supervised service process, sampled; IO counters not physical SSD",
                "samples":len(self.samples),"sample_interval_seconds":self.interval,"sample_cap":self.max_samples,
                "counter_scope":"OS process counters; peak working set is lifetime; page faults cumulative; Linux storage bytes are not device attribution",
                "columns":cols,"series":self.samples,"process_cpu_percent_one_core_equivalent":cpu_percent,"system_cpu_percent":system_pct,
                "gpu_device_sampled_summary":gpu_summary or "UNAVAILABLE","gpu_series":self.gpu_samples,"ttft":"UNAVAILABLE (nonstreaming HTTP)",
                "physical_ssd_io":"UNAVAILABLE","cpu_temperature":"UNAVAILABLE","gpu_process_vram":"UNAVAILABLE"}
