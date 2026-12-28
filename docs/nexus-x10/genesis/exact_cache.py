"""GENESIS G05: opt-in exact deterministic cache over G03/G04, not neural reuse."""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import sqlite3
import sys

import exact_cell as cell
from bounded_registry import Registry, RegistryError, digest, require, wire, decode

MAX_HISTORY = 128
MAX_ENTRIES = 64
MAX_MEMORY = 262144
# Scope is experimental. A hosted scalar benchmark cannot qualify a production policy.
UNIQUE_TAX_LIMIT = 1.20
REPEAT_SPEEDUP_MIN = 1.05

class CacheError(ValueError):
    """Cache custody violation: fail closed rather than silently admit."""

@dataclass(frozen=True)
class Outcome:
    receipt: dict
    path: str

def subject_id(definition, invocation):
    """Distinct derived subject; G03 binds owner, snapshot, inputs and deps."""
    return digest("GENESIS-G05-CACHE-SUBJECT-1", cell.invocation_id(definition, invocation))

def _prepare(reg, definition, invocation, values):
    # G03/G04 internal read-only interfaces are intentionally pinned; no mutation
    # or bypass of registry authority. Shared with the direct comparator.
    reg._ready()
    d, inv = cell._records(definition, invocation)
    vals = decode(wire(values))
    did = cell.definition_id(d)
    require(d["kind"] == "PURE", "PURE_ONLY")
    require(reg._definition(did) == d, "DEFINITION_NOT_CURRENT")
    ctx = reg._context(d, inv)
    return d, inv, vals, ctx

def direct(reg, definition, invocation, values):
    d, inv, vals, ctx = _prepare(reg, definition, invocation, values)
    return Outcome(cell.reference_evaluate(d, inv, vals, current=ctx), "DIRECT")

def _candidate(d, inv, vals, ctx):
    fields = ("definition_sha256","owner_sha256","snapshot_sha256","dependencies","effects")
    if any(ctx[k] != inv[k] for k in fields):
        return False
    if type(vals) is not list or len(vals) != len(inv["inputs"]):
        return False
    return all(v.get("type") == ref["type"] and cell.value_id(v) == ref["value_sha256"]
               for v,ref in zip(vals,inv["inputs"]) if type(v) is dict) and all(type(v) is dict for v in vals)

