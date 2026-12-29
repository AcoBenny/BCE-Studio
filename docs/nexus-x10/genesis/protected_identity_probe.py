"""G13 bounded Windows same-descriptor identity economics. No neural admission.
The candidate never grants authority to a consumer that opens a pathname.
Trusted caller/process, local NTFS regular files, no raw-volume/kernel/admin bypass.
"""
import argparse
from contextlib import ExitStack
import ctypes as C
from ctypes import wintypes as W
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import sys
import tempfile
import threading
import time
import uuid

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"research/bce-executable-memory/BCE-FCR015"))
import gguf_inspector as gg

MAX_BYTES=150_000_000
DIGEST=re.compile(r"[0-9a-f]{64}")
SOURCE_PIN="3859ccc29bf6a1063ad02adb105f559f537369ab" # pinned Git blob in hosted workflow

class Hold(ValueError):
    pass

def need(ok,reason):
    if not ok:raise Hold(reason)

def is_digest(value):
    return type(value) is str and DIGEST.fullmatch(value) is not None

def plain_path(path):
    raw=Path(path)
    need(os.name=="nt","HOLD_WINDOWS_NATIVE_REQUIRED")
    need(raw.is_absolute() and re.fullmatch(r"[A-Za-z]:",raw.drive) and
         all(p not in ("..",".") and ":" not in p for p in raw.parts[1:]),"HOLD_LOCAL_PATH")
    for p in (raw,*raw.parents):
        st=p.lstat()
        need(not (getattr(st,"st_file_attributes",0)&0x400),"HOLD_REPARSE_PATH")
    return raw

def native_volume_and_path(handle,path):
    k=C.WinDLL("kernel32",use_last_error=True)
    drive=k.GetDriveTypeW;drive.argtypes=[W.LPCWSTR];drive.restype=W.UINT
    need(drive(path.anchor)==3,"HOLD_NON_FIXED_VOLUME")
    v=k.GetVolumeInformationByHandleW
    v.argtypes=[W.HANDLE,W.LPWSTR,W.DWORD,C.POINTER(W.DWORD),C.POINTER(W.DWORD),
                C.POINTER(W.DWORD),W.LPWSTR,W.DWORD];v.restype=W.BOOL
    fs=C.create_unicode_buffer(64)
    need(bool(v(handle,None,0,None,None,None,fs,len(fs))) and fs.value=="NTFS",
         "HOLD_NON_NTFS_VOLUME")
    final=k.GetFinalPathNameByHandleW
    final.argtypes=[W.HANDLE,W.LPWSTR,W.DWORD,W.DWORD];final.restype=W.DWORD
    buf=C.create_unicode_buffer(32768)
    length=final(handle,buf,len(buf),0)
    need(0<length<len(buf) and buf.value.startswith("\\\\?\\") and
         os.path.normcase(buf.value[4:])==os.path.normcase(str(path)),"HOLD_NATIVE_FINAL_PATH")

class IdentityFile:
    """Original C13 descriptor/hash identity; candidate uses strict read sharing."""
    def __init__(self,path,sha,protected):
        need(is_digest(sha),"HOLD_DIGEST")
        need(type(protected) is bool,"HOLD_MODE")
        self.path=Path(path);self.sha=sha;self.protected=protected
        self.stream=None;self.handle=None;self.initial=None;self.bytes_hashed=0

    def __enter__(self):
        try:
            need(os.name=="nt","HOLD_WINDOWS_NATIVE_REQUIRED")
            if self.protected:
                import msvcrt
                plain_path(self.path)
                self.handle=gg._win_open(self.path,0x80000000,1) # GENERIC_READ, FILE_SHARE_READ only
                try:
                    native_volume_and_path(self.handle,self.path)
                    self.initial,links=gg._win_info(self.handle)
                    need(links==1,"HOLD_ALIAS_LINK_COUNT")
                    fd=msvcrt.open_osfhandle(self.handle,os.O_RDONLY|os.O_BINARY)
                    self.handle=None # fd now owns it
                    try:self.stream=os.fdopen(fd,"rb")
                    except BaseException:os.close(fd);raise
                finally:
                    if self.handle is not None:
                        gg._win_close(self.handle);self.handle=None
            else:
                self.initial=gg._path_identity(self.path)
                self.stream=os.fdopen(gg._open_regular(self.path),"rb")
            need(0<self.initial[2]<=MAX_BYTES,"HOLD_SIZE")
            self._check()
            self._full()
            return self
        except BaseException:
            self.close()
            raise

    def _check(self):
        need(self.stream is not None and not self.stream.closed,"HOLD_CLOSED")
        if self.protected:
            import msvcrt
            plain_path(self.path)
            handle=msvcrt.get_osfhandle(self.stream.fileno())
            native_volume_and_path(handle,self.path)
            identity,links=gg._win_info(handle)
            need(links==1,"HOLD_ALIAS_LINK_COUNT")
        else:identity=gg._file_identity(self.stream)
        need(identity==self.initial==gg._path_identity(self.path),"HOLD_IDENTITY_CHANGED")

    def _full(self):
        need(gg._hash_file(self.stream)==self.sha,"HOLD_DIGEST_CHANGED")
        self.bytes_hashed+=self.initial[2]
        self._check()

    def verify(self):
        self._check()
        if not self.protected:self._full()

    def close(self):
        if self.stream is not None:self.stream.close();self.stream=None

    def __exit__(self,*_):
        self.close()

