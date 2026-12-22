"""AR03: local typed references over the existing storage owners.

No database migration, new persistent state, raw path dispatch or authority
transfer. Existing Arena/Brain/C19 validators remain the write authority.
"""
from collections import OrderedDict
import os
from pathlib import Path
import secrets
import sqlite3

import install_core as core

SCHEMA = "BCE-SECOND-BRAIN-REF-1"
ARENA = "arena-r2"
NAMES = {"arena-v1", "arena-c17-v1", "arena-hybrid-v1", "arena-gguf-v1", "arena-fcr-v1"}
PROFILE_NS = {"c17": "c17-profile", "hybrid": "c19-profile", "gguf": "gguf-profile"}
MAX_APPROVALS = 32


def key(value):
    return core.digest(core.canonical(value))


def external_directory(path):
    """Refuse nested/foreign managed stores before creating a child or target."""
    path = core.safe_dir(path)
    resolved = core.safe_dir(path.resolve(strict=True))
    core.require(os.path.samestat(path.lstat(), resolved.lstat()), "directory identity changed")
    for base in (path, resolved):
        for p in (base, *base.parents):
            core.require(p.name.casefold() not in NAMES and
                         not os.path.lexists(p/".arena-owner") and
                         not os.path.lexists(p/".arena-profile"),
                         "managed namespace cannot be used as an external directory")
    # Legacy FCR Studio home is never an Arena workspace or output tree.
    legacy = (Path(os.environ.get("LOCALAPPDATA") or Path.home())/"BCE-Studio").resolve()
    core.require(not resolved.is_relative_to(legacy), "legacy Studio namespace excluded")
    return path


def bounded_read(path, size):
    before=core.no_link(path)
    core.require(before.st_size==size,"bounded storage identity size")
    with path.open("rb") as handle:
        core.require(os.path.samestat(before,os.fstat(handle.fileno())),"storage identity replaced")
        raw=handle.read(size+1)
    after=core.no_link(path)
    core.require(len(raw)==size and os.path.samestat(before,after) and before.st_mtime_ns==after.st_mtime_ns,
                 "storage identity changed")
    return raw


def identity(path, directory=False):
    st = core.no_link(path, directory=directory)
    core.require(bool(st.st_ino), "filesystem identity unavailable")
    return (st.st_dev, st.st_ino)


class Owner:
    """Live lease-local filesystem identity. Not a signed account or global UUID."""
    def __init__(self, namespace, root, markers):
        self.namespace = namespace
        self.root = core.safe_dir(root)
        self.markers = tuple((Path(p), raw) for p,raw in markers)
        self.bound = self.observe()
        self.id = key([namespace,self.bound])

    def observe(self):
        core.safe_dir(self.root)
        items = [identity(self.root,True)]
        for p, raw in self.markers:
            core.safe_dir(p.parent)
            st = identity(p)
            core.require(bounded_read(p,len(raw))==raw, "foreign storage owner marker")
            core.require(identity(p)==st, "owner marker replaced")
            items.append((identity(p.parent,True),st,core.digest(raw)))
        return items

    def check(self):
        try: observed=self.observe()
        except (OSError,ValueError) as exc:raise ValueError("storage owner unavailable") from exc
        core.require(observed==self.bound, "storage owner changed")

    def ref(self, revision, kind, evidence):
        self.check()
        return reference(self.namespace,self.id,revision,kind,evidence)


def reference(namespace, owner_id, revision, kind, evidence):
    core.require(all(core.sha(x) for x in (owner_id,revision,evidence)), "invalid memory reference identity")
    return {"schema":SCHEMA,"namespace":namespace,"owner_id":owner_id,
            "revision":revision,"provenance":{"kind":kind,"sha256":evidence},
            "authority":"REFERENCE_ONLY"}


def require_current(claim, current):
    """Compare only with owner-issued current evidence, never with a user path."""
    core.require(type(claim) is dict and type(current) is dict and
                 claim == current and current.get("schema")==SCHEMA and
                 current.get("authority")=="REFERENCE_ONLY", "foreign or stale memory reference")
    return current


