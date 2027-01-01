"""Private qualification objects. No downloader, removal operation or release authority."""
import ast
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sys
import time
from types import ModuleType
import uuid

import g21_discovery_delivery as delivery
from g21_rc_protocol import need, probe, q

MODEL = q.cleanup.MODEL
SIZE = 144811072
ORIGIN = ("https://huggingface.co/lmstudio-community/SmolLM2-135M-Instruct-GGUF/"
          "resolve/91e94c6d3178482531fc34c5532744446f584317/"+MODEL)
BRANCH = "refs/heads/the-impossible-dreams-about-me"
ROOT = "."
BUNDLE = "bundle"


class Budget:
    """Trusted outer job start on the same monotonic clock. Never extend the outer limit."""
    def __init__(self, start, timeout_minutes):
        need(type(start) in (float,int) and 0 <= start <= time.monotonic()
             and type(timeout_minutes) is int and 0 < timeout_minutes <= 30)
        self.end = start + timeout_minutes*60

    def check(self, reserve=0):
        need(self.end-time.monotonic()>reserve)


def job(env, head, repo):
    need(env["GITHUB_ACTIONS"]=="true" and env["GITHUB_REPOSITORY"]=="AcoBenny/BCE-Studio"
         and env["GITHUB_REF"]==BRANCH and env["GITHUB_SHA"]==head
         and env["RUNNER_ENVIRONMENT"]=="github-hosted" and env["RUNNER_OS"]=="Windows"
         and env["RUNNER_ARCH"]=="X64" and env["GITHUB_RUN_ATTEMPT"]=="1"
         and Path(env["GITHUB_WORKSPACE"])==repo and re.fullmatch("[1-9][0-9]{0,19}",env["GITHUB_RUN_ID"]))
    return env["GITHUB_RUN_ID"],env["GITHUB_JOB"],head


def primitives(files):
    """Use only the original ACL and Known Folder primitives from the verified byte map.
    No unverified directory on sys.path, no product imports before external verification.
    """
    base = delivery.delta.D
    for name in ("portable_manifest","portable_acl","g21_portable_scope"):
        key = base+name+".py"
        expected = (delivery.old.PINS if name.startswith("g21_") else q.cleanup.observer.PINS)[name]
        need(hashlib.sha256(files[key]).hexdigest()==expected)
    manifest = ModuleType("portable_manifest")
    acl = ModuleType("portable_acl")
    need("portable_manifest" not in sys.modules and "portable_acl" not in sys.modules)
    exec(compile(files[base+"portable_manifest.py"],"portable_manifest.py","exec"),vars(manifest))
    sys.modules["portable_manifest"] = manifest
    try:
        exec(compile(files[base+"portable_acl.py"],"portable_acl.py","exec"),vars(acl))
    finally:
        del sys.modules["portable_manifest"]
    tree = ast.parse(files[base+"g21_portable_scope.py"])
    known, = [f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=="known_folder"]
    ns = dict(C=ctypes,W=wintypes,uuid=uuid,os=os,Path=Path,need=manifest.need,safe_chain=manifest.safe_chain)
    exec(compile(ast.Module([known],[]),"g21_portable_scope.py","exec"),ns)
    return acl.WindowsACL(),ns["known_folder"]()


def children(folder, allowed):
    with os.scandir(folder) as entries:
        found = set()
        for item in entries:
            need(item.name in allowed and item.name not in found)
            found.add(item.name)
        need(found==allowed)


def directory(path):
    return delivery.identity(path.lstat(),True)[:2]


def absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return
    raise ValueError("HOLD_PRESENT")


