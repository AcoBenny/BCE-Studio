"""Private source/copy comparison only. No CLI, archive writer or authority to recover."""
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import stat

import g21_archive_contract as contract
from g21_archive_contract import need, canonical, digest
import g21_portable_qualification as q


def directory(path):
    s = path.lstat()
    need(stat.S_ISDIR(s.st_mode) and not getattr(s,"st_file_attributes",0)&1024 and s.st_ino)
    return s.st_dev,s.st_ino


def tree(root, acl, folders, stack):
    from g21_portable_scope import safe_chain
    pins = {}
    for key in folders:
        path = root/key
        safe_chain(path)
        before = directory(path)
        handle_id = acl.pin_dir(path,stack)
        need(before==directory(path))
        pins[key] = (before,handle_id)
    return pins


def entries(root, count, live):
    from g21_portable_scope import names, ps
    need(names(root,3)==({"ownership","policy","sessions"} if live else {"ownership","policy"}))
    if live:
        need(not names(root/"sessions",1))
    policy = names(root/"policy",contract.MAX_REPORTS+1)
    need(ps.LOCK in policy and len(policy)==count+1)
    need(all(ps.REPORT.fullmatch(name) for name in policy-{ps.LOCK}))
    lock_size = ps.signature((root/"policy"/ps.LOCK).lstat())[2]
    need(lock_size in (0,1) and (count==0 or lock_size==1))
    meta = {f"r{i:02}.dpapi" for i in range(1+lock_size+count)}
    need(names(root/"ownership",contract.MAX_RECORDS+1)==
         (meta|{"owner.guard"} if live else meta))
    rows = {}
    for folder,files in (("policy",policy),("ownership",meta)):
        for name in sorted(files):
            key = folder+"/"+name
            rows[key] = ps.signature((root/key).lstat())
    need(rows["policy/"+ps.LOCK][2]==lock_size)
    contract.budgets([rows["policy/"+n][2] for n in policy-{ps.LOCK}],
                     [rows["ownership/"+n][2] for n in meta],lock_size)
    return rows


def read(path, acl, expected):
    from g21_portable_scope import ps
    need(0<=expected[2]<=contract.MAX_REPORT and ps.signature(path.lstat())==expected)
    fd = acl.read_fd(path)
    try:
        need(ps.signature(os.fstat(fd))==expected)
        raw = os.read(fd,expected[2]+1)
        need(len(raw)==expected[2] and ps.signature(os.fstat(fd))==expected)
    finally:
        os.close(fd)
    acl.verify(path,False)
    need(0<=expected[2]<=contract.MAX_REPORT and ps.signature(path.lstat())==expected)
    return raw


def fingerprints(root, acl, rows):
    return {key:hashlib.sha256(read(root/key,acl,sig)).digest() for key,sig in rows.items()}


def validate_source(s, rows, expected_seal):
    from g21_portable_scope import ps, VERSION, unique
    from g21_portable_store import pilot
    hashes = {}
    lock = "policy/"+ps.LOCK
    final = dict(lock=list(rows[lock][:3]),reports={})
    for key,sig in rows.items():
        if not key.startswith("policy/"):
            continue
        raw = read(s.root/key,s.acl,sig)
        hashes[key] = hashlib.sha256(raw).digest()
        if key==lock:
            need(raw in (b"",b"0"))
        else:
            contract.report(raw,s.volume,pilot.real.SERVER_SHA)
            final["reports"][key.split("/")[1]] = [*sig,hashes[key].hex()]
    prev, reports = None, {}
    s.sequence = len(final["reports"])+final["lock"][2]
    for i in range(s.sequence+1):
        key = f"ownership/r{i:02}.dpapi"
        sig = rows[key]
        raw = read(s.root/key,s.acl,sig)
        plain = s.protect(raw,decrypt=True)
        need(0<len(plain)<=contract.MAX_META)
        row = json.loads(plain,object_pairs_hook=unique)
        inventory = row["inventory"]
        # Compare canonical bytes, including strict integer types and original file IDs.
        need(plain==canonical(dict(version=VERSION,binding=s.binding,index=i,
                                   previous=prev,file=list(sig[:2]),inventory=inventory)))
        reports = contract.transition(i,reports,inventory,final)
        hashes[key] = hashlib.sha256(raw).digest()
        prev = hashes[key].hex()
    s.head,s.expected = prev,final
    need(q.private_seal(s)==expected_seal and hashes.keys()==rows.keys())
    return hashes