def profile_owner(mode, profile):
    path = core.safe_dir(profile.path)
    root = core.safe_dir(path.parent)
    core.require(root.name == "arena-"+mode+"-v1" and path.name == profile.name,
                 "converter namespace mismatch")
    raw=("BCE-ARENA-CONVERTER-1:"+mode+"\n").encode()
    return Owner(PROFILE_NS[mode],path,((root/".arena-owner",raw),(path/".arena-profile",raw)))


class OwnedArena:
    """Adapter over the exact existing Store; preview approvals are bounded,
    one-use, route/session/owner scoped and never persisted. Core still validates
    original approval, revision, payload, rights and recovery.
    """
    READ = frozenset(("history","export_data","navigate","inspect_cell","page","clues",
                      "execute","open","imagine","macro_state","export_bundle","reuse","query"))
    PREVIEWS = {"preview":"commit","restore_preview":"restore","consolidate_preview":"consolidate",
                "cascade_preview":"cascade","bundle_preview":"bundle_import"}
    APPROVAL_POS = {"commit":1,"restore":1,"consolidate":3,"cascade":2,"bundle_import":1}

    def __init__(self, store, root, owner_marker):
        self._store=store
        self.owner=Owner(ARENA,root,((Path(root)/".arena-owner",owner_marker),))
        core.require(os.path.samestat(core.safe_dir(store.path).lstat(),self.owner.root.lstat()),
                     "Store outside bound namespace")
        self.engine=store.engine
        self._pending=OrderedDict()

    def state(self):
        self.owner.check()
        state=self._store.state()
        revision=state["revision"]
        return {**state,"second_brain":self.owner.ref(revision,"arena-revision-manifest",revision)}

    def revoke(self,*args,**kw):
        self.owner.check()
        result=self._store.revoke(*args,**kw)
        self._pending.clear()
        return result

    def _preview(self,name,*args,**kw):
        self.owner.check()
        result=getattr(self._store,name)(*args,**kw)
        raw=result["digest"]
        core.require(core.sha(raw), "invalid upstream approval")
        # No raw approval is released across the product boundary.
        token=secrets.token_hex(32)
        self._pending[token]=(self.owner.id,self.PREVIEWS[name],raw)
        if len(self._pending)>MAX_APPROVALS:self._pending.popitem(last=False)
        return {**result,"digest":token}

    def _mutate(self,name,*args):
        self.owner.check()
        pos=self.APPROVAL_POS[name]
        core.require(len(args)>pos and core.sha(args[pos]), "explicit local preview required")
        row=self._pending.pop(args[pos],None)
        core.require(row is not None and row[:2]==(self.owner.id,name), "foreign, expired or reused preview")
        args=list(args);args[pos]=row[2]
        result=getattr(self._store,name)(*args)
        self._pending.clear()
        return result

    def __getattr__(self,name):
        if name in self.PREVIEWS:return lambda *a,**kw:self._preview(name,*a,**kw)
        if name in self.APPROVAL_POS:return lambda *a:self._mutate(name,*a)
        if name in self.READ:
            def read(*a,**kw):
                self.owner.check()
                return getattr(self._store,name)(*a,**kw)
            return read
        raise AttributeError(name)


def brain_receipt(owner, profile, product, validation, expected, validated_config):
    """Load receipt, not a promise of future byte identity. Each actual inference
    or revalidation remains governed by BrainSession/BrainReader.
    """
    owner.check()
    core.require(validation["status"]=="LOADED_EXPERIMENTAL" and validation["sha256"]==expected
                 and core.sha(validation["source_sha256"]) and core.sha(validation["plan_id"]),
                 "Brain receipt identity mismatch")
    config=product.key(profile.config())
    core.require(config==validated_config,"profile changed since authenticated Brain load")
    evidence=key([expected,validation["source_sha256"],validation["plan_id"],config])
    return {"profile":owner.ref(config,"profile-config",config),
            "brain":reference("brain-container",owner.id,expected,"authenticated-load-receipt",evidence),
            "source_sha256":validation["source_sha256"],"plan_id":validation["plan_id"],
            "status":"LAST_AUTHENTICATED_LOAD_NOT_LIVE_LEASE"}