@dataclass(frozen=True)
class Binding:
    owner: str
    source_sha256: str
    runtime_sha256: str
    epoch: str
    pid: int

    def valid(self):
        return (type(self.owner) is str and 0<len(self.owner)<=64 and
                is_digest(self.source_sha256) and is_digest(self.runtime_sha256) and
                type(self.epoch) is str and re.fullmatch(r"[0-9a-f]{32}",self.epoch) is not None
                and type(self.pid) is int and self.pid==os.getpid())

class Pair:
    """Single caller-controlled lease; never reused after failed boundary/close."""
    def __init__(self,source,runtime,source_sha,runtime_sha,owner,*,protected,child=None,cancel=None):
        self.binding=Binding(owner,source_sha,runtime_sha,uuid.uuid4().hex,os.getpid())
        need(self.binding.valid(),"HOLD_BINDING")
        self.a=IdentityFile(source,source_sha,protected)
        self.b=IdentityFile(runtime,runtime_sha,protected)
        self.stack=ExitStack();self.opened=False;self.closed=False;self.turn=0
        self.child=child;self.cancel=cancel;self.lock=threading.RLock()

    def __enter__(self):
        with self.lock:
            need(not self.opened and not self.closed,"HOLD_LEASE_REUSE")
            self.opened=True
            try:
                self.stack.enter_context(self.a);self.stack.enter_context(self.b)
                need(self.a.initial[:2]!=self.b.initial[:2],"HOLD_SOURCE_RUNTIME_ALIAS")
                return self
            except BaseException:self.close();raise

    def verify(self,binding,turn):
        with self.lock:
            try:
                need(self.opened and not self.closed and self.binding.valid() and
                     type(binding) is Binding and binding==self.binding
                     and type(turn) is int and turn==self.turn+1,"HOLD_LEASE_BINDING_OR_EPOCH")
                need(self.cancel is None or not self.cancel.is_set(),"HOLD_CANCELLED")
                need(self.child is None or self.child.poll() is None,"HOLD_CHILD_EXITED")
                self.a.verify();self.b.verify()
                self.turn=turn
                return (self.binding.source_sha256,self.binding.runtime_sha256,turn)
            except BaseException:self.close();raise

    @property
    def bytes_hashed(self):return self.a.bytes_hashed+self.b.bytes_hashed

    def close(self):
        with self.lock:
            self.closed=True;self.stack.close()

    def __exit__(self,*_):self.close()

def fixture(path,size,seed=b"g13"):
    """Generate bounded non-model material with digest, never download files."""
    need(0<size<=MAX_BYTES,"HOLD_FIXTURE_SIZE")
    block=hashlib.shake_256(seed).digest(1024**2)
    h=hashlib.sha256()
    with Path(path).open("xb") as f:
        remaining=size
        while remaining:
            chunk=block[:min(remaining,len(block))]
            f.write(chunk);h.update(chunk);remaining-=len(chunk)
    return h.hexdigest()

def timed(source,runtime,sh,rh,turns,protected):
    started=time.perf_counter_ns()
    with Pair(source,runtime,sh,rh,"G13_OWNER",protected=protected) as pair:
        admitted=time.perf_counter_ns()
        for turn in range(1,turns+1):
            need(pair.verify(pair.binding,turn)==(sh,rh,turn),"HOLD_PARITY")
        checked=time.perf_counter_ns();hashed=pair.bytes_hashed
    end=time.perf_counter_ns()
    return dict(total_ns=end-started,admission_ns=admitted-started,turn_ns=checked-admitted,
                close_ns=end-checked,logical_hash_bytes=hashed,checks=turns,parity=True)

def benchmark(folder):
    results=[]
    for size in (16*1024**2,144811072):
        source=folder/("source-"+str(size)+".bin");runtime=folder/("runtime-"+str(size)+".bin")
        sh=fixture(source,size);rh=fixture(runtime,10240,b"runtime")
        try:
            for turns in (1,4,8):
                trials=[]
                for repeat in range(3):
                    pair={}
                    for protected in ((False,True) if repeat%2==0 else (True,False)):
                        pair["protected" if protected else "full"]=timed(source,runtime,sh,rh,turns,protected)
                    trials.append(pair)
                med={k:round(statistics.median(x[k]["total_ns"] for x in trials)) for k in ("full","protected")}
                wins=sum(x["protected"]["total_ns"]<x["full"]["total_ns"] for x in trials)
                results.append(dict(source_bytes=size,runtime_bytes=10240,turns=turns,trials=trials,
                    median_total_ns=med,wins=wins,all_exact=True,net_benefit=(wins==3 and med["protected"]<=.9*med["full"])))
        finally:
            source.unlink();runtime.unlink()
    return dict(schema="BCE-GENESIS-G13-PROBE-1",scope="LOCAL_NTFS_SAME_DESCRIPTOR_FIXTURES_ONLY",
                economic_gate="3/3 faster and >=10% median total including admission+close",results=results,
                backend_inference="NOT_RUN",external_path_consumer_admission="HOLD",product_decision="NO_CHANGE")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--benchmark",action="store_true",required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="bce-g13-") as work:
        # Only the internally created fixture root is canonicalized; arbitrary
        # input paths still must pass native final-path equality in IdentityFile.
        print("G13_BENCH "+json.dumps(benchmark(Path(work).resolve(strict=True)),sort_keys=True),flush=True)
