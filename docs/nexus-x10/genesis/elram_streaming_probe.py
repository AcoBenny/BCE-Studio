"""G09 experimental, source-bound positive ground reachability economics.

Three arms: actual original BCE-009 indexed BFS, direct SQLite indexed BFS,
and the same SQLite cursor with disk-backed frontier/distinct/witness pointers.
No FCR mutation, production storage migration, inference, or new index format.
"""
from __future__ import annotations

from collections import deque
from contextlib import closing
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[3]
ORIGINAL = ROOT/"research/bce-executable-memory"
sys.path.insert(0,str(ORIGINAL/"BCE-009"))
sys.path.insert(0,str(ORIGINAL/"BCE-012"))
from runtime import Runtime
from core import Core
import bridge as B

SC = {"edge":["obj","obj"],"reach":["obj","obj"]}
RULES = (
    {"kind":"rule","head":["reach","?x","?y"],"body":[["edge","?x","?y"]],"guards":[]},
    {"kind":"rule","head":["reach","?x","?z"],"body":[["reach","?x","?y"],["edge","?y","?z"]],"guards":[]},
)
MODES = ("original_bfs","sqlite_indexed","elram_disk")
SIZES = (128,1024)
SHAPES = ("uniform","skewed","negative")
ROUNDS = 3
WORK_CAP = 20000
CELL_CAP = 1024
NODE_CAP = 1024
PROOF_CAP = 2048
SOURCE_CAP = 8*1024**2
DISK_CAP = 8*1024**2
PAGES = 512
CACHE_KIB = 128

class ProbeHold(ValueError):
    pass

def need(ok,reason):
    if not ok:
        raise ProbeHold(reason)

def canon(x):
    return B.canon(x).encode("ascii")

def digest(x):
    return hashlib.sha256(canon(x)).hexdigest()

def file_sha(p):
    p=Path(p)
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=SOURCE_CAP,"source envelope")
    need(not any(Path(str(p)+s).exists() for s in ("-wal","-shm","-journal")),"source sidecar")
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(65536),b""):
            h.update(chunk)
    return h.hexdigest()

def query_specs(shape):
    if shape=="uniform":
        return [["reach","u0000_0","u0000_4"],["reach","u0001_0","u0001_4"]],["OK","OK"]
    if shape=="skewed":
        return [["reach","hub","leaf0000"],["reach","hub","z"]],["OK","OK"]
    need(shape=="negative","shape")
    return [["reach","n0000","missing0"],["reach","n0001","missing1"]],["UNKNOWN","UNKNOWN"]

def fixture(shape, size):
    need(shape in SHAPES and size in SIZES,"fixture size/shape")
    n=size-2
    if shape=="uniform":
        edges=[(f"u{i//4:04d}_{i%4}",f"u{i//4:04d}_{i%4+1}") for i in range(n)]
        goals=[["reach","u0000_0","u0000_4"],["reach","u0001_0","u0001_4"]]
        expected=["OK","OK"]
    elif shape=="skewed":
        edges=[("hub",f"leaf{i:04d}") for i in range(n-3)]
        edges += [("leaf0000","z"),("leaf0001","z"),("leaf0002","hub")]
        goals=[["reach","hub","leaf0000"],["reach","hub","z"]]
        expected=["OK","OK"]
    else:
        edges=[(f"n{(i-1)//2:04d}",f"n{i:04d}") for i in range(1,n)]
        edges += [(f"n{n-1:04d}","n0000")]
        # Both requested targets do not exist; root component has a real cycle.
        goals=[["reach","n0000","missing0"],["reach","n0001","missing1"]]
        expected=["UNKNOWN","UNKNOWN"]
    need(len(edges)==n and len(set(edges))==n,"fixture uniqueness")
    need((goals,expected)==query_specs(shape),"query specification")
    return edges,goals,expected

def seed(path,shape,size):
    edges,_,_=fixture(shape,size)
    # Private authored fixture, same original DDL and canonical bodies. Bulk
    # fixture construction is not a production write or timed import result.
    init=Core(path,SC)
    init.close()
    bodies=[{"kind":"fact","atom":["edge",a,b]} for a,b in edges]+list(RULES)
    with closing(sqlite3.connect(path)) as db:
        with db:
            db.executemany("INSERT INTO cell(slot,id,body,active) VALUES(?,?,?,1)",
                           ((i,digest(b),canon(b).decode("ascii")) for i,b in enumerate(bodies,1)))
        need(db.execute("PRAGMA quick_check").fetchone()==("ok",),"seed integrity")
    return file_sha(path)

def open_ro(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)

