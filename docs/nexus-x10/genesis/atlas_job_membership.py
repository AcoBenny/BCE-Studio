"""G12.2b native Job-only membership diagnostic, not an admission substitute.
No process handles retained across samples; observer never changes original return values.
"""
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import ntpath
import os
from pathlib import Path
import struct
import sys
import time
import atlas_real_probe as probe
import atlas_diagnostic as diagnostic

MAX_MEMBERS = 16
MAX_ROWS = 24
CAP = 2048 * 1024**2

def decode_ids(raw, pointer_size):
    if pointer_size not in (4, 8) or len(raw) != 8 + MAX_MEMBERS * pointer_size:
        raise ValueError("HOLD_LIST_BUFFER")
    assigned, returned = struct.unpack_from("<II", raw)
    if assigned != returned or returned > MAX_MEMBERS:
        raise ValueError("HOLD_INCOMPLETE_JOB_LIST")
    pids = list(struct.unpack_from("<" + ("I" if pointer_size == 4 else "Q") * returned, raw, 8))
    if any(not 0 < p <= 0xffffffff for p in pids) or len(set(pids)) != len(pids):
        raise ValueError("HOLD_INVALID_JOB_LIST")
    return pids

def job_ids(job):
    size = 8 + MAX_MEMBERS * C.sizeof(C.c_void_p)
    buffer = C.create_string_buffer(size)
    actual = W.DWORD()
    if not job.query(job.handle, 3, buffer, size, C.byref(actual)):
        raise ValueError("HOLD_JOB_LIST_QUERY")
    if actual.value and not 8 <= actual.value <= size:
        raise ValueError("HOLD_JOB_LIST_LENGTH")
    ids = decode_ids(buffer.raw, C.sizeof(C.c_void_p))
    if actual.value and actual.value < 8 + len(ids)*C.sizeof(C.c_void_p):
        raise ValueError("HOLD_JOB_LIST_LENGTH")
    return ids

class MemberReader:
    def __init__(self, real):
        k = C.WinDLL("kernel32", use_last_error=True)
        api = lambda n,a,r: real.win_api(k,n,a,r)
        self.open = api("OpenProcess", [W.DWORD,W.BOOL,W.DWORD], W.HANDLE)
        self.close = api("CloseHandle", [W.HANDLE], W.BOOL)
        self.pid = api("GetProcessId", [W.HANDLE], W.DWORD)
        self.in_job = api("IsProcessInJob", [W.HANDLE,W.HANDLE,C.POINTER(W.BOOL)], W.BOOL)
        self.times = api("GetProcessTimes", [W.HANDLE]+[C.POINTER(W.FILETIME)]*4,W.BOOL)
        self.image = api("QueryFullProcessImageNameW",[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)],W.BOOL)
        self.wait = api("WaitForSingleObject",[W.HANDLE,W.DWORD], W.DWORD)

    def member(self, job, pid, owner_pid):
        row = dict(pid=pid, owned_pid=(pid==owner_pid), status="UNVERIFIED")
        handle = self.open(0x1000|0x100000,False,pid) # QUERY_LIMITED_INFORMATION | SYNCHRONIZE
        if not handle:
            row["error"]="OPEN_MEMBER_FAILED"
            return row
        try:
            inside=W.BOOL()
            if self.pid(handle)!=pid or not self.in_job(handle,job.handle,C.byref(inside)) or not inside.value:
                row["error"]="MEMBERSHIP_CHANGED"
                return row
            created,exited,kernel,user=(W.FILETIME() for _ in range(4))
            if not self.times(handle,C.byref(created),C.byref(exited),C.byref(kernel),C.byref(user)):
                row["error"]="MEMBER_TIMES_UNAVAILABLE"
                return row
            ticks=lambda x:(int(x.dwHighDateTime)<<32)|int(x.dwLowDateTime)
            buf=C.create_unicode_buffer(32768);length=W.DWORD(len(buf))
            if not self.image(handle,0,buf,C.byref(length)) or not length.value:
                row["error"]="MEMBER_IMAGE_UNAVAILABLE"
                return row
            wait=self.wait(handle,0)
            if wait not in (0,258):
                row["error"]="MEMBER_STATE_UNAVAILABLE"
                return row
            row.update(status="HANDLE_VERIFIED",image_basename=ntpath.basename(buf.value),
                image_path_sha256=hashlib.sha256(buf.value.casefold().encode("utf-16le")).hexdigest(),
                creation_filetime=ticks(created),exit_filetime=ticks(exited),
                state="EXITED" if wait==0 else "LIVE")
            return row
        finally:
            self.close(handle)

    def snapshot(self,job):
        # Accounting is sampled around the list; no assertion of atomicity.
        before=job.active()
        owner_pid=int(self.pid(job.process)) if job.process else None
        first=job_ids(job)
        members=[self.member(job,p,owner_pid) for p in first]
        final=job_ids(job)
        after=job.active()
        return dict(status="NATIVE_LIST_OBSERVED",time_ns=time.monotonic_ns(),owned_pid=owner_pid,
                    active_before=before,active_after=after,listed_pids=first,listed_after=final,
                    list_stable=first==final,members=members)