def materialize(root, payload):
    """Record each newly created object, including the open file identity."""
    path = root/BUNDLE
    path.mkdir()
    entries = {BUNDLE:directory(path)}
    for name,data in payload.items():
        dest = path/name
        need(dest.is_relative_to(path) and ".." not in dest.parts)
        for folder in reversed(dest.parents):
            if folder.is_relative_to(path):
                key = folder.relative_to(root).as_posix()
                if key not in entries:
                    folder.mkdir()
                    entries[key] = directory(folder)
                need(entries[key]==directory(folder))
        with dest.open("xb") as f:
            before = delivery.identity(os.fstat(f.fileno()))
            need(before[2]==0 and f.write(data)==len(data))
            f.flush()
            need(delivery.identity(os.fstat(f.fileno()))[:3]==(*before[:2],len(data)))
        row = delivery.identity(dest.lstat())
        need(row[:3]==(*before[:2],len(data)))
        entries[dest.relative_to(root).as_posix()] = row
    return entries


def stream_bytes(source, target, budget):
    """Caller owns the single separately authorized, time-bounded input stream."""
    start = time.monotonic()
    size = 0
    digest = hashlib.sha256()
    while True:
        budget.check(150)
        data = source.read(min(1024**2,SIZE-size+1))
        need(time.monotonic()-start<=240 and type(data) is bytes)
        if not data:
            break
        size += len(data)
        need(size<=SIZE and target.write(data)==len(data))
        digest.update(data)
    need(size==SIZE and digest.hexdigest()==probe.MODEL_SHA)


def enroll_model(acl, path, supply, budget):
    import msvcrt
    absent(path)
    acl.verify(path.parent,True)
    sd,attrs = acl.attributes(False)
    try:
        need(sd)
        h = acl.create(str(path),0xc0000000,0,ctypes.byref(attrs),1,0x80,None)
        need(h not in (0,None,ctypes.c_void_p(-1).value))
    finally:
        acl.free(sd)
    try:
        fd = msvcrt.open_osfhandle(h,os.O_BINARY|os.O_RDWR)
    except BaseException:
        acl.close(h)
        raise
    with os.fdopen(fd,"w+b") as f:
        before = delivery.identity(os.fstat(fd))
        need(before[2]==0)
        with supply(ORIGIN) as stream:
            stream_bytes(stream,f,budget)
        f.flush()
        os.fsync(fd)
        need(delivery.identity(os.fstat(fd))[:3]==(*before[:2],SIZE))
    acl.verify(path,False)
    _,row = delivery.read_checked(path,SIZE,probe.MODEL_SHA)
    need(row[:3]==(*before[:2],SIZE))
    return row


def inventory(root, mid):
    bundle = root/BUNDLE
    initial = directory(bundle)
    raw,manifest = delivery.read_checked(bundle/"manifest.json",4*1024**2,delivery.MANIFEST,retain=True)
    files = json.loads(raw)["files"]
    observed = delivery.inventory(bundle,files)
    need(observed["manifest.json"]==manifest and initial==directory(bundle))
    actual = {ROOT:directory(root),MODEL:mid,BUNDLE:directory(bundle)}
    for key,row in observed.items():
        name = BUNDLE+"/"+key
        actual[name] = row if key in files or key=="manifest.json" else row[:2]
    return actual


def seal(objects,nonce,second):
    return hashlib.sha256(probe.canonical([nonce,second,objects])).hexdigest()


def verify_child(bundle,model,identity,nonce,second,expected):
    from g21_portable_scope import known_folder, Native
    root = bundle.parent
    need(root.parent==known_folder() and re.fullmatch("BCE-Genesis-Harness-[0-9a-f]{32}",root.name)
         and bundle==root/BUNDLE and model==root/MODEL)
    acl = Native()
    acl.verify(root,True)
    children(root,{MODEL,BUNDLE})
    acl.verify(model,False)
    need(identity==(directory(bundle),delivery.identity(model.lstat())))
    need(seal(inventory(root,identity[1]),nonce,second)==expected)


def verify_operations(receipt, challenge, objects):
    """Consume only bounded private operation evidence, never a path for a deletion."""
    need(type(receipt) is dict and set(receipt)=={"challenge","operations","no_other_operations"}
         and receipt["no_other_operations"] is True
         and receipt["challenge"]==challenge)
    ops = receipt["operations"]
    need(type(ops) is list and len(ops)==len(objects)<=4096)
    keys = sorted(objects,key=lambda name:(-len(Path(name).parts),name))
    for op,key in zip(ops,keys):
        row = objects[key]
        kind = "EMPTY_DIR" if len(row)==2 else "FILE"
        need(type(op) is tuple and len(op)==4 and op[0]==key and op[1]==kind
             and type(op[2]) is tuple and all(type(n) is int for n in op[2])
             and op[2]==row and op[3]=="REMOVED_AND_ABSENT")


