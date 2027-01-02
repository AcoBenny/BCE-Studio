"""External Windows operator, dormant until a separately reviewed job calls run.
Load these bytes by independent digest under trusted x64 Python 3.12 -I -B -S.
No CLI, arbitrary model path, recursive deletion, archive writing or release authority.
"""
from contextlib import contextmanager, ExitStack
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import time

PLAN = "3235a459ec95f09097cca6febd05889f27de552d1d3ec01906c8e4763b89dfc2"
TRUST = "a4597521ea5c49b27106b6f78f08c6dcec21cf3e442046dbf162291cc5403c56"
WORKFLOW = "AcoBenny/BCE-Studio/.github/workflows/genesis-portable-cpu.yml@refs/heads/the-impossible-dreams-about-me"
HERE = Path(__file__).absolute().parent


def need(ok):
    if not ok:
        raise ValueError("HOLD_OPERATOR")


def verified(head, operator_pin):
    path = HERE/"g21_rc_trust.py"
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==TRUST)
    namespace = dict(__file__=str(path), __name__="trusted_entry")
    exec(compile(raw,str(path),"exec"),namespace)
    launcher = namespace["verified_launcher"](head,PLAN)
    current = HERE/"g21_rc_operator.py"
    need(Path(__file__).absolute()==current)
    checked = namespace["source"](current,operator_pin)
    blob = subprocess.check_output(["git","--no-replace-objects","-C",str(launcher.REPO),
                                    "show",head+":.github/genesis/g21_rc_operator.py"],
                                   timeout=20,stderr=subprocess.DEVNULL)
    need(blob==checked)
    return launcher


def source_once():
    used = False

    @contextmanager
    def supply(origin):
        nonlocal used
        from g21_rc_custody import ORIGIN, SIZE
        need(not used and origin==ORIGIN)
        used = True
        # The stream is consumed directly by enroll_model on its CREATE_NEW handle.
        system = Path(os.environ["SystemRoot"])
        need(system.is_absolute() and len(system.drive)==2 and ".." not in system.parts)
        command = [str(system/"System32/curl.exe"),"--disable","--fail","--silent",
                   "--proto","=https","--proto-redir","=https","--location","--max-redirs","5",
                   "--retry","0","--connect-timeout","20","--max-time","240",
                   "--max-filesize",str(SIZE),"--output","-","--url",ORIGIN]
        start = time.monotonic()
        with subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL,close_fds=True,
                              env={"SystemRoot":str(system),"WINDIR":str(system)}) as transfer:
            try:
                yield transfer.stdout
            finally:
                transfer.stdout.close()
            need(transfer.wait(timeout=max(0,240-(time.monotonic()-start)))==0)
            need(time.monotonic()-start<=240)
    return supply


def removal_order(objects, model):
    """The staged map must describe one closed tree, with the root removed last."""
    need(3<len(objects)<=4096 and len({v[:2] for v in objects.values()})==len(objects))
    for name,row in objects.items():
        p = Path(name)
        need(p.as_posix()==name and not p.anchor and ".." not in p.parts
             and not any(":" in part or "\\" in part or part.endswith((" ",".")) for part in p.parts))
        need(len(row) in (2,5) and all(type(n) is int for n in row) and row[1])
        if name!=".":
            need((name==model or p.parts[0]=="bundle") and len(objects[p.parent.as_posix()])==2)
    need(len(objects["bundle"])==2 and len(objects[model])==len(objects["bundle/manifest.json"])==5)
    return sorted(objects,key=lambda name:(-len(Path(name).parts),name))


def single_stream(data, size):
    # FILE_STREAM_INFO. Reject alternate streams and chained entries.
    name = "::$DATA".encode("utf-16-le")
    offset,length,logical = struct.unpack_from("<IIq",data)
    need(offset==0 and length==len(name) and logical==size and data[24:24+length]==name)