def configure(db):
    need(db.execute("PRAGMA page_size").fetchone()[0]==4096,"page size")
    need(db.execute("PRAGMA journal_mode=DELETE").fetchone()[0]=="delete","journal")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute(f"PRAGMA cache_size=-{CACHE_KIB}")
    db.execute("PRAGMA mmap_size=0")
    db.execute("PRAGMA cache_spill=OFF")
    need(db.execute(f"PRAGMA max_page_count={PAGES}").fetchone()[0]==PAGES,"page cap")
    db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED,0)

class DiskMeter:
    def __init__(self,root):
        self.root=Path(root);self.peak=0;self.peak_files={}
    def sample(self):
        sizes={}
        for p in self.root.iterdir():
            need(p.is_file() and not p.is_symlink() and p.name in
                 {"source.db","edges.db","edges.db-journal","frontier.db","frontier.db-journal"},
                 "foreign stage entry")
            sizes[p.name]=p.stat().st_size
        amount=sum(sizes.values())
        need(amount<=DISK_CAP,"sampled disk envelope")
        if amount>self.peak:
            self.peak=amount;self.peak_files=sizes
        return amount

def build_index(source, path, source_sha, count, disk):
    need(file_sha(source)==source_sha,"source identity")
    rules={digest(x):x for x in RULES}
    seen_rules=set();rows=0
    db=sqlite3.connect(path)
    try:
        configure(db)
        db.execute("CREATE TABLE edge(src TEXT NOT NULL,cid TEXT NOT NULL,dst TEXT NOT NULL, PRIMARY KEY(src,cid)) WITHOUT ROWID")
        db.execute("CREATE TABLE binding(id INTEGER PRIMARY KEY CHECK(id=1),sha TEXT NOT NULL,records INTEGER NOT NULL)")
        with closing(open_ro(source)) as src:
            need(src.execute("SELECT v FROM meta WHERE k='schema'").fetchone()==(B.canon(SC),),"source schema")
            need(src.execute("SELECT count(*) FROM dep").fetchone()==(0,),"unsupported dependency/macro")
            with db:
                for slot,cid,raw,on in src.execute("SELECT slot,id,body,active FROM cell ORDER BY slot"):
                    rows+=1
                    need(rows<=CELL_CAP and slot==rows and on==1,"source bounds/active")
                    b=B.strict(raw)
                    need(digest(b)==cid and canon(b).decode("ascii")==raw,"source cell identity")
                    if cid in rules:
                        need(b==rules[cid] and cid not in seen_rules,"rule binding")
                        seen_rules.add(cid)
                    else:
                        need(type(b) is dict and set(b)=={"kind","atom"} and b["kind"]=="fact",
                             "HOLD_UNSUPPORTED_SOURCE")
                        atom=b["atom"]
                        need(type(atom) is list and len(atom)==3 and atom[0]=="edge" and
                             all(type(x) is str and 0<len(x)<=32 and x.isascii() and
                                 all(c.islower() or c.isdigit() or c=="_" for c in x) for x in atom[1:]),
                             "HOLD_NOT_POSITIVE_EDGE")
                        db.execute("INSERT INTO edge VALUES(?,?,?)",(atom[1],cid,atom[2]))
                need(rows==count and seen_rules==set(rules),"source completeness")
                db.execute("INSERT INTO binding VALUES(1,?,?)",(source_sha,rows))
                disk.sample()
        need(db.execute("SELECT count(*) FROM edge").fetchone()==(count-2,),"index cardinality")
        need(db.execute("PRAGMA quick_check").fetchone()==("ok",),"index integrity")
        need(file_sha(source)==source_sha,"source changed")
        disk.sample()
        return db,{"source_rows":rows,"index_rows":rows-2,
                   "index_bytes":path.stat().st_size,"index_pages":db.execute("PRAGMA page_count").fetchone()[0]}
    except BaseException:
        db.close()
        raise

class RamFrontier:
    def __init__(self,source,cap):
        self.queue=deque([source]);self.parents={source:(None,None)};self.cap=cap
        self.reads=0;self.writes=1
    def pop(self):
        self.reads+=1
        return self.queue.popleft() if self.queue else None
    def visit(self,node,parent,cid):
        self.reads+=1
        if node in self.parents:return False
        need(len(self.parents)<self.cap,"frontier cap")
        self.parents[node]=(parent,cid);self.queue.append(node);self.writes+=1
        return True
    def parent(self,node):
        self.reads+=1
        return self.parents[node]
    def contains(self,node):
        self.reads+=1
        return node in self.parents
    def count(self):
        return len(self.parents)

