"""ANN v1 read-only GGUF structural map; never executes or converts a model."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

# Reuse the repository's existing bounded reader and quantization geometry.
# No converter entry point, numerical runtime, or third-party dependency.
_READER = Path(__file__).resolve().parents[2] / "research/bce-executable-memory/BCE-FCR015"
sys.path.insert(0, str(_READER))
try:
    import gguf_inspector as gg
    from gguf_inspector import InspectionError, QUANT
finally:
    sys.path.pop(0)

SCHEMA = "BCE-ANN-MAP-1"
MAX_SPANS = 4096
MAX_LAYERS = 128
# Metadata needed to identify the admitted structural template. Not a runtime gate.
LLAMA_FIELDS = {
    "embedding_length", "block_count", "feed_forward_length", "context_length",
    "attention.head_count", "attention.head_count_kv", "rope.dimension_count",
    "rope.freq_base", "attention.layer_norm_rms_epsilon",
}
GEOMETRY = LLAMA_FIELDS - {"rope.freq_base", "attention.layer_norm_rms_epsilon"}
# Optional, exact redundant declaration observed in the pinned SmolLM2 GGUF.
# Never admit another field just because its prefix matches llama.
LLAMA_OPTIONAL_FIELDS = {"vocab_size"}
SUPPORTED_TYPES = {0, 1, 2, 8}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _integer(value):
    return type(value) is int


def _topology(report, tensors):
    """Recognize only the dense Llama structural template. No runtime admission."""
    if report["architecture"] != "llama":
        return "HOLD_ARCHITECTURE", []
    if report["shard_count"] != 1 or any(k.startswith("split.") for k in report["metadata_fields"]):
        return "HOLD_SHARDED", []
    fields = report["metadata_fields"]
    if any(k.startswith("llama.") and k[6:] not in LLAMA_FIELDS | LLAMA_OPTIONAL_FIELDS for k in fields):
        return "HOLD_LLAMA_VARIANT", []
    if any(k.split(".")[0] not in {"llama", "general", "tokenizer"} for k in fields):
        return "HOLD_LLAMA_VARIANT", []
    meta = report["architecture_metadata"]
    if any(not _integer(meta.get("llama." + k)) or meta["llama." + k] <= 0 for k in GEOMETRY):
        return "HOLD_GEOMETRY", []
    # Epsilon value is not retained by C13; this is structural mapping only.
    if fields.get("llama.attention.layer_norm_rms_epsilon", {}).get("type") != "FLOAT32":
        return "HOLD_GEOMETRY", []
    d, layers, ff, h, kv, rope = (meta["llama." + k] for k in (
        "embedding_length", "block_count", "feed_forward_length",
        "attention.head_count", "attention.head_count_kv", "rope.dimension_count"))
    v = report["tokenizer"]["vocabulary_count"]
    if "llama.vocab_size" in fields and (
            fields["llama.vocab_size"].get("type") != "UINT32"
            or not _integer(meta.get("llama.vocab_size"))
            or meta["llama.vocab_size"] != v):
        return "HOLD_VOCAB_DECLARATION", []
    if not (_integer(v) and v > 0 and layers <= MAX_LAYERS and d % h == 0
            and h % kv == 0 and rope == d // h and rope % 2 == 0):
        return "HOLD_GEOMETRY", []
    expected = {"token_embd.weight": (d, v), "output_norm.weight": (d,)}
    if "output.weight" in tensors:
        expected["output.weight"] = (d, v)
    nodes = []

    def node(id_, operator, deps, weights, state=()):
        nodes.append({"id": id_, "operator": operator, "depends_on": list(deps),
                      "tensors": list(weights), "state_inputs": list(state)})

    node("embed", "embedding", (), ("token_embd.weight",), ("token_id",))
    previous = "embed"
    for layer in range(layers):
        p = f"blk.{layer}."
        kd = kv * rope
        attn = {"attn_norm.weight": (d,), "attn_q.weight": (d, d),
                "attn_k.weight": (d, kd), "attn_v.weight": (d, kd),
                "attn_output.weight": (d, d)}
        ffn = {"ffn_norm.weight": (d,), "ffn_gate.weight": (d, ff),
               "ffn_up.weight": (d, ff), "ffn_down.weight": (ff, d)}
        expected.update({p + k: s for k, s in (attn | ffn).items()})
        a, f = f"layer.{layer}.attention", f"layer.{layer}.ffn"
        node(a, "rms_qkv_rope_causal_attention_residual", (previous,),
             (p + k for k in attn), ("position", f"kv_history.{layer}"))
        node(f, "rms_swiglu_ffn_residual", (a,), (p + k for k in ffn))
        previous = f
    node("output_norm", "rms_norm", (previous,), ("output_norm.weight",))
    node("logits", "output_projection", ("output_norm",),
         ("output.weight" if "output.weight" in tensors else "token_embd.weight",))
    if set(expected) != set(tensors):
        return "HOLD_TENSOR_ROLES", []
    for name, shape in expected.items():
        t = tensors[name]
        if (tuple(t["shape"]) != shape or t["type_id"] not in SUPPORTED_TYPES
                or len(shape) == 1 and t["type_id"] not in {0, 1}):
            return "HOLD_TENSOR_LAYOUT", []
    return "STRUCTURAL_TEMPLATE", nodes


def _parse_ann_header(stream, size):
    """Reuse C13 on one held descriptor; retain only the optional vocab declaration.

    C13 deliberately omits llama.vocab_size from its selected scalar projection.
    ANN retrieves that single redundant value from the same header, never from
    an unrelated path or user-provided JSON and never touching tensor bytes.
    """
    stream.seek(0)
    report = gg._parse(stream, size)
    key = "llama.vocab_size"
    if (report["architecture"] != "llama"
            or report["metadata_fields"].get(key, {}).get("type") != "UINT32"):
        return report
    stream.seek(0)
    reader = gg.Reader(stream, size)
    gg.require(reader.read(4) == b"GGUF" and reader.unpack("I") == 3,
               "ANN header changed")
    nt,nm = reader.unpack("Q"),reader.unpack("Q")
    gg.require(nt == report["tensor_count"] and nm == report["metadata_count"],
               "ANN header changed")
    for _ in range(nm):
        name=reader.name()
        t=reader.unpack("I")
        gg.require(name in report["metadata_fields"]
                   and gg.TYPES.get(t) == report["metadata_fields"][name]["type"],
                   "ANN header changed")
        value=reader.value(t,name==key)
        if name==key:
            report["architecture_metadata"][key]=value
            return report
    raise InspectionError("ANN vocabulary declaration unavailable")


def build_map(path, *, full_hash=True):
    """Build from one stable file descriptor via C13; no tensor payload retained."""
    require(type(full_hash) is bool, "full_hash must be boolean")
    p=Path(path)
    try:
        initial=gg._path_identity(p)
        with os.fdopen(gg._open_regular(p),"rb") as stream:
            before=gg._file_identity(stream)
            gg.require(initial==before,"source changed at open")
            gg.require(24<=before[2]<=gg.MAX_FILE,"file size outside inspection envelope")
            report=_parse_ann_header(stream,before[2])
            gg.require(before==gg._file_identity(stream),"source changed during header inspection")
            report["sha256"]=gg._hash_file(stream) if full_hash else None
            report["hash_status"]="FULL_SHA256" if full_hash else "HEADER_ONLY"
            gg.require(before==gg._file_identity(stream)==gg._path_identity(p),
                       "source changed during inspection")
    except OSError as exc:
        raise InspectionError("cannot read stable regular file") from exc
    return _from_inspection(report)


def _from_inspection(report):
    """Internal C13 inspection projection; caller must verify source identity."""
    full_hash = report["hash_status"] == "FULL_SHA256"
    tensors = {}
    for entry in report["tensors"]:
        _, block, width = QUANT[entry["type_id"]]
        shape = entry["dimensions"]
        tensors[entry["name"]] = {
            "shape": shape, "type": entry["type"], "type_id": entry["type_id"],
            "file_offset": entry["file_offset"], "bytes": entry["bytes"],
            "block_elements": block, "block_bytes": width,
        }
    status, nodes = _topology(report, tensors)
    result = {
        "schema": SCHEMA, "format": "GGUF_V3_LE", "architecture": report["architecture"],
        "file_bytes": report["file_bytes"], "data_offset": report["data_offset"],
        "alignment": report["alignment"], "shard_count": report["shard_count"],
        "source_sha256": report["sha256"], "fingerprint_status": report["hash_status"],
        "topology_status": status, "runtime_status": "NOT_ADMITTED",
        "tensors": tensors, "macro": nodes,
    }
    # The digest binds the map contract and geometry to a full source fingerprint.
    # Header-only results are provisional and may never act as cache identities.
    result["map_sha256"] = (
        hashlib.sha256(json.dumps(result, sort_keys=True, separators=(",", ":"),
                                 ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()
        if full_hash else None
    )
    return result


def block_range(model_map, tensor, start, count):
    """O(1) checked contiguous block range within one canonical tensor."""
    require(tensor in model_map["tensors"], "unknown tensor")
    t = model_map["tensors"][tensor]
    total = t["bytes"] // t["block_bytes"]
    require(_integer(start) and _integer(count) and 0 <= start < total
            and 0 < count <= total - start, "block range outside tensor")
    return {"tensor": tensor, "offset": t["file_offset"] + start * t["block_bytes"],
            "bytes": count * t["block_bytes"], "start_block": start, "block_count": count}


def row_ranges(model_map, tensor, start, count):
    """Lazy bounded row spans, each checked against the source tensor range."""
    require(tensor in model_map["tensors"], "unknown tensor")
    t = model_map["tensors"][tensor]
    rows = math.prod(t["shape"][1:])
    require(_integer(start) and _integer(count) and 0 <= start < rows
            and 0 < count <= min(MAX_SPANS, rows - start), "row range outside bounded request")
    blocks = t["shape"][0] // t["block_elements"]
    return (block_range(model_map, tensor, i * blocks, blocks)
            for i in range(start, start + count))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model")
    parser.add_argument("--header-only", action="store_true")
    parser.add_argument("--rows", nargs=3, metavar=("TENSOR", "START", "COUNT"))
    parser.add_argument("--blocks", nargs=3, metavar=("TENSOR", "START", "COUNT"))
    args = parser.parse_args(argv)
    try:
        require(not (args.rows and args.blocks), "choose one range mode")
        result = build_map(args.model, full_hash=not args.header_only)
        if args.rows or args.blocks:
            name, start, count = args.rows or args.blocks
            ranges = (list(row_ranges(result, name, int(start), int(count))) if args.rows
                      else [block_range(result, name, int(start), int(count))])
            result = {k: result[k] for k in ("schema", "source_sha256", "map_sha256",
                       "fingerprint_status", "topology_status", "runtime_status")}
            result["ranges"] = ranges
        print(json.dumps(result, sort_keys=True, ensure_ascii=True, allow_nan=False))
        return 0
    except (InspectionError, ValueError, OSError) as exc:
        print(json.dumps({"schema": SCHEMA, "status": "HOLD_INVALID_SOURCE_OR_RANGE",
                          "reason": str(exc)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