class Held:
    """Hold against replacement, validate the actual handle and delete only that handle."""
    def __init__(self, case, path, row, stack):
        from g21_rc_custody import directory, delivery
        self.acl,self.path,self.row = case.acl,path,row
        self.folder = len(row)==2
        self.identity = directory if self.folder else lambda p: delivery.identity(p.lstat())
        need(self.identity(path)==row)
        # DELETE + read attributes, file data for hashing. Never follow reparse points.
        flags = 0x00200000 | (0x02000000 if self.folder else 0)
        self.h = self.acl.create(str(path),0x10080 if self.folder else 0x10081,
                                 3 if self.folder else 1,None,3,flags,None)
        need(self.h not in (0,None,C.c_void_p(-1).value))
        stack.callback(self.close)
        self.verify()

    def verify(self):
        info = self.acl.k.GetFileInformationByHandleEx
        info.argtypes = [W.HANDLE,C.c_int,C.c_void_p,W.DWORD]
        info.restype = W.BOOL
        attrs = (W.DWORD*2)()
        fid = C.create_string_buffer(24)
        need(info(self.h,9,attrs,8) and not attrs[0]&1024 and bool(attrs[0]&16)==self.folder)
        need(info(self.h,18,fid,24) and int.from_bytes(fid.raw[8:],"little")==self.row[1]
             and self.identity(self.path)==self.row)
        streams = C.create_string_buffer(4096)
        if info(self.h,7,streams,len(streams)):
            need(not self.folder)
            single_stream(streams.raw,self.row[2])
        else:
            need(self.folder and C.get_last_error()==38)  # ERROR_HANDLE_EOF, no streams

    def verify_bytes(self, expected):
        read = self.acl.k.ReadFile
        read.argtypes = [W.HANDLE,C.c_void_p,W.DWORD,C.POINTER(W.DWORD),C.c_void_p]
        read.restype = W.BOOL
        data = C.create_string_buffer(1024**2)
        n = W.DWORD()
        digest = hashlib.sha256()
        size = 0
        while True:
            need(read(self.h,data,len(data),C.byref(n),None))
            if not n.value:
                break
            size += n.value
            need(size<=self.row[2])
            digest.update(data[:n.value])
        need(size==self.row[2] and digest.hexdigest()==expected)
        self.verify()

    def close(self):
        if self.h is not None:
            h,self.h = self.h,None
            need(self.acl.close(h))

    def dispose(self):
        from g21_rc_custody import absent, children
        self.verify()
        if self.folder:
            children(self.path,set())
        disposition = self.acl.k.SetFileInformationByHandle
        disposition.argtypes = [W.HANDLE,C.c_int,C.c_void_p,W.DWORD]
        disposition.restype = W.BOOL
        flag = W.BOOL(1)
        need(disposition(self.h,4,C.byref(flag),C.sizeof(flag)))
        self.close()
        absent(self.path)


def dispose_staged(case):
    from g21_rc_custody import Custody, MODEL, children, delivery, job, probe
    from g21_portable_scope import known_folder
    from g21_rc_recovery import offline
    need(os.name=="nt" and type(case) is Custody and case.state=="EXIT_VERIFIED"
         and case.binding==job(os.environ,case.binding[-1],case.repo) and case.pin==PLAN)
    root = case.root
    need(root.parent==known_folder() and re.fullmatch("BCE-Genesis-Harness-[0-9a-f]{32}",root.name))
    case.budget.check(90)
    challenge,objects = case.evidence_request()
    order = removal_order(objects,MODEL)
    raw,_ = delivery.read_checked(root/"bundle/manifest.json",4*1024**2,delivery.MANIFEST,retain=True)
    hashes = {"bundle/"+k:v["sha256"] for k,v in json.loads(raw)["files"].items()}
    hashes.update({MODEL:probe.MODEL_SHA,"bundle/manifest.json":delivery.MANIFEST})
    need(set(hashes)=={k for k,v in objects.items() if len(v)==5})
    expected = {k:set() for k,v in objects.items() if len(v)==2}
    for key in order[:-1]:
        expected[Path(key).parent.as_posix()].add(Path(key).name)
    operations = []
    with ExitStack() as stack:
        # Pin every object and rehash all files before the first disposition.
        handles = {}
        for key in reversed(order):
            case.budget.check(30)
            h = handles[key] = Held(case,root/key,objects[key],stack)
            if not h.folder:
                h.verify_bytes(hashes[key])
        for key,names in expected.items():
            children(root/key,names)
        need(delivery.old.parents(root)==case.parents and case.objects==objects)
        case.acl.verify(root,True)
        case.acl.verify(root/MODEL,False)
        need(offline(expected_seal=case.retained[2])["state"]=="REVALIDATE_ON_RESTART")
        for key in order:
            case.budget.check(10)
            h = handles[key]
            h.dispose()
            operations.append((key,"EMPTY_DIR" if h.folder else "FILE",objects[key],"REMOVED_AND_ABSENT"))
    return dict(challenge=challenge,operations=operations,no_other_operations=True)


