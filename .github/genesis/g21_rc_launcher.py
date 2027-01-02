"""Private launcher library. No parent CLI, download, automatic job or deletion."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import sys
import stat
import struct
import subprocess

HERE = Path(__file__).absolute().parent
REPO = HERE.parents[1]
PLAN = REPO/"docs/nexus-x10/PORTABLE-CPU-LOOKUP-PLAN.json"
SOURCE = "44168f9bba9aa784d69560f3fa250e6cc35f7e9d"
MANIFEST = "b682829864b695f628e0ee80753f06a2d72bc67b83524409b1cb759fa486ec53"


def require(ok):
    if not ok:
        raise ValueError("HOLD_RC_LAUNCH")


def read_pin(path, bound):
    first = path.lstat()
    require(first.st_nlink==1 and first.st_ino and not path.is_symlink() and path.is_file()
            and not getattr(first,"st_file_attributes",0)&1024 and 0<first.st_size<=bound)
    def sample(s):
        require(stat.S_ISREG(s.st_mode) and not getattr(s,"st_file_attributes",0)&1024)
        # Compare birth time across Windows views. Keep each ctime stable in its own view.
        stamp = s.st_birthtime_ns if os.name=="nt" else s.st_ctime_ns
        require(type(stamp) is int and (os.name!="nt" or stamp>0))
        return (s.st_dev,s.st_ino,s.st_nlink,s.st_mode,s.st_size,stamp,s.st_mtime_ns),s.st_ctime_ns
    named = sample(first)
    with path.open("rb") as f:
        opened = sample(os.fstat(f.fileno()))
        require(named[0]==opened[0] and sample(path.lstat())==named)
        raw = f.read(bound+1)
        require(sample(os.fstat(f.fileno()))==opened and sample(path.lstat())==named)
    require(sample(path.lstat())==named and len(raw)==first.st_size)
    return raw,hashlib.sha256(raw).hexdigest()


def import_tree(folder):
    # -B suppresses writes only. Reject packages, extension modules, cached
    # bytecode and stdlib shadows before any checkout directory enters sys.path.
    for parent in (*reversed(folder.parents),folder):
        info = parent.lstat()
        require(stat.S_ISDIR(info.st_mode) and not getattr(info,"st_file_attributes",0)&1024)
    for path in folder.iterdir():
        info = path.lstat()
        require(re.fullmatch(r"(test_)?g21_[a-z0-9_]+[.]py",path.name)
                and stat.S_ISREG(info.st_mode) and info.st_nlink==1
                and not getattr(info,"st_file_attributes",0)&1024)


def check_checkout(pin):
    # The separately trusted future caller must already have checked the exact
    # GitHub branch SHA and this bootstrap before invoking it with an independent pin.
    import_tree(HERE)
    raw,actual = read_pin(PLAN,65536)
    require(actual==pin)
    plan = json.loads(raw)
    require(plan["source"]==SOURCE and plan["manifest"]==MANIFEST and
            plan["jobs_authorized"]==0 and plan["retry"] is False
            and plan["sessions"]==2 and plan["max_cancel"]==1 and plan["timeout_minutes"]==30
            and plan["requests"]==["unary","stream","cancel"] and plan["workflow"] is None)
    paths = plan["inputs"]
    require("g21_rc_launcher.py" in paths and len(paths)<=48)
    for name,digest in paths.items():
        require(re.fullmatch(r"g21_[a-z0-9_]+\.py",name)
                and read_pin(HERE/name,1024**2)[1]==digest)
    return paths


def lineage(expected_head, plan_pin):
    """External parent only. Require a reviewed, exact branch checkout and raw Git bytes."""
    require(type(expected_head) is str and re.fullmatch("[0-9a-f]{40}",expected_head))
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(REPO),*args],
                                       timeout=20,stderr=subprocess.DEVNULL).strip().decode("utf8")
    require(git("remote","get-url","origin").removesuffix(".git")=="https://github.com/AcoBenny/BCE-Studio")
    require(git("branch","--show-current")=="the-impossible-dreams-about-me"
            and git("rev-parse","HEAD")==expected_head)
    parent = "d24d51cb733d600d963902844037b94882ad5374"
    git("merge-base","--is-ancestor","20b8f4e5164a3791da614c9b0a9318e1d4087320",parent)
    discovery = "d401b556cfc27c9e157309931746e8d74de8afa1"
    git("merge-base","--is-ancestor",parent,discovery)
    git("merge-base","--is-ancestor",discovery,SOURCE)
    for dependency in ("g21_discovery_delivery.py","g21_discovery_delta.py"):
        key = ":.github/genesis/"+dependency
        require(git("rev-parse","33a8c2cc9f6161c14c7e117cffaccb908d5acfff"+key)==git("rev-parse",expected_head+key))
    git("merge-base","--is-ancestor","f0990089c912fb8ce2538ba99b2512462507fe40",SOURCE)
    for dependency in ("g21_cim_delivery.py","g21_cim_delta.py"):
        key = ":.github/genesis/"+dependency
        require(git("rev-parse","f0990089c912fb8ce2538ba99b2512462507fe40"+key)==git("rev-parse",expected_head+key))
    trial = "c7a12d2de76ff24fc9ba52c77e96c58c3bacda68"
    git("merge-base","--is-ancestor",trial,SOURCE)
    for dependency in ("g21_trial_delivery.py","g21_trial_delta.py"):
        key = ":.github/genesis/"+dependency
        require(git("rev-parse","6c58db07fe734d1191bfdf194c495d2b47345268"+key)==git("rev-parse",expected_head+key))
    recipe = ".github/genesis/g21_lookup_delta.py"
    require(git("rev-parse",SOURCE+":"+recipe)==git("rev-parse",expected_head+":"+recipe))
    git("merge-base","--is-ancestor",SOURCE,expected_head)
    targets = [HERE/name for name in check_checkout(plan_pin)] + [PLAN]
    keys = [path.relative_to(REPO).as_posix() for path in targets]
    rows = git("ls-tree",expected_head,"--",*keys).splitlines()
    require(len(rows)==len(keys))
    actual = {}
    for row in rows:
        meta,name = row.split("\t")
        mode,kind,oid = meta.split()
        require(mode in ("100644","100755") and kind=="blob")
        actual[name] = oid
    for path,name in zip(targets,keys):
        raw,_ = read_pin(path,1024**2)
        require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==actual[name])
    require(git("rev-parse","HEAD")==expected_head)
    return len(keys)


def bootstrap(bundle,model,pin,*,child=False):
    require(os.name=="nt" and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
            and sys.version_info[:2]==(3,12) and struct.calcsize("P")==8)
    if child:
        runtime = bundle/"runtime"
        require(sys.version_info[:3]==(3,12,10) and Path(sys.executable).absolute()==runtime/"python.exe"
                and all(Path(item).is_relative_to(runtime) for item in sys.path))
    else:
        require(not Path(sys.executable).absolute().is_relative_to(bundle))
    paths = check_checkout(pin)
    sys.path.insert(0,str(HERE))
    import g21_lookup_delivery as delivery
    import g21_rc_protocol as protocol
    import g21_rc_session
    import g21_rc_owner
    import g21_setup_observer
    import g21_rc_custody
    # Some historical helpers insert their own source directory.
    sys.path[:] = [item for item in sys.path if Path(item) != HERE]
    load_package(bundle,paths,delivery)
    import portable_manifest as pm
    pm.safe_chain(model)
    require(model.name==protocol.q.cleanup.MODEL and model.is_file()
            and not model.is_relative_to(bundle) and not bundle.is_relative_to(REPO)
            and not model.is_relative_to(REPO))
    _,mid = delivery.read_checked(model,144811072,protocol.probe.MODEL_SHA)
    require(mid[2]==144811072)
    return delivery.identity(bundle.lstat(),True)[:2],mid


def load_package(bundle,paths,delivery):
    require(delivery.verify(bundle)["manifest_sha256"]==MANIFEST)
    # No package import before the independent byte and tree check.
    lib = bundle/delivery.delta.D
    sys.path.insert(0,str(lib))
    import portable_service as service
    for name in ("portable_manifest","portable_acl","portable_service","resource_harness_endpoint",
                 "harness_endpoint",*delivery.old.PINS,"g21_rc_model"):
        module = importlib.import_module(name)
        require(Path(module.__file__).absolute()==lib/(name+".py"))
    for name,module in tuple(sys.modules.items()):
        if name.startswith("g21_"):
            actual = Path(module.__file__).absolute()
            require((actual.parent==lib and name in (*delivery.old.PINS,"g21_rc_model")) or
                    (actual.parent==HERE and actual.name in paths and name not in delivery.old.PINS))
    service.e.verify_sources()
    import portable_manifest as pm
    require(pm.verify(bundle)["source"]==SOURCE)


def stage(archive, supply, independent_pin, *, expected_head, job_start, timeout_minutes):
    """Private library only. External authority, trusted clock and bounded byte source required."""
    require(os.name=="nt" and sys.flags.isolated and sys.flags.no_site
            and sys.flags.dont_write_bytecode and sys.version_info[:2]==(3,12)
            and struct.calcsize("P")==8)
    lineage(expected_head,independent_pin)
    sys.path.insert(0,str(HERE))
    try:
        from g21_rc_custody import Budget, Custody
        return Custody.stage(REPO,expected_head,independent_pin,archive,supply,
                             Budget(job_start,timeout_minutes))
    finally:
        sys.path[:] = [item for item in sys.path if Path(item)!=HERE]


def qualify(case, independent_pin, *, expected_head):
    """Only accept the private objects created in this process. No caller-supplied paths."""
    try:
        lineage(expected_head,independent_pin)
        from g21_rc_custody import Custody, MODEL
        require(type(case) is Custody and case.repo==REPO)
        bundle,model = case.root/"bundle",case.root/MODEL
        identity = case.check()
        case.transition("STAGED","FIRST",identity,bundle,model,expected_head,independent_pin)
        require(bootstrap(bundle,model,independent_pin)==identity)
    except Exception:
        return dict(first_unconfirmed="bootstrap",authority=False,qualification="HOLD"),None
    from g21_rc_session import Trial
    trial = Trial()
    trial.budget = case.budget
    trial.objects = case.objects
    try:
        for second in (False,True):
            if second:
                trial.stage = "restart_identity"
                lineage(expected_head,independent_pin)
                case.transition("FIRST","SECOND",identity,bundle,model,expected_head,independent_pin)
                require(bootstrap(bundle,model,independent_pin)==identity)
            trial.session(bundle,model,second,Path(__file__).absolute(),independent_pin)
        trial.stage = "pre_disposal"
        lineage(expected_head,independent_pin)
        require(bootstrap(bundle,model,independent_pin)==identity)
        require(trial.sequence.progress==list(trial.sequence_steps[:-1]) and trial.sequence.failure is None)
        case.transition("SECOND","EXIT_VERIFIED",identity,bundle,model,expected_head,independent_pin)
        case.retained = trial.sequence.last
        trial.stage = "disposed"
    except Exception:
        return trial.projection(),None
    consumed = False
    def after_disposal(receipt):
        nonlocal consumed
        require(not consumed)
        consumed = True
        from g21_rc_recovery import offline
        from g21_1r_cleanup_observer import presence
        from portable_manifest import safe_chain
        lineage(expected_head,independent_pin)
        case.confirm(receipt)
        require(all(presence(path,safe_chain)=="ABSENT" for path in (bundle,model)))
        require(offline(expected_seal=trial.sequence.last[2])["state"]=="REVALIDATE_ON_RESTART")
        trial.sequence.advance("disposed",attestation=dict(package_absent=True,
                               temporary_model_absent=True,foreign_data_removed=False))
        trial.stage = "NONE"
        return trial.projection()
    return trial.projection(),after_disposal


def owner():
    require(len(sys.argv)==3 and sys.argv[1]=="owner" and os.name=="nt" and not sys.stdin.isatty())
    raw = sys.stdin.buffer.readline(8193)
    require(len(raw)<=8192 and raw.endswith(b"\n"))
    nonce,bundle,model,second,seal = json.loads(raw.decode("ascii"))
    require(re.fullmatch("[a-f0-9]{64}",nonce) and type(second) is bool)
    bundle,model = Path(bundle),Path(model)
    identity = bootstrap(bundle,model,sys.argv[2],child=True)
    from g21_rc_custody import verify_child
    verify_child(bundle,model,identity,nonce,second,seal)
    import g21_rc_protocol as protocol
    import g21_rc_owner
    return g21_rc_owner.run(bundle,model,second,protocol.Emitter(sys.stdout.buffer,nonce))


if __name__=="__main__":
    try:
        raise SystemExit(owner())
    except Exception:
        raise SystemExit(2)