class Custody:
    """Only create via stage. Private, in-process, single use. No adoption constructor."""
    def __init__(self):
        raise TypeError("HOLD_NO_ADOPTION")

    @classmethod
    def stage(cls, repo, head, pin, archive, supply, budget):
        need(os.name=="nt")
        binding = job(os.environ,head,repo)
        budget.check(600)
        payload = delivery.prepare(archive)
        acl, parent = primitives(payload)
        need(not parent.is_relative_to(repo) and not repo.is_relative_to(parent))
        absent(parent/"BCE-Genesis-PortableCPU")
        need(shutil.disk_usage(parent).free>SIZE+sum(map(len,payload.values()))+64*1024**2)
        root = acl.new_root(parent)
        need(root.parent==parent and re.fullmatch("BCE-Genesis-Harness-[0-9a-f]{32}",root.name))
        children(root,set())
        instance = object.__new__(cls)
        instance.root,instance.acl,instance.budget = root,acl,budget
        instance.parents = delivery.old.parents(root)
        instance.repo,instance.binding,instance.pin = repo,binding,pin
        instance.state = "STAGED"
        rows = {ROOT:directory(root)}
        rows.update(materialize(root,payload))
        need(delivery.verify(root/BUNDLE)["manifest_sha256"]==delivery.MANIFEST)
        children(root,{BUNDLE})
        need(directory(root)==rows[ROOT] and delivery.old.parents(root)==instance.parents)
        budget.check(900)
        rows[MODEL] = enroll_model(acl,root/MODEL,supply,budget)
        instance.objects = rows
        instance.check()
        return instance

    def check(self):
        self.budget.check()
        need(job(os.environ,self.binding[-1],self.repo)==self.binding)
        root = self.root
        need(delivery.old.parents(root)==self.parents and directory(root)==self.objects[ROOT])
        self.acl.verify(root,True)
        children(root,{MODEL,BUNDLE})
        self.acl.verify(root/MODEL,False)
        _,mid = delivery.read_checked(root/MODEL,SIZE,probe.MODEL_SHA)
        need(directory(root/BUNDLE)==self.objects[BUNDLE])
        actual = inventory(root,mid)
        need(actual==self.objects and len(set(v[:2] for v in actual.values()))==len(actual))
        return actual[BUNDLE],mid

    def transition(self, expected, target, identity, bundle, model, head, pin):
        need(self.state==expected)
        self.state = "HOLD"
        need(head==self.binding[-1] and pin==self.pin and bundle==self.root/BUNDLE
             and model==self.root/MODEL and self.check()==identity)
        self.state = target

    def evidence_request(self):
        # The trusted parent obtains this private challenge immediately before
        # any separately approved external operation, never from public input.
        need(self.state=="EXIT_VERIFIED")
        self.state = "HOLD"
        self.check()
        need(delivery.verify(self.root/BUNDLE)["manifest_sha256"]==delivery.MANIFEST)
        from g21_rc_recovery import offline
        need(offline(expected_seal=self.retained[2])["state"]=="REVALIDATE_ON_RESTART")
        self.state = "AWAIT_EVIDENCE"
        self.challenge = secrets.token_hex(32)
        return self.challenge,dict(self.objects)

    def confirm(self, receipt):
        need(self.state=="AWAIT_EVIDENCE")
        self.state = "HOLD"
        self.budget.check()
        need(job(os.environ,self.binding[-1],self.repo)==self.binding)
        verify_operations(receipt,self.challenge,self.objects)
        need(delivery.old.parents(self.root)==self.parents)
        absent(self.root)
        self.state = "OBSERVED"
