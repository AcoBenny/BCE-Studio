"""GENESIS G04: bounded, single-owner SQLite reference custody (not a cache)."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import sqlite3
import stat
from contextlib import contextmanager

import exact_cell as cell

PAGE = 4096
MAX_PAGES = 256
MAX_ROWS = 512
MAX_BYTES = 524288
SCHEMA = "GENESIS_G04_REGISTRY_V1"
DB = "registry.sqlite"
LOCK = "registry.lock"
SHA = re.compile(r"[0-9a-f]{64}", re.ASCII)
DDL = (
    "CREATE TABLE meta (id INTEGER PRIMARY KEY CHECK(id=1), schema TEXT NOT NULL, owner TEXT NOT NULL, snapshot_ref TEXT NOT NULL, snapshot TEXT NOT NULL, clock INTEGER NOT NULL, snapshot_epoch INTEGER NOT NULL, pages INTEGER NOT NULL, rows_cap INTEGER NOT NULL, bytes_cap INTEGER NOT NULL)",
    "CREATE TABLE defs (id TEXT PRIMARY KEY, body BLOB NOT NULL, revoked INTEGER NOT NULL CHECK(revoked IN (0,1))) WITHOUT ROWID",
    "CREATE TABLE facts (kind TEXT NOT NULL, key TEXT NOT NULL, origin TEXT NOT NULL CHECK(origin IN ('SOURCE','CELL')), active INTEGER NOT NULL CHECK(active IN (0,1)), epoch INTEGER NOT NULL, observation TEXT NOT NULL, revision TEXT NOT NULL, PRIMARY KEY(kind,key)) WITHOUT ROWID",
    "CREATE TABLE cells (subject TEXT PRIMARY KEY, defid TEXT NOT NULL REFERENCES defs(id), invocation BLOB NOT NULL, vals BLOB NOT NULL, receipt BLOB NOT NULL) WITHOUT ROWID",
    "CREATE TABLE edges (subject TEXT NOT NULL REFERENCES cells(subject) ON DELETE CASCADE, kind TEXT NOT NULL, key TEXT NOT NULL, revision TEXT NOT NULL, PRIMARY KEY(subject,kind,key), FOREIGN KEY(kind,key) REFERENCES facts(kind,key)) WITHOUT ROWID",
    "CREATE INDEX reverse_edges ON edges(kind,key,subject)",
)
TABLES = ("meta", "defs", "facts", "cells", "edges")
BYTE_SUMS = (
    "SELECT coalesce(sum(length(schema)+length(owner)+length(snapshot_ref)+length(snapshot)+48),0) FROM meta",
    "SELECT coalesce(sum(length(id)+length(body)+8),0) FROM defs",
    "SELECT coalesce(sum(length(kind)+length(key)+length(origin)+length(observation)+length(revision)+16),0) FROM facts",
    "SELECT coalesce(sum(length(subject)+length(defid)+length(invocation)+length(vals)+length(receipt)),0) FROM cells",
    "SELECT coalesce(sum(length(subject)+length(kind)+length(key)+length(revision)),0) FROM edges",
)

class RegistryError(ValueError):
    """Refused custody operation; no success or cache admission implied."""

def require(condition, reason):
    if not condition:
        raise RegistryError(reason)

def sha(x):
    require(type(x) is str and SHA.fullmatch(x) is not None, "IDENTITY")
    return x

def digest(tag, obj):
    return hashlib.sha256(tag.encode("ascii") + b"\0" + cell.canonical_bytes(obj)).hexdigest()

def kind(x):
    require(type(x) is str and x in ("VALUE", "ABSENCE", "RANGE"), "DEPENDENCY_KIND")
    return x

def wire(x):
    return cell.canonical_bytes(x)

def decode(x):
    return cell.load_canonical(x)

def file_info(path, directory=False):
    st = path.lstat()
    require(not stat.S_ISLNK(st.st_mode) and not (getattr(st, "st_file_attributes", 0) & 0x400), "REPARSE")
    require(stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode) and st.st_nlink == 1, "PATH_CUSTODY")
    return st

def snapshot_id(owner, ref, epoch):
    return digest("GENESIS-G04-SNAPSHOT-1", [owner, ref, epoch])

def revision_id(owner, row):
    return digest("GENESIS-G04-REVISION-1", [owner, row["kind"], row["key"],
                   row["origin"], bool(row["active"]), row["epoch"], row["observation"]])

class Registry:
    """Trusted local caller + dedicated existing directory; one cooperative opener.

    Owner is an externally authenticated namespace, not a credential. Never open
    arbitrary foreign DBs. No untrusted code, filesystem writers or external effects.
    """
    def __init__(self, root, owner, *, initial_snapshot=None, pages=128,
                 rows=256, logical_bytes=262144):
        self.owner = sha(owner)
        require(type(pages) is int and 16 <= pages <= MAX_PAGES, "PAGE_CAP")
        require(type(rows) is int and 8 <= rows <= MAX_ROWS, "ROW_CAP")
        require(type(logical_bytes) is int and 4096 <= logical_bytes <= MAX_BYTES, "BYTE_CAP")
        self.pages, self.rows, self.logical_bytes = pages, rows, logical_bytes
        self.main_cap = pages*PAGE
        # No WAL, no savepoints/ATTACH/temp disk, one rollback journal. Conservative
        # journal envelope: at most one original-page record per page, allowing
        # two 64KiB sector paddings/headers per record plus one extra record.
        # This is a SQLite/VFS engineering bound, NOT an OS quota for hostile writers.
        self.journal_cap = (pages+1)*(2*65536+PAGE+8)
        self.disk_cap = self.main_cap + self.journal_cap + 1
        self.root = Path(root).absolute()
        self.root_identity = file_info(self.root, True)
        for ancestor in self.root.parents:
            file_info(ancestor, True)
        self.path = self.root/DB
        self.lock_path = self.root/LOCK
        self._lock = None
        self._db = None
        self._poisoned = False
        self._db_identity = None
        try:
            self._files()
            self._take_lock()
            self._files()
            new = not self.path.exists()
            if new:
                require(initial_snapshot is not None, "INITIAL_SNAPSHOT_REQUIRED")
                sha(initial_snapshot)
                require(not (self.root/(DB+"-journal")).exists(), "ORPHAN_JOURNAL")
            else:
                require(initial_snapshot is None, "REOPEN_CANNOT_RESET")
                self._db_identity = file_info(self.path)
                require(self._db_identity.st_size >= PAGE, "INCOMPLETE_DB")
            uri = self.path.as_uri() + ("?mode=rwc" if new else "?mode=rw")
            self._db = sqlite3.connect(uri, uri=True, timeout=0.25, isolation_level=None)
            self._db.row_factory = sqlite3.Row
            self._db_identity = file_info(self.path)
            self._configure(new)
            if new:
                with self._txn(check=False):
                    for sql in DDL:
                        self._db.execute(sql)
                    self._db.execute("INSERT INTO meta VALUES (1,?,?,?,?,?,?,?,?,?)",
                        (SCHEMA,self.owner,initial_snapshot,snapshot_id(self.owner,initial_snapshot,1),
                         1,1,pages,rows,logical_bytes))
                    self._budget()
            self._audit()
        except BaseException:
            self.close()
            raise

    def _files(self):
        require(os.path.samestat(file_info(self.root, True), self.root_identity), "ROOT_REPLACED")
        caps = {DB:self.main_cap, DB+"-journal":self.journal_cap, LOCK:1}
        sizes = {}
        # Directory is dedicated. Stop at first unexpected entry; no unbounded list.
        with os.scandir(self.root) as entries:
            for entry in entries:
                p = self.root/entry.name
                require(p.name in caps, "FOREIGN_FILE_OR_WAL")
                st = file_info(p)
                require(st.st_size <= caps[p.name], "DISK_FILE_CAP")
                if p.name == DB and self._db_identity is not None:
                    require(os.path.samestat(st,self._db_identity), "DB_REPLACED")
                sizes[p.name] = st.st_size
        require(self._db_identity is None or DB in sizes, "DB_MISSING")
        require(self._lock is None or sizes.get(LOCK)==1, "LOCK_MISSING_OR_SIZE")
        require(sum(sizes.values()) <= self.disk_cap, "DISK_CAP")
        return sizes

    def _take_lock(self):
        flags = os.O_RDWR | getattr(os,"O_BINARY",0) | getattr(os,"O_NOFOLLOW",0)
        try:
            fd = os.open(self.lock_path, flags | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                require(os.write(fd,b"\0")==1, "LOCK_WRITE")
            except BaseException:
                os.close(fd)
                raise
        except FileExistsError:
            fd = os.open(self.lock_path, flags)
        self._lock = os.fdopen(fd,"r+b",buffering=0)
        require(os.path.samestat(os.fstat(fd),file_info(self.lock_path)) and os.fstat(fd).st_size == 1, "LOCK_CUSTODY")
        try:
            if os.name == "nt":
                import msvcrt
                self._lock.seek(0)
                msvcrt.locking(fd,msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(fd,fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RegistryError("REGISTRY_BUSY") from exc

    def _configure(self,new):
        db = self._db
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("PRAGMA cache_spill=OFF")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA mmap_size=0")
        db.execute("PRAGMA cache_size=-"+str(self.main_cap//1024))
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,131072)
        db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED,0)
        if new:
            db.execute("PRAGMA page_size="+str(PAGE))
        require(db.execute("PRAGMA page_size").fetchone()[0]==PAGE,"PAGE_SIZE")
        require(db.execute("PRAGMA journal_mode=DELETE").fetchone()[0].lower()=="delete","JOURNAL_MODE")
        require(db.execute("PRAGMA max_page_count="+str(self.pages)).fetchone()[0]==self.pages,"PAGE_LIMIT")
        require(db.execute("PRAGMA foreign_keys").fetchone()[0]==1 and
                db.execute("PRAGMA temp_store").fetchone()[0]==2 and
                db.execute("PRAGMA cache_spill").fetchone()[0]==0 and
                db.execute("PRAGMA synchronous").fetchone()[0]==2,"SQLITE_CONTROLS")

    def close(self):
        try:
            if self._db is not None:
                self._db.close()
        finally:
            self._db = None
            if self._lock is not None:
                self._lock.close()  # OS releases the cooperative lock, also on crash.
                self._lock = None

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()

    def _ready(self):
        require(self._db is not None and not self._poisoned,"CLOSED_OR_POISONED")
        require(self._lock is not None and os.path.samestat(os.fstat(self._lock.fileno()),file_info(self.lock_path)), "LOCK_REPLACED")
        self._files()

    @contextmanager
    def _txn(self,check=True):
        self._ready()
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield
            if check:
                self._budget()
            self._db.execute("COMMIT")
        except BaseException:
            try:
                if self._db.in_transaction:
                    self._db.execute("ROLLBACK")
            except sqlite3.Error:
                self._poisoned=True
            raise
        try:
            self._files()
        except BaseException:
            self._poisoned=True
            raise

    def _budget(self):
        n = sum(self._db.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in TABLES)
        require(n <= self.rows,"RECORD_CAP")
        b = sum(self._db.execute(q).fetchone()[0] for q in BYTE_SUMS)
        require(b <= self.logical_bytes,"LOGICAL_BYTE_CAP")
        p = self._db.execute("PRAGMA page_count").fetchone()[0]
        require(p <= self.pages,"PAGE_CAP")
        sizes = self._files()
        return {"records":n,"logical_bytes":b,"pages":p,"disk_bytes":sum(sizes.values()),
                "file_bytes":sizes,"max_records":self.rows,"max_logical_bytes":self.logical_bytes,
                "max_main_bytes":self.main_cap,"max_journal_envelope":self.journal_cap,
                "max_disk_envelope":self.disk_cap,"wal":False,"temp_store":"MEMORY",
                "registry_connections":1,"cooperative_lock_handles":1}

    def storage_state(self):
        self._ready()
        return self._budget()

    def _meta(self):
        m=self._db.execute("SELECT * FROM meta WHERE id=1").fetchone()
        require(m is not None and m["schema"]==SCHEMA and m["owner"]==self.owner,"FOREIGN_OWNER_OR_SCHEMA")
        require((m["pages"],m["rows_cap"],m["bytes_cap"])==(self.pages,self.rows,self.logical_bytes),"CAP_MISMATCH")
        require(type(m["clock"]) is int and type(m["snapshot_epoch"]) is int and
                0 < m["snapshot_epoch"] <= m["clock"] <= cell.MAX_I64,"EPOCH")
        require(m["snapshot"]==snapshot_id(self.owner,sha(m["snapshot_ref"]),m["snapshot_epoch"]),"SNAPSHOT_INTEGRITY")
        return m

    def snapshot(self):
        self._ready()
        return self._meta()["snapshot"]

    def _tick(self):
        m=self._meta()
        require(m["clock"]<cell.MAX_I64,"EPOCH_EXHAUSTED")
        n=m["clock"]+1
        self._db.execute("UPDATE meta SET clock=? WHERE id=1",(n,))
        return n

    def _fact(self,k,key):
        row=self._db.execute("SELECT * FROM facts WHERE kind=? AND key=?",(k,key)).fetchone()
        if row is not None:
            require(kind(row["kind"])==k and sha(row["key"])==key and
                    row["origin"] in ("SOURCE","CELL") and row["active"] in (0,1) and
                    (row["origin"]!="CELL" or k=="VALUE") and
                    0<row["epoch"]<=self._meta()["clock"],"FACT_INTEGRITY")
            sha(row["observation"])
            require(sha(row["revision"])==revision_id(self.owner,row),"FACT_REVISION_INTEGRITY")
        return row

    def _write_fact(self,k,key,origin,active,obs):
        old=self._fact(k,key)
        require(old is None or old["origin"]==origin,"SOURCE_CELL_COLLISION")
        r={"kind":k,"key":key,"origin":origin,"active":int(active),"epoch":self._tick(),"observation":sha(obs)}
        rev=revision_id(self.owner,r)
        self._db.execute("INSERT INTO facts VALUES (?,?,?,?,?,?,?) ON CONFLICT(kind,key) DO UPDATE SET active=excluded.active,epoch=excluded.epoch,observation=excluded.observation,revision=excluded.revision",
                         (k,key,origin,int(active),r["epoch"],obs,rev))
        return rev

    def dependency(self,k,key):
        self._ready()
        f=self._fact(kind(k),sha(key))
        require(f is not None and f["active"],"DEPENDENCY_NOT_CURRENT")
        return {"kind":k,"id_sha256":key,"revision_sha256":f["revision"]}

    def _bounded(self,sql,params=()):
        # All callers issue bounded queries; iterator never builds an unbounded result.
        for i,row in enumerate(self._db.execute(sql,params),1):
            require(i<=self.rows,"TRAVERSAL_CAP")
            yield row

    def _closure(self,roots):
        visited=set()
        todo=list(roots)
        require(len(todo)<=self.rows,"TRAVERSAL_CAP")
        scheduled=set(todo)
        while todo:
            k,key=todo.pop()
            visited.add((k,key))
            for row in self._bounded("SELECT subject FROM edges WHERE kind=? AND key=? ORDER BY subject",(k,key)):
                node=("VALUE",row["subject"])
                if node not in scheduled:
                    require(len(scheduled)<self.rows,"TRAVERSAL_CAP")
                    scheduled.add(node)
                    todo.append(node)
        return visited

    def _drop(self,subjects):
        for subject in sorted(subjects):
            f=self._fact("VALUE",subject)
            if f is None or f["origin"]!="CELL" or not f["active"]:
                continue
            require(self._db.execute("DELETE FROM cells WHERE subject=?",(subject,)).rowcount==1,"MISSING_CELL")
            self._write_fact("VALUE",subject,"CELL",False,f["observation"])

    def _invalidate(self,roots,include_roots=False):
        roots=set(roots)
        reached=self._closure(roots)
        targets=reached if include_roots else reached-roots
        self._drop({key for k,key in targets if k=="VALUE"})

    def set_source(self,k,key,observation):
        """Trusted source mutation. None = retire. VALUE mutation rotates every
        active SOURCE ABSENCE/RANGE epoch conservatively; external sources must
        publish their actual changes. Derived cells do not alter source authority.
        """
        kind(k);sha(key)
        if observation is not None: sha(observation)
        with self._txn():
            old=self._fact(k,key)
            require(old is None or old["origin"]=="SOURCE","SOURCE_CELL_COLLISION")
            require(observation is not None or old is not None,"UNKNOWN_SOURCE")
            active=observation is not None
            obs=observation if active else old["observation"]
            if old is not None and old["active"]==int(active) and old["observation"]==obs:
                return old["revision"]
            roots={(k,key)}
            if k=="VALUE":
                negatives=list(self._bounded("SELECT kind,key,observation FROM facts WHERE origin='SOURCE' AND active=1 AND kind IN ('ABSENCE','RANGE')"))
                roots.update((r["kind"],r["key"]) for r in negatives)
            else:
                negatives=[]
            self._invalidate(roots)
            rev=self._write_fact(k,key,"SOURCE",active,obs)
            for r in negatives:
                # A source change may falsify the negative/range observation;
                # retire it, requiring explicit authority re-attestation.
                self._write_fact(r["kind"],r["key"],"SOURCE",False,r["observation"])
            return rev

    def rotate_snapshot(self,ref):
        sha(ref)
        with self._txn():
            m=self._meta()
            if m["snapshot_ref"]==ref:
                return m["snapshot"]
            self._drop({r["subject"] for r in self._bounded("SELECT subject FROM cells")})
            # Facts are snapshot-scoped, not automatically trusted in the new snapshot.
            for f in list(self._bounded("SELECT kind,key,observation FROM facts WHERE origin='SOURCE' AND active=1")):
                self._write_fact(f["kind"],f["key"],"SOURCE",False,f["observation"])
            epoch=self._tick()
            ident=snapshot_id(self.owner,ref,epoch)
            self._db.execute("UPDATE meta SET snapshot_ref=?,snapshot=?,snapshot_epoch=? WHERE id=1",(ref,ident,epoch))
            return ident

    def register_definition(self,definition):
        body=wire(definition); d=decode(body); ident=cell.definition_id(d)
        require(d["kind"]=="PURE","PURE_ONLY")
        with self._txn():
            row=self._db.execute("SELECT body,revoked FROM defs WHERE id=?",(ident,)).fetchone()
            if row is None:
                self._db.execute("INSERT INTO defs VALUES (?,?,0)",(ident,body))
            else:
                require(row["body"]==body and row["revoked"]==0,"DEFINITION_REVOKED_OR_CORRUPT")
        return ident

    def _definition(self,ident):
        row=self._db.execute("SELECT body,revoked FROM defs WHERE id=?",(sha(ident),)).fetchone()
        require(row is not None and row["revoked"]==0,"DEFINITION_NOT_CURRENT")
        d=decode(row["body"])
        require(cell.definition_id(d)==ident and d["kind"]=="PURE","DEFINITION_INTEGRITY")
        return d

    def revoke_definition(self,ident):
        sha(ident)
        with self._txn():
            self._definition(ident)
            roots={("VALUE",r["subject"]) for r in self._bounded("SELECT subject FROM cells WHERE defid=?",(ident,))}
            self._invalidate(roots,True)
            self._db.execute("UPDATE defs SET revoked=1 WHERE id=?",(ident,))

    def revoke_cell(self,subject):
        sha(subject)
        with self._txn():
            f=self._fact("VALUE",subject)
            require(f is not None and f["origin"]=="CELL" and f["active"],"CELL_NOT_CURRENT")
            self._invalidate({("VALUE",subject)},True)

    def _context(self,definition,inv):
        deps=[]
        for p in inv["dependencies"]:
            f=self._fact(p["kind"],p["id_sha256"])
            require(f is not None and f["active"],"DEPENDENCY_NOT_CURRENT")
            deps.append({"kind":p["kind"],"id_sha256":p["id_sha256"],"revision_sha256":f["revision"]})
        return {"schema":cell.CONTEXT_SCHEMA,"scope":cell.SCOPE,
                "definition_sha256":cell.definition_id(definition),"owner_sha256":self.owner,
                "snapshot_sha256":self._meta()["snapshot"],"dependencies":deps,"effects":[]}

    def publish(self,subject,definition,invocation,values,result):
        """Publish exact G03 receipt + all declared edges atomically. No G05 admission."""
        sha(subject)
        blobs=tuple(wire(x) for x in (definition,invocation,values,result))
        d,inv,vals,r=map(decode,blobs)
        ident=cell.definition_id(d)
        cell.invocation_id(d,inv)
        cell.validate_result(d,inv,r)
        require(d["kind"]=="PURE" and r["status"]=="EXACT","EXACT_PURE_ONLY")
        require(sum(map(len,blobs))<=65536,"PUBLISH_BYTES")
        with self._txn():
            require(self._definition(ident)==d,"DEFINITION_NOT_CURRENT")
            f=self._fact("VALUE",subject)
            require(f is None or f["origin"]=="CELL","SOURCE_CELL_COLLISION")
            ctx=self._context(d,inv)
            require(cell.verify_reference_result(d,inv,vals,current=ctx,result=r),"UNVERIFIED_OR_STALE_RECEIPT")
            closure=self._closure({("VALUE",subject)})
            require(not any((p["kind"],p["id_sha256"]) in closure for p in inv["dependencies"]),"CYCLE")
            if f is not None and f["active"]:
                self._invalidate({("VALUE",subject)},True)
            self._db.execute("INSERT INTO cells VALUES (?,?,?,?,?)",(subject,ident,*blobs[1:]))
            self._db.executemany("INSERT INTO edges VALUES (?,?,?,?)",
                ((subject,p["kind"],p["id_sha256"],p["revision_sha256"]) for p in inv["dependencies"]))
            rid=cell.result_id(d,inv,r)
            return self._write_fact("VALUE",subject,"CELL",True,rid)

    def _read(self,subject):
        f=self._fact("VALUE",subject)
        require(f is not None and f["origin"]=="CELL" and f["active"],"CELL_NOT_CURRENT")
        row=self._db.execute("SELECT * FROM cells WHERE subject=?",(subject,)).fetchone()
        require(row is not None,"MISSING_CELL")
        d=self._definition(row["defid"])
        inv,vals,r=map(decode,(row["invocation"],row["vals"],row["receipt"]))
        cell.invocation_id(d,inv)
        edges=[{"kind":e["kind"],"id_sha256":e["key"],"revision_sha256":e["revision"]} for e in
               self._bounded("SELECT kind,key,revision FROM edges WHERE subject=? ORDER BY kind,key",(subject,))]
        require(edges==inv["dependencies"],"EDGE_INTEGRITY")
        require(cell.verify_reference_result(d,inv,vals,current=self._context(d,inv),result=r) and
                f["observation"]==cell.result_id(d,inv,r),"RESULT_INTEGRITY")
        return r

    def read(self,subject):
        self._ready()
        return self._read(sha(subject))

    def _audit(self):
        self._ready()
        require(self._db.execute("PRAGMA quick_check(1)").fetchone()[0]=="ok","SQLITE_INTEGRITY")
        actual={r[0] for r in self._bounded("SELECT sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'")}
        require(actual==set(DDL),"SCHEMA_INTEGRITY")
        require(self._db.execute("PRAGMA foreign_key_check").fetchone() is None,"FOREIGN_KEY_INTEGRITY")
        self._meta()
        self._budget()
        for row in self._bounded("SELECT id,body,revoked FROM defs"):
            d=decode(row["body"])
            require(cell.definition_id(d)==row["id"] and d["kind"]=="PURE","DEFINITION_INTEGRITY")
        for r in self._bounded("SELECT kind,key FROM facts"):
            f=self._fact(r["kind"],r["key"])
            row=self._db.execute("SELECT 1 FROM cells WHERE subject=?",(f["key"],)).fetchone() if f["kind"]=="VALUE" else None
            require(bool(row)==bool(f["origin"]=="CELL" and f["active"]),"CELL_FACT_INTEGRITY")
        for r in self._bounded("SELECT subject FROM cells"):
            subject=r["subject"]
            self._read(subject)
            descendants=self._closure({("VALUE",subject)})
            for e in self._bounded("SELECT kind,key FROM edges WHERE subject=?",(subject,)):
                require((e["kind"],e["key"]) not in descendants,"CYCLE")