class ExactCache:
    """Single-thread, trusted process, dedicated G04 registry. Disabled by default.

    RAM hit skips the G03 oracle ONLY when a fresh G04 cell fact binds the complete
    exact result receipt and current invocation. Persistent hydration uses G04.read
    which recomputes the oracle. No arbitrary prompts, effect execution, or cache
    admission based only on an equal digest supplied by a caller.
    """
    def __init__(self, registry: Registry, *, probe=False, history=32, entries=16, memory_bytes=65536):
        require(type(registry) is Registry,"REGISTRY_TYPE")
        require(type(probe) is bool,"PROBE_TYPE")
        require(type(history) is int and 1<=history<=MAX_HISTORY,"HISTORY_CAP")
        require(type(entries) is int and 1<=entries<=MAX_ENTRIES,"ENTRY_CAP")
        require(type(memory_bytes) is int and 2048<=memory_bytes<=MAX_MEMORY,"MEMORY_CAP")
        self.registry=registry
        self.probe=probe
        self.history_limit=history
        self.entry_limit=entries
        self.memory_limit=memory_bytes
        self._history=OrderedDict() # subject identifiers only, no values/receipts
        self._ram=OrderedDict() # subject -> (G04 fact revision, canonical receipt)
        self._high_water=0
        self._trim()

    def _memory(self):
        # Account for Python-owned cache collections, keys, values and tuple/bytes
        # objects (conservative double-count possible). Not allocator/RSS or
        # SQLite/native memory. Request temporaries are separately G03-bounded.
        n=sys.getsizeof(self._history)+sys.getsizeof(self._ram)
        for k,v in self._history.items():
            n+=sys.getsizeof(k)+sys.getsizeof(v)
        for k,(revision,raw) in self._ram.items():
            n+=sys.getsizeof(k)+sys.getsizeof((revision,raw))+sys.getsizeof(revision)+sys.getsizeof(raw)
        return n

    def _trim(self):
        while len(self._history)>self.history_limit:self._history.popitem(last=False)
        while len(self._ram)>self.entry_limit:self._ram.popitem(last=False)
        while self._memory()>self.memory_limit:
            if self._history:self._history.popitem(last=False)
            elif self._ram:self._ram.popitem(last=False)
            else:
                # OrderedDict backing capacity can remain after eviction.
                self._history=OrderedDict()
                self._ram=OrderedDict()
                require(self._memory()<=self.memory_limit,"MEMORY_BASE")
                break
        self._high_water=max(self._high_water,self._memory())

    def state(self):
        return {"probe":self.probe,"history_entries":len(self._history),"ram_entries":len(self._ram),
                "accounted_python_bytes":self._memory(),"accounted_high_water_bytes":self._high_water,
                "history_limit":self.history_limit,"entry_limit":self.entry_limit,"memory_limit":self.memory_limit}

    def clear_memory(self):
        self._history=OrderedDict()
        self._ram=OrderedDict()
        self._trim()

    def set_source(self,kind,key,observation):
        rev=self.registry.set_source(kind,key,observation)
        self.clear_memory()
        return rev

    def rotate_snapshot(self,ref):
        ident=self.registry.rotate_snapshot(ref)
        self.clear_memory()
        return ident

    def revoke_definition(self,ident):
        self.registry.revoke_definition(ident)
        self.clear_memory()

    def _fact(self,subject):
        f=self.registry._fact("VALUE",subject)
        if f is not None and f["origin"]!="CELL":
            raise CacheError("SOURCE_CACHE_COLLISION")
        return f

    def _verified(self,d,inv,receipt,fact):
        if receipt["status"]!="EXACT" or not fact["active"] or cell.result_id(d,inv,receipt)!=fact["observation"]:
            raise CacheError("RECEIPT_CUSTODY_MISMATCH")
        return receipt

    def _remember(self,key,revision,receipt):
        self._history.pop(key,None)
        self._ram[key]=(revision,wire(receipt))
        self._ram.move_to_end(key)
        self._trim()

    def delete(self,definition,invocation):
        """Logical revocation, not a secure physical erasure or permanent denylist."""
        self.registry._ready()
        _,inv=cell._records(definition,invocation)
        require(inv["owner_sha256"]==self.registry.owner,"FOREIGN_OWNER")
        key=subject_id(definition,inv)
        f=self._fact(key)
        if f is not None and f["active"]:
            self.registry.revoke_cell(key)
        # A revoked cell can have descendants; purge all in-memory receipts and
        # probation metadata conservatively, not just the requested subject.
        self.clear_memory()
        return bool(f is not None and f["active"])

    def execute(self,definition,invocation,values):
        if not self.probe:
            return direct(self.registry,definition,invocation,values)
        d,inv,vals,ctx=_prepare(self.registry,definition,invocation,values)
        if not _candidate(d,inv,vals,ctx):
            return Outcome(cell.reference_evaluate(d,inv,vals,current=ctx),"DIRECT_INELIGIBLE")
        key=subject_id(d,inv)
        fact=self._fact(key)
        saved=self._ram.get(key)
        if saved is not None:
            if fact is not None and fact["active"] and saved[0]==fact["revision"]:
                try:
                    r=self._verified(d,inv,decode(saved[1]),fact)
                except (cell.ContractError,CacheError,TypeError,KeyError) as exc:
                    self._ram.pop(key,None)
                    raise CacheError("RAM_RECEIPT_CORRUPT") from exc
                self._ram.move_to_end(key)
                return Outcome(r,"RAM_HIT")
            self._ram.pop(key,None)
        if fact is not None and fact["active"]:
            # Persistent receipt must pass G04 read/recomputation after reopen.
            r=self._verified(d,inv,self.registry.read(key),fact)
            self._remember(key,fact["revision"],r)
            return Outcome(r,"DURABLE_REVALIDATED")
        r=cell.reference_evaluate(d,inv,vals,current=ctx)
        if r["status"]!="EXACT":
            return Outcome(r,"DIRECT_INELIGIBLE")
        if key not in self._history:
            self._history[key]=None
            self._trim()
            return Outcome(r,"DIRECT_PROBATION")
        self._history.pop(key,None)
        try:
            revision=self.registry.publish(key,d,inv,vals,r)
        except RegistryError as exc:
            if str(exc) not in ("RECORD_CAP","LOGICAL_BYTE_CAP","PAGE_CAP"):
                raise
            self._trim()
            return Outcome(r,"DIRECT_CAPACITY")
        except sqlite3.Error as exc:
            if getattr(exc,"sqlite_errorcode",None)!=sqlite3.SQLITE_FULL:
                raise
            self._trim()
            return Outcome(r,"DIRECT_CAPACITY")
        fact=self._fact(key)
        if fact is None or fact["revision"]!=revision:
            raise CacheError("PUBLISH_CUSTODY")
        self._verified(d,inv,r,fact)
        self._remember(key,revision,r)
        return Outcome(r,"DIRECT_ADMITTED")
