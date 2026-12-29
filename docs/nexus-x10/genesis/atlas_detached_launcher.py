"""G12.2b restricted launcher correction.
Only the original CREATE_NO_WINDOW flag is exchanged for DETACHED_PROCESS.
Original file, launch-before-resume Job guard, handle inheritance and backend remain unchanged.
The substitution is scoped to this disposable, single-threaded diagnostic process.
"""
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import textwrap
import time
import atlas_real_probe as probe
import atlas_job_membership as membership

BEFORE="0x4|0x08000000|0x00000400"
AFTER="0x4|0x00000008|0x00000400"

def only_flag_changed(original,candidate):
    original=textwrap.dedent(original).strip()
    candidate=textwrap.dedent(candidate).strip()
    return original.count(BEFORE)==1 and candidate==original.replace(BEFORE,AFTER,1)

def detached_class(base):
    if base.__name__!="SuspendedProcess":
        raise ValueError("HOLD_ORIGINAL_LAUNCHER")
    class DetachedSuspendedProcess(base):
        def __init__(self, cmd, folder, env, log=None):
            import _winapi
            import msvcrt
            self.api=_winapi
            self.process=self.thread=None
            self.pid=None
            with open(os.devnull,"rb") as fin, open(log or os.devnull,"xb" if log else "wb") as fout:
                ih,oh=msvcrt.get_osfhandle(fin.fileno()),msvcrt.get_osfhandle(fout.fileno())
                startup=subprocess.STARTUPINFO()
                startup.dwFlags |= subprocess.STARTF_USESTDHANDLES
                startup.hStdInput, startup.hStdOutput, startup.hStdError=ih,oh,oh
                startup.lpAttributeList={"handle_list":[ih,oh]}
                os.set_handle_inheritable(ih,True)
                try:
                    os.set_handle_inheritable(oh,True)
                    try:
                        self.process,self.thread,self.pid,_=_winapi.CreateProcess(
                            str(cmd[0]),subprocess.list2cmdline(cmd),None,None,True,
                            0x4|0x00000008|0x00000400,env,str(folder),startup)
                    finally:
                        os.set_handle_inheritable(oh,False)
                finally:
                    os.set_handle_inheritable(ih,False)

    if not only_flag_changed(inspect.getsource(base.__init__),inspect.getsource(DetachedSuspendedProcess.__init__)):
        raise ValueError("HOLD_LAUNCHER_DRIFT")
    return DetachedSuspendedProcess

def single_live_row(row):
    pid=row.get("owned_pid")
    return (row.get("status")=="NATIVE_LIST_OBSERVED" and type(pid) is int
            and row.get("list_stable") is True
            and row.get("active_before")==row.get("active_after")==1
            and row.get("listed_pids")==row.get("listed_after")==[pid]
            and len(row.get("members",[]))==1
            and row["members"][0].get("pid")==pid
            and row["members"][0].get("owned_pid") is True
            and row["members"][0].get("status")=="HANDLE_VERIFIED"
            and row["members"][0].get("state")=="LIVE")

def empty_row(row):
    return (row.get("status")=="NATIVE_LIST_OBSERVED" and row.get("list_stable") is True
            and row.get("active_before")==row.get("active_after")==0
            and row.get("listed_pids")==row.get("listed_after")==[] and row.get("members")==[])

def inert_control(pilot,stage):
    job=pilot.real.WinJob(membership.CAP);proc=None;assigned=False;rows=[]
    reader=membership.MemberReader(pilot.real)
    try:
        proc=pilot.SuspendedProcess([sys.executable,"-I","-B","-c","import time; time.sleep(2)"],stage,os.environ.copy())
        job.assign(proc.pid);assigned=True
        pilot.assert_guard(job,membership.CAP)
        rows.append(reader.snapshot(job));proc.resume()
        deadline=time.monotonic()+6
        while proc.alive() and time.monotonic()<deadline:
            time.sleep(.10)
            rows.append(reader.snapshot(job))
        if proc.alive():raise ValueError("HOLD_CONTROL_TIMEOUT")
        rc=proc.wait()
        final=reader.snapshot(job)
        safe=(rc==0 and len(rows)>=2 and single_live_row(rows[0])
              and all(single_live_row(r) or empty_row(r) for r in rows) and empty_row(final))
        return dict(status="DETACHED_INERT_PASS" if safe else "HOLD_DETACHED_INERT",
                    rows=rows,final=final)
    finally:
        if proc is not None:
            try:
                if proc.alive():
                    if assigned:job.kill(job.handle,1)
                    else:proc.terminate()
                    proc.wait()
            finally:proc.close()
        job.close()

def accepted_membership(observer):
    rows=observer.membership
    samples=[r for r in rows if r.get("event")=="ORIGINAL_SAMPLE_RETURN"]
    close=[r for r in rows if r.get("event")=="ORIGINAL_CLOSE_ENTRY"]
    gates=[r for r in observer.rows if r["event"]=="ORIGINAL_REMAINING_FIT_ENTRY"]
    return (not observer.omitted and not observer.errors and not observer.dropped
            and bool(samples) and all(single_live_row(r) for r in samples)
            and bool(close) and all(empty_row(r) for r in close)
            and bool(gates) and all(all(g[k] for k in ("active_one","exact_cap","private_in_cap","peak_in_cap")) for g in gates))

def main():
    sys.path.insert(0,str(probe.ANN))
    import alpha_pilot as pilot
    if Path(pilot.__file__).resolve()!=probe.ANN/"alpha_pilot.py":raise ValueError("HOLD_ORIGINAL_SOURCE_PATH")
    probe.verify_source()
    base=pilot.SuspendedProcess
    corrected=detached_class(base)
    if sys.getprofile() is not None:raise ValueError("HOLD_EXISTING_PROFILER")
    # Exclusive one-shot process; only the launcher class is replaced, original gates untouched.
    pilot.SuspendedProcess=corrected
    try:
        if "--control" in sys.argv:
            stage=Path(sys.argv[sys.argv.index("--stage")+1]).resolve(strict=True)
            inert=inert_control(pilot,stage)
            print("G122B_DETACHED_INERT "+json.dumps(inert,sort_keys=True),flush=True)
            if inert["status"]!="DETACHED_INERT_PASS":return 2
            adversarial=membership.control(pilot,stage)
            print("G122B_DETACHED_ADVERSARIAL "+json.dumps(adversarial,sort_keys=True),flush=True)
            return 0 if adversarial["status"]=="CONTROL_PASS" else 2
        observer=membership.MembershipObserver(pilot)
        try:
            sys.setprofile(observer)
            rc=probe.main()
        finally:
            sys.setprofile(None)
            print("G122B_DETACHED_TRACE "+json.dumps(dict(rows=observer.membership,predicates=observer.rows,
                  errors=observer.errors,omitted=observer.omitted,predicate_dropped=observer.dropped,
                  diagnostic_only=True),sort_keys=True),flush=True)
        passed=rc==0 and accepted_membership(observer)
        print("G122B_DETACHED_RESULT "+("PASS" if passed else "HOLD"),flush=True)
        return 0 if passed else 2
    finally:
        pilot.SuspendedProcess=base

if __name__=="__main__":raise SystemExit(main())