class DiskFrontier:
    def __init__(self,db,source,cap):
        self.db=db;self.cap=cap;self.seq=1;self.n=1
        self.reads=0;self.writes=1
        db.execute("CREATE TABLE visited(seq INTEGER PRIMARY KEY,node TEXT UNIQUE NOT NULL,parent TEXT,cid TEXT)")
        db.execute("INSERT INTO visited(node) VALUES(?)",(source,))
    def pop(self):
        self.reads+=1
        row=self.db.execute("SELECT node FROM visited WHERE seq=?",(self.seq,)).fetchone()
        if row is None:return None
        self.seq+=1
        return row[0]
    def visit(self,node,parent,cid):
        self.reads+=1
        if self.db.execute("SELECT 1 FROM visited WHERE node=?",(node,)).fetchone():return False
        need(self.n<self.cap,"frontier cap")
        self.db.execute("INSERT INTO visited(node,parent,cid) VALUES(?,?,?)",(node,parent,cid))
        self.n+=1;self.writes+=1
        return True
    def parent(self,node):
        self.reads+=1
        return self.db.execute("SELECT parent,cid FROM visited WHERE node=?",(node,)).fetchone()
    def contains(self,node):
        self.reads+=1
        return self.db.execute("SELECT 1 FROM visited WHERE node=?",(node,)).fetchone() is not None
    def count(self):
        return self.n

def check_goal(goal):
    need(type(goal) is list and len(goal)==3 and goal[0]=="reach" and
         all(type(x) is str and 0<len(x)<=32 and x.isascii() and
             all(c.islower() or c.isdigit() or c=="_" for c in x) for x in goal[1:]) and
         goal[1]!=goal[2],"HOLD_GROUND_DISTINCT_ONLY")

