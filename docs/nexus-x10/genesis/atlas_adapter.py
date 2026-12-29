"""G11 structural Atlas over the original ANN map, never neural execution authority.

Single-owner, read-only local file session. No model acquisition, parser, graph
per scalar, persistence, numerical runtime, or automatic backend dispatch.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import re
import sys
import threading
import uuid

_ANN = Path(__file__).resolve().parents[2] / "ann"
sys.path.insert(0, str(_ANN))
try:
    import model_map as mm
finally:
    sys.path.pop(0)
gg = mm.gg

SCHEMA = "BCE-GENESIS-ATLAS-1"
MAX_READ_BYTES = 1024**2
HEX = re.compile(r"[0-9a-f]{64}")
MAP_KEYS = frozenset(("schema","format","architecture","file_bytes","data_offset",
                     "alignment","shard_count","source_sha256","fingerprint_status",
                     "topology_status","runtime_status","tensors","macro","map_sha256"))


class Hold(ValueError):
    """Fail closed, no partial authority or automatic fallback."""


def need(ok, code):
    if not ok:
        raise Hold(code)


def is_digest(value):
    return type(value) is str and HEX.fullmatch(value) is not None


def canonical_digest(body):
    h = hashlib.sha256()
    for chunk in json.JSONEncoder(sort_keys=True,separators=(",",":"),
                                  ensure_ascii=True,allow_nan=False).iterencode(body):
        h.update(chunk.encode("ascii"))
    return h.hexdigest()


@dataclass(frozen=True)
class MacroNode:
    id: str
    operator: str
    depends_on: tuple[str, ...]
    tensors: tuple[str, ...]
    state_inputs: tuple[str, ...]


@dataclass(frozen=True)
class TensorRef:
    name: str
    shape: tuple[int, ...]
    type: str
    type_id: int
    offset: int
    bytes: int
    block_elements: int
    block_bytes: int


@dataclass(frozen=True)
class Span:
    session: str
    source_sha256: str
    map_sha256: str
    node: str
    tensor: str
    offset: int
    bytes: int
    start_block: int
    block_count: int


def header_preview(path):
    """Only explicit diagnostic metadata; no usable range identity or session."""
    try:
        m = mm.build_map(path, full_hash=False)
    except (ValueError,OSError) as exc:
        raise Hold("HOLD_INVALID_SOURCE") from exc
    need(m["source_sha256"] is None and m["map_sha256"] is None
         and m["fingerprint_status"]=="HEADER_ONLY","HOLD_PREVIEW_IDENTITY")
    return {"schema":SCHEMA,"status":"HOLD_HEADER_ONLY",
            "topology_status":m["topology_status"],"source_sha256":None,"map_sha256":None,
            "tensor_count":len(m["tensors"]),"macro_count":len(m["macro"]),
            "runtime_status":"NOT_ADMITTED","range_access":False}


def _declared_model_type(stream,size,report):
    """Read one selected scalar via the original bounded C13 Reader.

    Same held descriptor as the validated header and subsequent full hash;
    no tensor bytes, new parser, metadata edits, or inferred declaration.
    """
    key="general.type"
    fields=report["metadata_fields"]
    if key not in fields:
        return None
    need(fields[key].get("type")=="STRING","HOLD_GENERAL_TYPE_UNPROJECTED")
    stream.seek(0)
    r=gg.Reader(stream,size)
    need(r.read(4)==b"GGUF" and r.unpack("I")==3,"HOLD_GENERAL_TYPE_UNPROJECTED")
    nt,nm=r.unpack("Q"),r.unpack("Q")
    need(nt==report["tensor_count"] and nm==report["metadata_count"]==len(fields),
         "HOLD_GENERAL_TYPE_UNPROJECTED")
    for expected in fields:
        name,t=r.name(),r.unpack("I")
        need(name==expected and gg.TYPES.get(t)==fields[name]["type"],
             "HOLD_GENERAL_TYPE_UNPROJECTED")
        value=r.value(t,name==key)
        if name==key:
            need(type(value) is str and value=="model","HOLD_GENERAL_TYPE_NOT_MODEL")
            return value
    raise Hold("HOLD_GENERAL_TYPE_UNPROJECTED")


def _metadata_scope(report,declared_type=None):
    """Restrict the existing template to observed exact scalar types."""
    fields=report["metadata_fields"]
    if report["architecture"]=="llama":
        need(all(fields.get("llama."+k,{}).get("type")=="UINT32" for k in mm.GEOMETRY),
             "HOLD_GEOMETRY_FIELD_TYPE")
        if "llama.rope.freq_base" in fields:
            v=report["architecture_metadata"].get("llama.rope.freq_base")
            need(fields["llama.rope.freq_base"]["type"]=="FLOAT32" and
                 type(v) is float and math.isfinite(v) and v>0,"HOLD_ROPE_FIELD_TYPE")
    # C13 records general.type but the ANN template does not inspect it. Do not
    # claim model topology for a declared adapter or unknown asset type.
    # Report retains no general.type value; default G11 still requires absence.
    # G12.1 explicitly opts into exact same-descriptor scalar projection.
    need("general.type" not in fields or (fields["general.type"].get("type")=="STRING"
         and declared_type=="model"),"HOLD_GENERAL_TYPE_UNPROJECTED")


def _validate_projection(report, m, expected_source, expected_map, *, declared_type=None):
    """Validate identities and original ANN projection; no external map accepted."""
    need(type(m) is dict and set(m)==MAP_KEYS,"HOLD_MAP_SCHEMA")
    need(m["schema"]==mm.SCHEMA and m["format"]=="GGUF_V3_LE"
         and m["fingerprint_status"]=="FULL_SHA256" and m["runtime_status"]=="NOT_ADMITTED"
         and m["source_sha256"]==expected_source,"HOLD_MAP_IDENTITY")
    for key in ("architecture","file_bytes","data_offset","alignment","shard_count"):
        need(type(m[key]) is type(report[key]) and m[key]==report[key],"HOLD_MAP_SOURCE_GEOMETRY")
    need(type(m["tensors"]) is dict and type(m["macro"]) is list,"HOLD_MAP_SCHEMA")
    need(is_digest(m["map_sha256"]) and hmac.compare_digest(m["map_sha256"],expected_map)
         and hmac.compare_digest(canonical_digest({k:v for k,v in m.items() if k!="map_sha256"}),
                                 expected_map),"HOLD_MAP_DIGEST")
    if m["topology_status"]!="STRUCTURAL_TEMPLATE":
        raise Hold(m["topology_status"] if type(m["topology_status"]) is str
                   and m["topology_status"].startswith("HOLD_") else "HOLD_TOPOLOGY")
    _metadata_scope(report,declared_type)
    need(m["architecture"]=="llama" and m["shard_count"]==1,"HOLD_TOPOLOGY")
    tensors=m["tensors"]
    need(len(tensors)==report["tensor_count"]==len(report["tensors"])
         and 0<len(tensors)<=gg.MAX_TENSORS,"HOLD_TENSOR_COUNT")
    end=m["data_offset"]
    for entry in sorted(report["tensors"],key=lambda x:x["file_offset"]):
        name=entry["name"]
        need(name in tensors and type(tensors[name]) is dict,"HOLD_TENSOR_ROLE")
        t=tensors[name]; qid=entry["type_id"]
        need(type(qid) is int and qid in mm.SUPPORTED_TYPES and qid in mm.QUANT,"HOLD_TENSOR_TYPE")
        qt,block,width=mm.QUANT[qid]
        shape=entry["dimensions"]
        need(type(shape) is list and 1<=len(shape)<=4
             and all(type(x) is int and 0<x<=gg.MAX_ELEMENTS for x in shape)
             and shape[0]%block==0 and math.prod(shape)<=gg.MAX_ELEMENTS,"HOLD_TENSOR_SHAPE")
        exact={"shape":shape,"type":qt,"type_id":qid,"file_offset":entry["file_offset"],
               "bytes":math.prod(shape)//block*width,"block_elements":block,"block_bytes":width}
        need(t==exact and type(t["shape"]) is list and all(type(x) is int for x in t["shape"])
             and all(type(t[k]) is int for k in ("type_id","file_offset","bytes","block_elements","block_bytes"))
             and type(t["type"]) is str and entry["bytes"]==exact["bytes"]
             and entry["type"]==qt,"HOLD_TENSOR_PROJECTION")
        off,n=t["file_offset"],t["bytes"]
        need(n>0 and off>=end and off>=m["data_offset"]
             and (off-m["data_offset"])%m["alignment"]==0
             and n<=m["file_bytes"]-off,"HOLD_TENSOR_INTERVAL")
        end=off+n
    # The only topology oracle remains ANN, with exact structural template,
    # ordered state inputs, tied output and complete roles checked again.
    status,expected=mm._topology(report,tensors)
    need(status=="STRUCTURAL_TEMPLATE" and m["macro"]==expected,"HOLD_MACRO_CONTRACT")
    ids=set();used=set();nodes=[]
    for item in m["macro"]:
        need(set(item)=={"id","operator","depends_on","tensors","state_inputs"}
             and type(item["id"]) is str and item["id"] not in ids
             and all(d in ids for d in item["depends_on"])
             and len(set(item["depends_on"]))==len(item["depends_on"])
             and all(t in tensors for t in item["tensors"])
             and len(set(item["tensors"]))==len(item["tensors"]),"HOLD_MACRO_DEPENDENCY")
        ids.add(item["id"]);used.update(item["tensors"])
        nodes.append(MacroNode(item["id"],item["operator"],tuple(item["depends_on"]),
                               tuple(item["tensors"]),tuple(item["state_inputs"])))
    need(used==set(tensors) and nodes and len(nodes)<=2*mm.MAX_LAYERS+3,"HOLD_MACRO_COVERAGE")
    return tuple(nodes)


class Atlas:
    """Trusted digest pair from outside the adapter, one stable held descriptor.

    Reuses C13 regular-file custody and ANN's exact builder; full hash only at
    admission and explicit reverify. Source stat/handle/path checked for each
    operation. POSIX concurrent hostile writes/ABA are not qualified; consume
    only a caller-controlled immutable local snapshot. Windows sharing denies
    new incompatible writes; not an enforcement mechanism against arbitrary
    Python code in the same process. No runtime or scheduling authorization.
    """
    def __init__(self,path,expected_source_sha256,expected_map_sha256,*,project_declared_model=False):
        need(is_digest(expected_source_sha256) and is_digest(expected_map_sha256),
             "HOLD_TRUSTED_DIGESTS_REQUIRED")
        need(type(project_declared_model) is bool,"HOLD_DECLARED_TYPE_OPTION")
        self._project_declared_model=project_declared_model;self._declared_type=None
        self._path=Path(os.path.abspath(os.fspath(path)))
        self._source=expected_source_sha256;self._map_digest=expected_map_sha256
        self._lock=threading.RLock()
        self._stream=None;self._map=None;self._nodes=();self._by_id={}
        self._opened=False;self._closed=False;self._session=uuid.uuid4().hex

    def __enter__(self):
        with self._lock:
            need(not self._opened and not self._closed,"HOLD_SESSION_REUSE")
            self._opened=True
            try:
                self._initial=gg._path_identity(self._path)
                self._stream=os.fdopen(gg._open_regular(self._path),"rb")
                self._check()
                size=self._initial[2]
                need(24<=size<=gg.MAX_FILE,"HOLD_FILE_SIZE")
                report=mm._parse_ann_header(self._stream,size)
                self._check()
                if self._project_declared_model:
                    self._declared_type=_declared_model_type(self._stream,size,report)
                    self._check()
                actual=gg._hash_file(self._stream)
                self._check()
                need(hmac.compare_digest(actual,self._source),"HOLD_MODEL_DIGEST")
                report.update(sha256=actual,hash_status="FULL_SHA256")
                m=mm._from_inspection(report)
                self._nodes=_validate_projection(report,m,self._source,self._map_digest,
                                                 declared_type=self._declared_type)
                self._map=m
                self._by_id={n.id:n for n in self._nodes}
                self._check()
                return self
            except Hold:
                self.close();raise
            except (ValueError,OSError,KeyError,TypeError,OverflowError) as exc:
                self.close();raise Hold("HOLD_INVALID_SOURCE_OR_MAP") from exc
            except BaseException:
                self.close();raise

    def _check(self):
        need(not self._closed and self._stream is not None and not self._stream.closed,
             "HOLD_CLOSED_SESSION")
        try:
            need(gg._file_identity(self._stream)==self._initial==gg._path_identity(self._path),
                 "HOLD_SOURCE_CHANGED")
        except (ValueError,OSError) as exc:
            self.close()
            raise Hold("HOLD_SOURCE_CHANGED") from exc

    def _ready(self):
        self._check()
        need(self._map is not None,"HOLD_NOT_READY")

    def close(self):
        with self._lock:
            self._closed=True
            if self._stream is not None:
                self._stream.close()
                self._stream=None
            self._map=None;self._nodes=();self._by_id={};self._declared_type=None

    def __exit__(self,*_):
        self.close()

    def verify_current(self):
        """Explicit full rehash at a consumption boundary; no hash cache."""
        with self._lock:
            self._ready()
            try:
                actual=gg._hash_file(self._stream)
                self._check()
                need(hmac.compare_digest(actual,self._source),"HOLD_MODEL_DIGEST")
            except (ValueError,OSError) as exc:
                self.close();raise Hold("HOLD_SOURCE_REVERIFY") from exc

    def receipt(self):
        with self._lock:
            self._ready()
            receipt={"schema":SCHEMA,"status":"VERIFIED_STRUCTURAL_ONLY",
                    "source_sha256":self._source,"map_sha256":self._map_digest,
                    "architecture":self._map["architecture"],"file_bytes":self._map["file_bytes"],
                    "tensor_count":len(self._map["tensors"]),"macro_count":len(self._nodes),
                    "runtime_status":"NOT_ADMITTED","max_read_bytes":MAX_READ_BYTES}
            if self._declared_type=="model":
                receipt["declared_type_projection"]="EXACT_MODEL_SAME_HELD_HEADER"
            return receipt

    def macro(self):
        with self._lock:
            self._ready()
            return self._nodes

    def dependencies(self,target):
        """Complete ordered transitive closure incl target, never omit state inputs."""
        with self._lock:
            self._ready()
            need(type(target) is str and target in self._by_id,"HOLD_UNKNOWN_NODE")
            found=set();todo=[target]
            while todo:
                key=todo.pop()
                if key not in found:
                    found.add(key);todo.extend(self._by_id[key].depends_on)
            return tuple(n for n in self._nodes if n.id in found)

    def _role(self,node,tensor):
        self._ready()
        need(type(node) is str and node in self._by_id and type(tensor) is str
             and tensor in self._by_id[node].tensors,"HOLD_TENSOR_NOT_REQUIRED")
        return self._map["tensors"][tensor]

    def tensor(self,node,tensor):
        with self._lock:
            t=self._role(node,tensor)
            return TensorRef(tensor,tuple(t["shape"]),t["type"],t["type_id"],
                             t["file_offset"],t["bytes"],t["block_elements"],t["block_bytes"])

    def _span(self,node,range_):
        return Span(self._session,self._source,self._map_digest,node,range_["tensor"],
                    range_["offset"],range_["bytes"],range_["start_block"],range_["block_count"])

    def blocks(self,node,tensor,start,count):
        with self._lock:
            self._role(node,tensor)
            try:
                r=mm.block_range(self._map,tensor,start,count)
            except ValueError as exc:
                raise Hold("HOLD_BLOCK_RANGE") from exc
            return self._span(node,r)

    def rows(self,node,tensor,start,count):
        with self._lock:
            self._role(node,tensor)
            try:
                spans=mm.row_ranges(self._map,tensor,start,count)
            except ValueError as exc:
                raise Hold("HOLD_ROW_RANGE") from exc

        def lazy():
            while True:
                with self._lock:
                    self._role(node,tensor)
                    r=next(spans,None)
                    if r is None:
                        return
                    span=self._span(node,r)
                yield span
        return lazy()

    def read(self,span):
        """Revalidate a session-bound span before reading only its bounded bytes."""
        with self._lock:
            self._ready()
            need(type(span) is Span and span.session==self._session
                 and span.source_sha256==self._source and span.map_sha256==self._map_digest
                 and all(type(x) is int for x in (span.offset,span.bytes,span.start_block,span.block_count)),
                 "HOLD_SPAN_IDENTITY")
            expected=self.blocks(span.node,span.tensor,span.start_block,span.block_count)
            need(span==expected and 0<span.bytes<=MAX_READ_BYTES,"HOLD_SPAN_RANGE_OR_CAP")
            try:
                self._stream.seek(span.offset)
                result=self._stream.read(span.bytes)
                self._check()
                need(len(result)==span.bytes,"HOLD_SHORT_READ")
                return result
            except (ValueError,OSError) as exc:
                self.close()
                raise Hold("HOLD_READ_SOURCE_CHANGED") from exc