def copy_identity(folders, rows):
    return digest(["BCE-COPY-1",folders,rows])


def distinct(folders, rows, guard):
    identities = [guard[:2]]
    for group in folders:
        identities.extend(pair[0] for pair in group.values())
    for group in rows:
        identities.extend(row[:2] for row in group.values())
    need(len(identities)==len(set(identities)))


def projection(check, count=None):
    return dict(scope="STRUCTURAL_ONLY",comparison=check,reports=count,authority=False,
                policy_promotion=False,mutation=False,rotation=False,restorable="UNPROVEN",
                windows="NOT_RUN",qualification="HOLD")


def review(copy_root, current, *, history, trusted_tip):
    """Call after trusted source loading. Pins must precede review and come from outside both trees."""
    check = "HOLD_GENERATION"
    try:
        contract.lineage(history,trusted_tip,current)
        from g21_portable_scope import Scope, ps, LIMIT, MAX_META, VERSION
        check = "HOLD_SCOPE"
        need(LIMIT==32 and MAX_META==16384 and ps.product.export.MAX_REPORT==262144
             and VERSION=="BCE-PORTABLE-CPU-1")
        s = Scope()
        need(isinstance(copy_root,Path) and copy_root.is_absolute() and ".." not in copy_root.parts
             and not copy_root.is_relative_to(s.root) and not s.root.is_relative_to(copy_root))
        ps.safe_chain(copy_root)
        need(digest(s.acl.sid)==current.owner)
        with ExitStack() as stack:
            check = "HOLD_OWNER"
            live = tree(s.root,s.acl,(".","ownership","policy","sessions"),stack)
            guard = s.meta/"owner.guard"
            fd = s.acl.read_fd(guard,exclusive=True)
            stack.callback(os.close,fd)
            key = ps.signature(os.fstat(fd))
            need(key==ps.signature(guard.lstat()) and key[2]==0)
            check = "HOLD_SOURCE_BINDING"
            # Identity only. Never infer medium or invoke hardware discovery here.
            s.volume = ps.product.hd.windows_volume(s.policy)
            need(ps.product.h.digest(s.volume))
            s.binding = dict(user=s.acl.sid,folders=[p[1] for p in live.values()],
                             volume=s.volume,guard=list(key))
            need(digest(s.binding)==current.store)
            check = "HOLD_SOURCE_INVENTORY"
            original = entries(s.root,current.reports,True)
            check = "HOLD_SOURCE_CONTINUITY"
            expected = validate_source(s,original,current.seal)
            check = "HOLD_COPY_INVENTORY"
            copied = tree(copy_root,s.acl,(".","ownership","policy"),stack)
            replica = entries(copy_root,current.reports,False)
            need(replica.keys()==original.keys())
            distinct((live,copied),(original,replica),key)
            check = "HOLD_COPY_IDENTITY"
            need(copy_identity(copied,replica)==current.copy)
            check = "HOLD_COPY_CONTENT"
            need(fingerprints(copy_root,s.acl,replica)==expected)
            check = "HOLD_CHANGED"
            for root,dirs,rows,active in ((s.root,live,original,True),(copy_root,copied,replica,False)):
                need(fingerprints(root,s.acl,rows)==expected)
                need(entries(root,current.reports,active)==rows)
                for name,(identity,_) in dirs.items():
                    s.acl.verify(root/name,True)
                    need(directory(root/name)==identity)
            s.acl.verify(guard,False)
            need(ps.signature(guard.lstat())==key==ps.signature(os.fstat(fd)))
            check = "HOLD_HANDLE_CLOSE"
        return projection("MATCH",current.reports)
    except Exception:
        return projection(check)