def ready(row):
    from g21_rc_session import Trial
    need(row["first_unconfirmed"]=="disposed" and row["authority"] is False
         and row["qualification"]=="HOLD" and row["scope"]=="STRUCTURAL_ONLY"
         and row["native"]=="ORDER_MATCH" and row["effect"]=="HOLD_UNKNOWN_EFFECT"
         and row["real_dispatches"] is None and row["release"]=="OWNED_JOB_EXIT"
         and row["startup"] is None and row["race"]=="NOT_OBSERVED")
    need(row["checks"]=={k:("NOT_OBSERVED" if k=="disposed" else "MATCH")
                        for k in Trial.sequence_steps})
    need(len(row["owners"])==len(row["diagnostic"])==2)
    from g21_portable_qualification import admission, storage_report
    need(row["storage"]==[storage_report(20,False,item["command"]) for item in row["diagnostic"]]
         and row["diagnostic"][0]==row["diagnostic"][1])
    for exit_row,setup in zip(row["owners"],row["diagnostic"]):
        need(set(exit_row)=={"shutdown","exit_zero","cleanup_18","absent"}
             and all(v is True for v in exit_row.values()) and admission(setup) in ("SSD_SAME_VOLUME","TRIAL_CIM0_SAME_VOLUME"))


def run(head, operator_pin, job_start):
    """Only for a future approved caller. Time is the host monotonic job start in seconds."""
    stage = "authority"
    result = dict(qualification="HOLD",authority=False)
    try:
        need(os.name=="nt" and os.environ["GITHUB_WORKFLOW_REF"]==WORKFLOW
             and os.environ["GITHUB_WORKFLOW_SHA"]==head and os.environ["GITHUB_EVENT_NAME"]=="push"
             and os.environ["GITHUB_RUN_ATTEMPT"]=="1")
        stage = "trust"
        launcher = verified(head,operator_pin)
        # Read-only original release input, outside the package and model custody tree.
        archive = Path(os.environ["RUNNER_TEMP"])/"BCE-Genesis-G16.9R-Windows-x64.zip"
        need(archive.is_absolute() and not archive.is_relative_to(launcher.REPO))
        stage = "stage"
        case = launcher.stage(archive,source_once(),PLAN,expected_head=head,
                              job_start=job_start,timeout_minutes=30)
        stage = "qualification"
        result,after = launcher.qualify(case,PLAN,expected_head=head)
        if after is None:
            return dict(result,disposal="WITHHELD")
        stage = "exit_evidence"
        ready(result)
        need(verified_after(launcher,head,operator_pin))
        stage = "disposal"
        receipt = dispose_staged(case)
        stage = "retention"
        final = after(receipt)
        need(final["checks"]["disposed"]=="MATCH" and final["first_unconfirmed"]=="NONE")
        return dict(final,disposal="MATCH")
    except Exception:
        return dict(result,first_unconfirmed=stage,disposal="UNCONFIRMED" if stage in
                    ("disposal","retention") else "WITHHELD",qualification="HOLD",authority=False)


def verified_after(launcher,head,operator_pin):
    return (launcher.lineage(head,PLAN)==36 and
            launcher.read_pin(HERE/"g21_rc_operator.py",1024**2)[1]==operator_pin)