def walk(edge_db,frontier,goal,budget=WORK_CAP):
    need(type(budget) is int and 1<=budget<=WORK_CAP,"work limit")
    check_goal(goal)
    source,target=goal[1:]
    work=0;adjacency=0;stream_rows=0
    def tick():
        nonlocal work
        need(work<budget,"work cap");work+=1
    tick()
    found=False
    while True:
        node=frontier.pop()
        if node is None:break
        tick();adjacency+=1
        # Indexed cursor, no fetchall, deterministic producer identity order
        # matches original BCE-009. Scan complete expanded adjacency.
        for cid,dst in edge_db.execute("SELECT cid,dst FROM edge WHERE src=? ORDER BY cid",(node,)):
            tick();stream_rows+=1
            if frontier.visit(dst,node,cid) and dst==target:
                found=True
        if found:break
    proof=[]
    if found:
        nxt=target;reverse=[]
        while nxt!=source:
            need(len(reverse)<PROOF_CAP//2,"proof cap")
            parent,cid=frontier.parent(nxt)
            need(parent is not None and cid is not None,"broken witness")
            reverse.append((parent,nxt,cid));nxt=parent
        for parent,node,cid in reversed(reverse):
            tick();tick()
            atom=["edge",parent,node]
            proof.append({"cell":cid,"atom":atom,"parents":[]})
            parents=[atom] if parent==source else [["reach",source,parent],atom]
            proof.append({"cell":digest(RULES[0 if parent==source else 1]),
                          "atom":["reach",source,node],"parents":parents})
    row={"goal":goal,"status":"OK" if found else "UNKNOWN","matches":[goal] if found else [],
         "proof":proof,"learned":None,"work":work}
    metrics={"adjacency_queries":adjacency,"stream_rows":stream_rows,"frontier_records":frontier.count(),
             "frontier_reads":frontier.reads,"frontier_writes":frontier.writes}
    return row,metrics

def indexed_query(mode,db,goal,disk,budget=WORK_CAP,node_cap=NODE_CAP):
    need(mode in ("sqlite_indexed","elram_disk"),"indexed mode")
    check_goal(goal)
    need(type(node_cap) is int and 1<=node_cap<=NODE_CAP,"node limit")
    if mode=="sqlite_indexed":
        return walk(db,RamFrontier(goal[1],node_cap),goal,budget)
    p=disk.root/"frontier.db"
    need(not p.exists(),"unexpected prior spool")
    try:
        with closing(sqlite3.connect(p)) as spool:
            configure(spool)
            with spool:
                spool.execute("BEGIN IMMEDIATE")
                result,metrics=walk(db,DiskFrontier(spool,goal[1],node_cap),goal,budget)
                metrics["spool_pages"]=spool.execute("PRAGMA page_count").fetchone()[0]
                metrics["spool_bytes_in_transaction"]=disk.sample()
            metrics["spool_bytes"]=p.stat().st_size
            disk.sample()
        return result,metrics
    finally:
        # Only the owned disposable spool after all handles have been closed.
        if p.exists():
            need(not Path(str(p)+"-journal").exists(),"spool recovery sidecar; preserve")
            p.unlink()

def verify_result(source,goal,status,row):
    need(row.get("status")==status and row.get("matches")==([goal] if status=="OK" else []) and
         row.get("goal")==goal and type(row.get("work")) is int and 0<=row["work"]<=WORK_CAP,
         "exact fixture result/work")
    proof=row.get("proof")
    need(type(proof) is list and len(proof)<=PROOF_CAP,"proof count")
    cells={}
    with closing(open_ro(source)) as db:
        for pr in proof:
            cid=pr["cell"]
            if cid not in cells:
                r=db.execute("SELECT body,active FROM cell WHERE id=?",(cid,)).fetchone()
                need(r is not None and r[1]==1,"missing/noncurrent proof source")
                body=B.strict(r[0]);need(digest(body)==cid,"proof identity")
                cells[cid]=body
    B.verify(row,goal,cells)
    normalized=sorted(proof,key=canon)
    return {"goal":goal,"status":status,"matches":row["matches"],"proof_sha256":digest(normalized),
            "proof_rows":len(proof),"proof_source_cells":len(cells),"work":row["work"],
            "output_bytes":len(canon({"goal":goal,"status":status,"matches":row["matches"],"proof":normalized}))}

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
        k.GetCurrentProcess.restype=W.HANDLE
        proc=k.GetCurrentProcess()
        k.GetProcessIoCounters.argtypes=[W.HANDLE,ctypes.POINTER(IO)];k.GetProcessIoCounters.restype=W.BOOL
        ps.GetProcessMemoryInfo.argtypes=[W.HANDLE,ctypes.POINTER(Mem),W.DWORD];ps.GetProcessMemoryInfo.restype=W.BOOL
        io=IO();m=Mem();m.cb=ctypes.sizeof(m)
        need(k.GetProcessIoCounters(proc,ctypes.byref(io)) and
             ps.GetProcessMemoryInfo(proc,ctypes.byref(m),m.cb),"Windows counters unavailable")
        return {"io":{x:getattr(io,x) for x,_ in IO._fields_},"peak_rss_bytes":m.peak_ws,
                "peak_commit_bytes":m.peak_pagefile,"current_private_bytes":m.private}
    import resource
    vals={}
    with open("/proc/self/io",encoding="ascii") as f:
        for line in f:
            k,v=line.split(":");vals[k]=int(v)
    need(all(k in vals for k in ("rchar","wchar","syscr","syscw","read_bytes","write_bytes")),
         "Linux process counters unavailable")
    return {"io":vals,"peak_rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            "peak_commit_bytes":None,"current_private_bytes":None}

def delta(a,b):
    return {k:b["io"][k]-v for k,v in a["io"].items() if k in b["io"]}

def worker(mode,shape,size,seed_path,expected_sha,launch_ns):
    need(mode in MODES and shape in SHAPES and size in SIZES,"mode/fixture")
    goals,statuses=query_specs(shape)
    before=counters()
    with tempfile.TemporaryDirectory(prefix="bce-g09-stage-") as tmp:
        root=Path(tmp);source=root/"source.db";disk=DiskMeter(root)
        need(file_sha(seed_path)==expected_sha,"seed digest")
        shutil.copyfile(seed_path,source)
        need(file_sha(source)==expected_sha,"stage digest")
        disk.sample()
        prep=time.perf_counter_ns()
        engine=None;db=None
        info={"index_rows":0,"index_bytes":0,"source_rows":size,"index_pages":0}
        try:
            if mode=="original_bfs":
                engine=Runtime(source,SC)
                need(len(engine.idx.cells)==size,"original source count")
            else:
                db,info=build_index(source,root/"edges.db",expected_sha,size,disk)
            setup_ms=(time.perf_counter_ns()-prep)/1e6
            out=[];phase_ms=[];phase_io=[]
            for goal,status in zip(goals,statuses):
                t=time.perf_counter_ns();a=counters()
                need(file_sha(source)==expected_sha,"revision before")
                if engine is not None:
                    row=B.strict(B.canon(engine.query(goal,budget=WORK_CAP,learn=False,
                                                         route="inverted",trace=False)),1048576)
                    need(row.get("solver")=="indexed_bfs","actual original BFS route")
                    metrics={"solver":row["solver"]}
                else:
                    need(db.execute("SELECT sha,records FROM binding WHERE id=1").fetchone()==
                         (expected_sha,size),"index binding")
                    row,metrics=indexed_query(mode,db,goal,disk)
                checked=verify_result(source,goal,status,row)
                need(file_sha(source)==expected_sha,"revision after")
                disk.sample()
                checked["metrics"]=metrics;out.append(checked)
                phase_ms.append((time.perf_counter_ns()-t)/1e6)
                phase_io.append(delta(a,counters()))
                if len(out)==1:cold_end=time.perf_counter_ns()
        finally:
            if engine is not None:engine.close()
            if db is not None:db.close()
        need(file_sha(source)==expected_sha and file_sha(seed_path)==expected_sha,"closed unchanged source")
        final_bytes=disk.sample()
        warm_end=time.perf_counter_ns()
    after=counters()
    return {"mode":mode,"shape":shape,"size":size,"source_sha256":expected_sha,"answers":out,
            "setup_ms":setup_ms,"cold_e2e_ms":(cold_end-launch_ns)/1e6,
            "warm_query_ms":phase_ms[1],"query_ms":phase_ms,
            "both_checked_ms":(warm_end-launch_ns)/1e6,
            "full_cleanup_ms":(time.perf_counter_ns()-launch_ns)/1e6,
            "peak_rss_bytes":after["peak_rss_bytes"],"peak_commit_bytes":after["peak_commit_bytes"],
            "io_delta":delta(before,after),"query_io_delta":phase_io,
            "disk_peak_sampled_bytes":disk.peak,"disk_peak_files":disk.peak_files,
            "final_stage_bytes":final_bytes,**info}

def main():
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        _,mode,shape,size,path,h,ns=sys.argv[1:]
        print(json.dumps(worker(mode,shape,int(size),Path(path),h,int(ns)),sort_keys=True));return
    print("G09_HOST "+json.dumps({"host":platform.platform(),"python":sys.version,
          "sqlite":sqlite3.sqlite_version,"io_scope":"process IO, not physical SSD",
          "peak_scope":"single worker lifetime high-water RSS/WS"}),flush=True)
    records=[]
    with tempfile.TemporaryDirectory(prefix="bce-g09-seeds-") as tmp:
        for size in SIZES:
            for shape in SHAPES:
                path=Path(tmp)/f"{shape}-{size}.db";h=seed(path,shape,size)
                for repeat in range(ROUNDS):
                    offset=(repeat+SHAPES.index(shape)+SIZES.index(size))%len(MODES)
                    order=MODES[offset:]+MODES[:offset];pair=[]
                    for mode in order:
                        start=time.perf_counter_ns()
                        result=subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),
                            "--worker",mode,shape,str(size),str(path),h,str(start)],
                            capture_output=True,text=True,timeout=60)
                        elapsed=(time.perf_counter_ns()-start)/1e6
                        if result.returncode:
                            print("G09_ARM_ERROR "+mode+" "+result.stderr[-8192:],flush=True)
                            raise ProbeHold("arm failed; no retry")
                        row=json.loads(result.stdout);row.update(repeat=repeat,supervisor_total_ms=elapsed)
                        need(row["mode"]==mode and row["size"]==size and row["shape"]==shape and
                             row["source_sha256"]==h and row["full_cleanup_ms"]<=elapsed,"trial identity")
                        records.append(row);pair.append(row)
                        print("G09_ROW "+json.dumps(row,sort_keys=True),flush=True)
                    def projection(x):
                        return [{k:a[k] for k in ("goal","status","matches","proof_sha256","proof_rows","proof_source_cells")} for a in x["answers"]]
                    need(len({B.canon(projection(x)) for x in pair})==1,"paired exact answers/provenance")
                    need(file_sha(path)==h,"seed changed")
    medians=[]
    for size in SIZES:
        for shape in SHAPES:
            for mode in MODES:
                group=[r for r in records if (r["size"],r["shape"],r["mode"])==(size,shape,mode)]
                need(len(group)==ROUNDS,"incomplete trials")
                medians.append({"size":size,"shape":shape,"mode":mode,"trials":len(group),
                    **{k:statistics.median(r[k] for r in group) for k in
                       ("cold_e2e_ms","warm_query_ms","both_checked_ms","full_cleanup_ms","setup_ms",
                        "peak_rss_bytes","disk_peak_sampled_bytes","index_bytes","final_stage_bytes")},
                    "io_medians":{k:statistics.median(r["io_delta"][k] for r in group) for k in group[0]["io_delta"]}})
    print("G09_SUMMARY "+json.dumps({"status":"PASS_IN_SCOPE","rows":len(records),
          "checked_results":sum(len(r["answers"]) for r in records),"medians":medians},sort_keys=True),flush=True)

if __name__=="__main__":
    main()
