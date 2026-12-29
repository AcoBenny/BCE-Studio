"""Owner-independent finite 8-state/4-symbol machine records only (G10)."""
from __future__ import annotations

import ctypes
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import random
import statistics
import struct
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[3]
FCR = ROOT / "research/bce-executable-memory"
CODE = {"codec": FCR/"BCE-FCR004/codec.py", "lift": FCR/"BCE-FCR004/lift.py",
        "compiler": FCR/"BCE-FCR003/compiler.py", "wir": FCR/"BCE-FCR003/wir.py"}
MODES = ("raw", "compact", "rle", "delta", "recipe")
SHAPES = ("random", "structured", "unique", "shift", "repeat")
SIZES = (128, 1024)
REPEATS = 3
WIDTH = 33
MAX_RECORDS = 1024
MAX_RAW = MAX_RECORDS*WIDTH
MAGIC = b"G10EXACT"
HEADER = struct.Struct(">8sBBII32s32s32s")
SCHEMA = b"G10-v1:state0-7:input0-3:row-major-33:ordered-records"
PROG_LEN = {ord("T"):14, ord("P"):10, ord("C"):5, ord("F"):5}
DISK_CAP = 1024*1024

class Hold(ValueError):
    pass

def need(ok, reason):
    if not ok:
        raise Hold(reason)

def sha(data):
    return hashlib.sha256(data).digest()

def valid(raw):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_RAW and len(raw)%WIDTH==0 and
         all(x < 8 for x in raw), "source shape/domain")
    return len(raw)//WIDTH

def identity(raw, label):
    n = valid(raw)
    need(type(label) is str and 0 < len(label) <= 64 and label.isascii(), "label")
    return (n, sha(raw), sha(SCHEMA+b"\x00"+label.encode("ascii")+b"\x00"+sha(raw)))

def records(raw):
    for i in range(0,len(raw),WIDTH):
        yield raw[i:i+WIDTH]

def machine(rec):
    return rec[0],[list(rec[i:i+4]) for i in range(1,WIDTH,4)]

def restore_machine(program):
    codec = import_codec()
    q,t = codec.decode(program)
    return bytes([q]+list(itertools.chain.from_iterable(t)))

def import_codec():
    path = str(FCR/"BCE-FCR004")
    if path not in sys.path:
        sys.path.insert(0,path)
    import codec
    return codec

def import_lift():
    import_codec()
    import lift
    return lift