class MembershipObserver(diagnostic.Observer):
    def __init__(self,pilot):
        super().__init__(pilot)
        self.reader=MemberReader(pilot.real)
        self.close_code=pilot.real.WinJob.close.__code__
        self.membership=[]
        self.omitted=0

    def append(self,job,event,observed=None):
        if len(self.membership)>=MAX_ROWS:
            self.omitted+=1
            return
        try:
            self.membership.append(dict(event=event,observed_active=observed,**self.reader.snapshot(job)))
        except Exception as exc:
            self.membership.append(dict(event=event,status="HOLD_MEMBERSHIP_UNVERIFIED",
                reason=str(exc) if str(exc).startswith("HOLD_") else type(exc).__name__))

    def __call__(self,frame,event,arg):
        super().__call__(frame,event,arg)
        if frame.f_code is self.sample and event=="return" and type(arg) is dict:
            # Preserve a slot for close; anomalous observations always recorded unless bounded cap reached.
            if self.sample_count<=6 or arg.get("active_processes")!=1:
                self.append(frame.f_locals["self"],"ORIGINAL_SAMPLE_RETURN",arg.get("active_processes"))
        elif frame.f_code is self.close_code and event=="call":
            job=frame.f_locals["self"]
            if job.handle:
                self.append(job,"ORIGINAL_CLOSE_ENTRY")

def control(pilot,stage):
    """Model-free control: Python parent in exactly one original suspended Job.
    Attempts a harmless child only inside that Job; a child executing is a hard HOLD.
    """
    child_marker=stage/"control-child-ran.txt";parent_marker=stage/"control-parent-result.txt"
    # If the active-process cap allows execution, sentinel is proof (no side effects beyond stage).
    inner="from pathlib import Path; import sys; Path(sys.argv[1]).write_text('ran')"
    parent=("from pathlib import Path; import sys,subprocess,time\n"
            "try:\n"
            " p=subprocess.Popen([sys.executable,'-I','-B','-c',sys.argv[1],sys.argv[2]])\n"
            " # Keep only the parent, not a held child handle, after wait.\n"
            " rc=p.wait(timeout=3); result='CREATE_RETURNED:'+str(rc)\n"
            " del p\n"
            "except OSError: result='CHILD_CREATE_REJECTED'\n"
            "Path(sys.argv[3]).write_text(result); time.sleep(2)\n")
    job=pilot.real.WinJob(CAP);proc=None;assigned=False;rows=[]
    reader=MemberReader(pilot.real)
    try:
        proc=pilot.SuspendedProcess([sys.executable,"-I","-B","-c",parent,inner,str(child_marker),str(parent_marker)],stage,os.environ.copy())
        job.assign(proc.pid);assigned=True
        pilot.assert_guard(job,CAP)
        if job.active()!=1:
            raise ValueError("HOLD_CONTROL_ASSIGNMENT")
        rows.append(reader.snapshot(job));proc.resume()
        deadline=time.monotonic()+8
        while proc.alive() and time.monotonic()<deadline:
            time.sleep(.10)
            if len(rows)<MAX_ROWS:
                rows.append(reader.snapshot(job))
        if proc.alive():
            raise ValueError("HOLD_CONTROL_TIMEOUT")
        rc=proc.wait()
        released=job.active()==0 and job_ids(job)==[]
        result=parent_marker.read_text() if parent_marker.is_file() else "PARENT_NO_RESULT"
        safe=(rc==0 and released and not child_marker.exists() and
              (result=="CHILD_CREATE_REJECTED" or result.startswith("CREATE_RETURNED:")) and
              any(r["owned_pid"]==proc.pid and r["list_stable"] and r["listed_pids"]==[proc.pid] for r in rows))
        return dict(status="CONTROL_PASS" if safe else "HOLD_CONTROL",parent_result=result,
                    child_executed=child_marker.exists(),released=released,rows=rows)
    finally:
        if proc is not None:
            try:
                if proc.alive():
                    if assigned:job.kill(job.handle,1)
                    else:proc.terminate()
                    proc.wait()
            finally:proc.close()
        job.close()

def main():
    sys.path.insert(0,str(probe.ANN))
    import alpha_pilot
    if Path(alpha_pilot.__file__).resolve()!=probe.ANN/"alpha_pilot.py":
        raise RuntimeError("HOLD_ORIGINAL_SOURCE_PATH")
    probe.verify_source()
    if "--control" in sys.argv:
        stage=Path(sys.argv[sys.argv.index("--stage")+1]).resolve(strict=True)
        out=control(alpha_pilot,stage)
        print("G122B_CONTROL "+json.dumps(out,sort_keys=True),flush=True)
        return 0 if out["status"]=="CONTROL_PASS" else 2
    if sys.getprofile() is not None:
        raise RuntimeError("HOLD_EXISTING_PROFILER")
    observer=MembershipObserver(alpha_pilot)
    try:
        sys.setprofile(observer)
        return probe.main()
    finally:
        sys.setprofile(None)
        print("G122B_MEMBERSHIP "+json.dumps(dict(rows=observer.membership,omitted=observer.omitted,
              predicates=observer.rows,predicate_errors=observer.errors,
              diagnostic_only=True),sort_keys=True),flush=True)

if __name__=="__main__":
    raise SystemExit(main())
