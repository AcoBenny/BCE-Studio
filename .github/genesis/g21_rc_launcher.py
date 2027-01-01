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
PLAN = REPO/"docs/nexus-x10/PORTABLE-CPU-REVIEW-PLAN.json"
SOURCE = "d24d51cb733d600d963902844037b94882ad5374"
MANIFEST = "d906c95e101053057e434f90205adad44d617145b86c69970954553af4fc4743"


def require(ok):
    if not ok:
        raise ValueError("HOLD_RC_LAUNCH")


def read_pin(path, bound):
    first = path.lstat()
    require(first.st_nlink==1 and first.st_ino and not path.is_symlink() and path.is_file()
            and not getattr(first,"st_file_attributes",0)&1024 and 0<first.st_size<=bound)
    def key(s):
        return s.st_dev,s.st_ino,s.st_nlink,s.st_mode,s.st_size,s.st_ctime_ns,s.st_mtime_ns
    with path.open("rb") as f:
        require(key(first)==key(os.fstat(f.fileno())))
        raw = f.read(bound+1)
        require(key(first)==key(os.fstat(f.fileno()))==key(path.lstat()) and len(raw)==first.st_size)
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
    import g21_rc_delivery as delivery
    import g21_rc_protocol as protocol
    import g21_rc_session
    import g21_rc_owner
    import g21_setup_observer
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


def qualify(bundle,model,independent_pin,*,expected_head):
    """For a separately authorized Windows host only, in a fresh trusted parent interpreter."""
    try:
        lineage(expected_head,independent_pin)
        identity = bootstrap(bundle,model,independent_pin)
    except Exception:
        return dict(first_unconfirmed="bootstrap",authority=False,qualification="HOLD"),None
    from g21_rc_session import Trial
    trial = Trial()
    try:
        for second in (False,True):
            if second:
                trial.stage = "restart_identity"
                lineage(expected_head,independent_pin)
                require(bootstrap(bundle,model,independent_pin)==identity)
            trial.session(bundle,model,second,Path(__file__).absolute(),independent_pin)
        trial.stage = "pre_disposal"
        lineage(expected_head,independent_pin)
        require(bootstrap(bundle,model,independent_pin)==identity)
        trial.stage = "disposed"
    except Exception:
        return trial.projection(),None
    # Keep this callable and all paths in the same private trusted parent.
    # An external custodian must independently authorize and prove its own disposal.
    consumed = False
    def after_disposal(custodian):
        nonlocal consumed
        require(not consumed)
        consumed = True
        from g21_portable_qualification import read_private
        from g21_1r_cleanup_observer import presence
        from portable_manifest import safe_chain
        require(custodian(identity) is True and read_private()==trial.sequence.last)
        require(all(presence(path,safe_chain)=="ABSENT" for path in (bundle,model)))
        trial.sequence.advance("disposed",attestation=dict(package_absent=True,
                               temporary_model_absent=True,foreign_data_removed=False))
        trial.stage = "NONE"
        return trial.projection()
    return trial.projection(),after_disposal


def owner():
    require(len(sys.argv)==3 and sys.argv[1]=="owner" and os.name=="nt" and not sys.stdin.isatty())
    raw = sys.stdin.buffer.readline(8193)
    require(len(raw)<=8192 and raw.endswith(b"\n") and not sys.stdin.buffer.read(1))
    nonce,bundle,model,second = json.loads(raw.decode("ascii"))
    require(re.fullmatch("[a-f0-9]{64}",nonce) and type(second) is bool)
    bundle,model = Path(bundle),Path(model)
    bootstrap(bundle,model,sys.argv[2],child=True)
    import g21_rc_protocol as protocol
    import g21_rc_owner
    return g21_rc_owner.run(bundle,model,second,protocol.Emitter(sys.stdout.buffer,nonce))


if __name__=="__main__":
    try:
        raise SystemExit(owner())
    except Exception:
        raise SystemExit(2)