def registry_view(owner, profile, expected, he, rv):
    """Read-only selected-Brain metadata using the original C19 validator.
    No identity creation, writer open, journal recovery, foreign rows or payload.
    Caller holds the managed profile lease. Existing mutators own every write.
    """
    owner.check()
    core.require(owner.namespace=="c19-profile" and core.sha(expected), "foreign registry namespace")
    path=owner.root/"c19-registry.sqlite"
    core.require(Path(profile.db)==path,"registry path outside bound profile")
    empty={"status":"ACTIVATION_REQUIRED","truth":None,"revisions":[],"heads":[],"entries":[],"events":0,
           "second_brain":None}
    if not os.path.lexists(path):return empty
    sidecar=Path(str(path)+".identity")
    if not os.path.lexists(sidecar):return {**empty,"status":"IDENTITY_REVIEW_REQUIRED"}
    for suffix in ("-journal","-wal","-shm"):
        core.require(not os.path.lexists(Path(str(path)+suffix)), "registry recovery required; no read-only adoption")
    before=core.no_link(path)
    core.require(before.st_size<=rv.MAX_BYTES,"registry cap")
    identity_before=identity(sidecar)
    core.require(core.no_link(sidecar).st_size==64,"registry instance size")
    token=bounded_read(sidecar,64).decode("ascii")
    core.require(core.sha(token),"invalid registry instance")
    stamp=he.sha(he.raw([he.runtime(),str(path.resolve()),token]))
    instance_digest=key(["c19-instance",owner.id,token])
    con=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True,timeout=2,isolation_level=None)
    con.row_factory=sqlite3.Row
    try:
        con.execute("PRAGMA query_only=ON")
        con.execute("PRAGMA trusted_schema=OFF")
        con.execute("BEGIN")
        rv.validate(con,stamp)
        revisions=[dict(x) for x in con.execute("SELECT id,kind,source,stamp,program_sha,valid FROM c19_version WHERE kind='text' AND source=? ORDER BY id",(expected,))]
        for row in revisions:row["eligible"]=bool(row["valid"] and row["stamp"]==stamp)
        heads=[dict(x) for x in con.execute("""SELECT h.kind,h.revision,
            (SELECT max(e.id) FROM c19_event e JOIN c19_version ev ON ev.id=e.revision
             WHERE ev.kind=v.kind AND e.action IN ('ACTIVATE','ROLLBACK','INVALIDATE','FINITE_CONFLICT')) AS generation
            FROM c19_head h JOIN c19_version v ON v.id=h.revision
            WHERE v.kind='text' AND v.source=? AND v.valid=1 AND v.stamp=?""",(expected,stamp))]
        entries=[dict(x) for x in con.execute("SELECT e.state,count(*) AS total FROM c19_entry e JOIN c19_version v ON v.id=e.rev WHERE v.kind='text' AND v.source=? GROUP BY e.state",(expected,))]
        events=con.execute("SELECT count(*) FROM c19_event e JOIN c19_version v ON v.id=e.revision WHERE v.kind='text' AND v.source=?",(expected,)).fetchone()[0]
        con.execute("COMMIT")
    finally:con.close()
    owner.check()
    after=core.no_link(path)
    core.require(os.path.samestat(before,after) and before.st_size==after.st_size and before.st_mtime_ns==after.st_mtime_ns
                 and identity(sidecar)==identity_before and bounded_read(sidecar,64).decode("ascii")==token,
                 "registry identity changed")
    ref=None
    if heads:
        h=heads[0]
        revision=key([expected,h["revision"],h["generation"],stamp])
        ref=reference("c19-text-registry",instance_digest,revision,"validated-source-generation",revision)
    return {"status":"ACTIVE_EXPERIMENTAL" if ref else "ACTIVATION_REQUIRED","truth":None,
            "revisions":revisions,"heads":heads,"entries":entries,"events":events,"second_brain":ref}