def fixture(shape, n):
    need(shape in SHAPES and n in SIZES, "fixture")
    rng = random.Random(0xBCE010 + 1009*SHAPES.index(shape)+n)
    data = []
    if shape == "repeat":
        return b"".join(bytes([i//16%8])*WIDTH for i in range(n))
    if shape == "shift":
        row = bytearray(rng.randrange(8) for _ in range(WIDTH))
        for _ in range(n):
            pos = rng.randrange(WIDTH); row[pos] = (row[pos]+rng.randrange(1,8))%8
            data.append(bytes(row))
    elif shape == "structured":
        for i in range(n):
            labels = list(range(8)); rng.shuffle(labels)
            q = labels[rng.randrange(8)]
            coords = [labels.index(x) for x in range(8)]
            if i%2 == 0:
                shifts = [1]+[rng.randrange(8) for _ in range(3)]
                t = [[labels[(coords[x]+s)%8] for s in shifts] for x in range(8)]
            else:
                offset = rng.randrange(8)
                t = [[labels[coords[x]^1], labels[coords[x]^2],
                      labels[coords[x]^4], labels[coords[x]^offset]] for x in range(8)]
            data.append(bytes([q]+list(itertools.chain.from_iterable(t))))
    elif shape == "unique":
        for _ in range(n):
            cols = []
            for _ in range(4):
                col=list(range(8)); rng.shuffle(col); cols.append(col)
            data.append(bytes([rng.randrange(8)]+list(itertools.chain.from_iterable(zip(*cols)))))
        need(len(set(data))==n,"unique fixture")
    else:
        data = [bytes(rng.randrange(8) for _ in range(WIDTH)) for _ in range(n)]
    raw = b"".join(data)
    valid(raw)
    return raw

def candidate(raw, mode):
    valid(raw)
    need(mode in MODES,"mode")
    tags = {}
    if mode == "raw":
        return raw, {"raw":len(raw)//WIDTH}
    out = bytearray()
    if mode == "rle":
        for x, group in itertools.groupby(raw):
            count = sum(1 for _ in group)
            while count:
                chunk=min(255,count);out.extend((chunk,x));count-=chunk
                need(len(out)<=2*MAX_RAW,"rle candidate cap")
    elif mode == "delta":
        prev=raw[:WIDTH];out.extend(prev)
        for rec in records(raw[WIDTH:]):
            mask=0; changed=bytearray()
            for i,(a,b) in enumerate(zip(prev,rec)):
                if a!=b:mask|=1<<i;changed.append(b)
            out.extend(mask.to_bytes(5,"little"));out.extend(changed);prev=rec
    elif mode == "compact":
        codec=import_codec()
        for rec in records(raw):
            q,t=machine(rec)
            p=codec.encode(b"T",[(q,3)]+[(x,3) for x in rec[1:]])
            if all(len(set(col))==8 for col in zip(*t)):
                p=codec.encode(b"P",[(q,3)]+[(codec.rank(col),16) for col in zip(*t)])
            need(restore_machine(p)==rec,"compact inverse")
            out.extend(p);k=chr(p[0]);tags[k]=tags.get(k,0)+1
    else:
        lift=import_lift()
        for rec in records(raw):
            q,t=machine(rec)
            proposals=lift.propose(q,t)["programs"]
            choices=[bytes.fromhex(proposals[k]) for k in ("C","F") if k in proposals]
            if choices:
                p=min(choices,key=len)
                need(restore_machine(p)==rec,"recipe inverse")
            else:
                p=b"R"+rec
            out.extend(p);k=chr(p[0]);tags[k]=tags.get(k,0)+1
    need(len(out)<=2*MAX_RAW,"candidate cap")
    return bytes(out), tags

def decode_payload(mode,payload,n):
    need(type(n) is int and 1<=n<=MAX_RECORDS and type(payload) is bytes and
         len(payload)<=MAX_RAW, "payload bound")
    size=n*WIDTH
    if mode=="raw":
        need(len(payload)==size,"raw length")
        raw=payload
    elif mode=="rle":
        need(len(payload)%2==0,"rle length")
        out=bytearray();last=None;prev_count=0
        for count,x in zip(payload[::2],payload[1::2]):
            need(count>0 and x<8 and (x!=last or prev_count==255) and len(out)+count<=size,
                 "rle limit/canonical")
            out.extend(bytes([x])*count);last=x;prev_count=count
        raw=bytes(out)
    elif mode=="delta":
        need(len(payload)>=WIDTH,"delta base")
        prev=payload[:WIDTH];out=bytearray(prev);pos=WIDTH
        for _ in range(n-1):
            need(pos+5<=len(payload),"delta mask")
            mask=int.from_bytes(payload[pos:pos+5],"little");pos+=5
            need(mask>>WIDTH==0,"delta mask padding")
            rec=bytearray(prev)
            for i in range(WIDTH):
                if mask&(1<<i):
                    need(pos<len(payload) and payload[pos]<8 and payload[pos]!=rec[i],"delta value")
                    rec[i]=payload[pos];pos+=1
            prev=bytes(rec);out.extend(prev)
        need(pos==len(payload),"delta trailing")
        raw=bytes(out)
    else:
        need(mode in ("compact","recipe"),"decode mode")
        out=bytearray();pos=0
        for _ in range(n):
            need(pos<len(payload),"record truncation")
            tag=payload[pos];allowed=b"TP" if mode=="compact" else b"CFR"
            need(tag in allowed,"record tag")
            width=WIDTH+1 if tag==ord("R") else PROG_LEN[tag]
            need(pos+width<=len(payload),"record length")
            p=payload[pos:pos+width];pos+=width
            out.extend(p[1:] if tag==ord("R") else restore_machine(p))
        need(pos==len(payload),"record trailing")
        raw=bytes(out)
    need(len(raw)==size and valid(raw)==n,"restored domain/length")
    return raw

def prepare(raw, label, request):
    n,h,rev=identity(raw,label)
    payload,tags=candidate(raw,request)
    attempted=len(payload)
    # Selection is strictly before writing/publishing/dispatch; no fallback if
    # a decoder rejects, or on corrupt sources. No candidate ties accepted.
    mode=request if request=="raw" or attempted<len(raw) else "raw"
    if mode=="raw":payload=raw
    header=HEADER.pack(MAGIC,1,MODES.index(mode),n,len(payload),rev,h,sha(payload))
    return header+payload,mode,{"candidate_payload_bytes":attempted,"tags":tags,
                              "stored_payload_bytes":len(payload),"fallback":mode!=request}

def decode_bound(blob, trusted, mode):
    n,h,rev=trusted
    need(type(blob) is bytes and HEADER.size < len(blob)<=HEADER.size+MAX_RAW,"container bound")
    magic,version,tag,count,length,actual_rev,source_hash,payload_hash=HEADER.unpack_from(blob)
    need(magic==MAGIC and version==1 and tag<len(MODES) and MODES[tag]==mode,"container identity")
    need(count==n and actual_rev==rev and source_hash==h,"revision mismatch")
    payload=blob[HEADER.size:]
    need(length==len(payload) and sha(payload)==payload_hash,"payload integrity")
    need(mode=="raw" or length<n*WIDTH,"expansion")
    restored=decode_payload(mode,payload,n)
    need(sha(restored)==h,"source digest")
    return restored

def bounded_read(path,cap):
    with path.open("rb") as f:
        blob=f.read(cap+1)
    need(len(blob)<=cap,"read cap")
    return blob

def exclusive(path,content):
    # Private temporary stage only. No overwrite of preexisting outputs.
    with path.open("xb") as f:
        f.write(content);f.flush();os.fsync(f.fileno())

def counters():
    if os.name=="nt":
        from ctypes import wintypes as W
        class IO(ctypes.Structure):
            _fields_=[(x,ctypes.c_ulonglong) for x in
                      ("read_ops","write_ops","other_ops","read_bytes","write_bytes","other_bytes")]
        class Mem(ctypes.Structure):
            _fields_=[("cb",W.DWORD),("faults",W.DWORD)]+[(x,ctypes.c_size_t) for x in
                      ("peak_ws","ws","peak_pool_paged","pool_paged","peak_pool_nonpaged",
                       "pool_nonpaged","pagefile","peak_pagefile","private")]
        k=ctypes.WinDLL("kernel32",use_last_error=True);ps=ctypes.WinDLL("psapi",use_last_error=True)
        k.GetCurrentProcess.restype=W.HANDLE;proc=k.GetCurrentProcess()
        k.GetProcessIoCounters.argtypes=[W.HANDLE,ctypes.POINTER(IO)];k.GetProcessIoCounters.restype=W.BOOL
        ps.GetProcessMemoryInfo.argtypes=[W.HANDLE,ctypes.POINTER(Mem),W.DWORD];ps.GetProcessMemoryInfo.restype=W.BOOL
        io=IO();m=Mem();m.cb=ctypes.sizeof(m)
        need(k.GetProcessIoCounters(proc,ctypes.byref(io)) and
             ps.GetProcessMemoryInfo(proc,ctypes.byref(m),m.cb),"Windows counters")
        return {"io":{x:getattr(io,x) for x,_ in IO._fields_},"rss":m.peak_ws,"commit":m.peak_pagefile}
    import resource
    vals={}
    with open("/proc/self/io",encoding="ascii") as f:
        for line in f:
            k,v=line.split(":");vals[k]=int(v)
    need(all(k in vals for k in ("rchar","wchar","syscr","syscw","read_bytes","write_bytes")),"Linux counters")
    return {"io":vals,"rss":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"commit":None}

def io_delta(a,b):
    return {k:b["io"][k]-v for k,v in a["io"].items()}

def allocated(path):
    if os.name!="nt":
        return path.stat().st_blocks*512
    import msvcrt
    from ctypes import wintypes as W
    class Info(ctypes.Structure):
        _fields_=[("allocation",ctypes.c_longlong),("eof",ctypes.c_longlong),
                  ("links",W.DWORD),("delete_pending",ctypes.c_ubyte),("directory",ctypes.c_ubyte)]
    fn=ctypes.WinDLL("kernel32",use_last_error=True).GetFileInformationByHandleEx
    fn.argtypes=[W.HANDLE,ctypes.c_int,ctypes.c_void_p,W.DWORD];fn.restype=W.BOOL
    with path.open("rb") as f:
        info=Info()
        need(fn(msvcrt.get_osfhandle(f.fileno()),1,ctypes.byref(info),ctypes.sizeof(info)),"allocation query")
    return info.allocation

def sample(source,stage):
    paths=[source]+list(stage.iterdir())
    need(all(p.is_file() and not p.is_symlink() for p in paths),"private stage")
    logical=sum(p.stat().st_size for p in paths)
    alloc=sum(allocated(p) for p in paths)
    need(logical<=DISK_CAP and alloc<=DISK_CAP,"sampled disk bound")
    return logical,alloc

def dep_bytes(mode):
    keys=("codec",) if mode=="compact" else tuple(CODE) if mode=="recipe" else ()
    return sum(CODE[x].stat().st_size for x in keys)

def worker(request,shape,size,source,h,rev,launch):
    label=f"{shape}:{size}"
    trusted=(size,bytes.fromhex(h),bytes.fromhex(rev))
    before=counters()
    with tempfile.TemporaryDirectory(prefix="bce-g10-") as d:
        stage=Path(d);archive=stage/"data.bin";out=stage/"restored.bin"
        raw=bounded_read(source,MAX_RAW)
        need(identity(raw,label)==trusted,"source revision")
        samples=[sample(source,stage)]
        t=time.perf_counter_ns()
        blob,mode,meta=prepare(raw,label,request)
        encode_ms=(time.perf_counter_ns()-t)/1e6
        archive_bytes=len(blob);exclusive(archive,blob);archive_alloc=allocated(archive)
        samples.append(sample(source,stage));del blob
        timings=[];answers=[]
        for _ in range(2):
            t=time.perf_counter_ns()
            data=decode_bound(bounded_read(archive,HEADER.size+MAX_RAW),trusted,mode)
            need(data==raw,"byte parity")
            exclusive(out,data)
            need(bounded_read(out,MAX_RAW)==raw,"persisted parity")
            answers.append(sha(data).hex());del data
            samples.append(sample(source,stage));out.unlink()
            timings.append((time.perf_counter_ns()-t)/1e6)
            if len(timings)==1:cold_ms=(time.perf_counter_ns()-launch)/1e6
        need(bounded_read(source,MAX_RAW)==raw and identity(raw,label)==trusted,"source changed")
        final_archive=archive.stat().st_size
    after=counters()
    return dict(request=request,stored_mode=mode,shape=shape,size=size,source_sha256=h,revision=rev,
                restored_sha256=answers,raw_bytes=len(raw),archive_bytes=archive_bytes,
                archive_allocated_bytes=archive_alloc,header_bytes=HEADER.size,
                final_archive_bytes=final_archive,scope_code_bytes=Path(__file__).stat().st_size,
                request_dependency_bytes=dep_bytes(request),decoder_dependency_bytes=dep_bytes(mode),
                index_bytes=0,encode_ms=encode_ms,cold_e2e_ms=cold_ms,restore_ms=timings,
                full_cleanup_ms=(time.perf_counter_ns()-launch)/1e6,peak_rss_bytes=after["rss"],
                peak_commit_bytes=after["commit"],io_delta=io_delta(before,after),
                peak_logical_disk_bytes=max(x[0] for x in samples),
                peak_allocated_disk_bytes=max(x[1] for x in samples),**meta)

def main():
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        _,mode,shape,n,p,h,rev,t=sys.argv[1:]
        print(json.dumps(worker(mode,shape,int(n),Path(p),h,rev,int(t)),sort_keys=True));return
    print("G10_HOST "+json.dumps({"host":platform.platform(),"python":sys.version,
        "clock":"perf_counter_ns","memory":"worker lifetime peak RSS/WS",
        "io":"process counters; not physical SSD","disk":"sampled file sizes & allocated bytes"}),flush=True)
    rows=[]
    with tempfile.TemporaryDirectory(prefix="bce-g10-fixtures-") as tmp:
        for n in SIZES:
            for shape in SHAPES:
                label=f"{shape}:{n}";raw=fixture(shape,n);_,h,rev=identity(raw,label)
                source=Path(tmp)/"source.bin";exclusive(source,raw)
                for repeat in range(REPEATS):
                    offset=(repeat+SHAPES.index(shape)+SIZES.index(n))%len(MODES)
                    for mode in MODES[offset:]+MODES[:offset]:
                        start=time.perf_counter_ns()
                        result=subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),
                            "--worker",mode,shape,str(n),str(source),h.hex(),rev.hex(),str(start)],
                            capture_output=True,text=True,timeout=60)
                        elapsed=(time.perf_counter_ns()-start)/1e6
                        if result.returncode:
                            print("G10_ARM_ERROR "+mode+" "+result.stderr[-8192:],flush=True)
                            raise Hold("arm failed; no retry")
                        row=json.loads(result.stdout);row.update(repeat=repeat,supervisor_total_ms=elapsed)
                        need(row["restored_sha256"]==[h.hex(),h.hex()] and row["source_sha256"]==h.hex()
                             and row["revision"]==rev.hex() and row["request"]==mode and row["shape"]==shape
                             and row["size"]==n and row["full_cleanup_ms"]<=elapsed,"trial identity")
                        rows.append(row);print("G10_ROW "+json.dumps(row,sort_keys=True),flush=True)
                need(bounded_read(source,MAX_RAW)==raw,"fixture changed");source.unlink()
    print("G10_SUMMARY "+json.dumps({"status":"PASS_IN_SCOPE","rows":len(rows),
         "restores":sum(len(r["restored_sha256"]) for r in rows)},sort_keys=True),flush=True)

if __name__=="__main__":
    main()
