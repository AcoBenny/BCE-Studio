"""Small synthetic GGUF fixtures; no model download or inference."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import model_map as mm
import gguf_inspector as gg


def string(value):
    data = value.encode("utf-8")
    return struct.pack("<Q", len(data)) + data


def dense(tied=True, layers=2):
    weights = [("token_embd.weight", (32, 8), 2), ("output_norm.weight", (32,), 0)]
    if not tied:
        weights.append(("output.weight", (32, 8), 2))
    for i in range(layers):
        p = f"blk.{i}."
        weights += [(p + n, s, q) for n, s, q in [
            ("attn_norm.weight", (32,), 0), ("ffn_norm.weight", (32,), 0),
            ("attn_q.weight", (32, 32), 2), ("attn_k.weight", (32, 16), 2),
            ("attn_v.weight", (32, 16), 2), ("attn_output.weight", (32, 32), 2),
            ("ffn_gate.weight", (32, 64), 2), ("ffn_up.weight", (32, 64), 2),
            ("ffn_down.weight", (64, 32), 2)]]
    return weights


def fixture(path, *, arch="llama", weights=None, fields=None, overlap=False,
            corrupt_offset=False, truncate=False, sparse=False):
    weights = dense() if weights is None else weights
    meta = {"general.architecture": (8, arch), "general.alignment": (4, 32)}
    if arch == "llama":
        meta.update({"llama." + k: (4, v) for k, v in {
            "embedding_length": 32, "block_count": 2, "feed_forward_length": 64,
            "context_length": 128, "attention.head_count": 2, "attention.head_count_kv": 1,
            "rope.dimension_count": 16}.items()})
        meta["llama.attention.layer_norm_rms_epsilon"] = (6, 0.00001)
        meta["tokenizer.ggml.tokens"] = (9, [str(i) for i in range(8)])
    meta.update(fields or {})
    header = bytearray(b"GGUF" + struct.pack("<IQQ", 3, len(weights), len(meta)))
    for k, (t, v) in meta.items():
        header += string(k) + struct.pack("<I", t)
        if t == 8:
            header += string(v)
        elif t == 9:
            header += struct.pack("<IQ", 8, len(v)) + b"".join(map(string, v))
        else:
            header += struct.pack("<" + {4: "I", 6: "f"}[t], v)
    position = 0
    for i, (n, shape, q) in enumerate(weights):
        offset = 0 if overlap and i == 1 else position
        if corrupt_offset and i == 0:
            offset = 1
        header += string(n) + struct.pack("<I", len(shape))
        header += struct.pack("<" + "Q" * len(shape), *shape) + struct.pack("<IQ", q, offset)
        _, block, width = gg.QUANT.get(q, ("?", 1, 4))
        size = __import__("math").prod(shape) // block * width
        position += (size + 31) // 32 * 32
    header += bytes((-len(header)) % 32)
    with path.open("wb") as stream:
        stream.write(header)
        if sparse:
            stream.truncate(len(header) + position)
        else:
            stream.write(bytes(position))
        if truncate:
            stream.truncate(len(header) + 1)


class TestMap(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "fixture.gguf"

    def test_exact_dependencies_and_coverage(self):
        fixture(self.path, weights=list(reversed(dense())))
        m = mm.build_map(self.path)
        self.assertEqual(m["topology_status"], "STRUCTURAL_TEMPLATE")
        self.assertEqual(m["runtime_status"], "NOT_ADMITTED")
        self.assertEqual(len(m["macro"]), 7)
        seen = set()
        for node in m["macro"]:
            self.assertTrue(set(node["depends_on"]) <= seen)
            seen.add(node["id"])
        refs = {t for node in m["macro"] for t in node["tensors"]}
        self.assertEqual(refs, set(m["tensors"]))
        self.assertEqual(m["macro"][-1]["tensors"], ["token_embd.weight"])
        self.assertIn("kv_history.1", m["macro"][3]["state_inputs"])

    def test_untied(self):
        fixture(self.path, weights=dense(False))
        self.assertEqual(mm.build_map(self.path)["macro"][-1]["tensors"], ["output.weight"])

    def test_unknown_architecture_metadata(self):
        fixture(self.path, arch="future", weights=[("tensor", (32, 4), 2)])
        m = mm.build_map(self.path)
        self.assertEqual(m["topology_status"], "HOLD_ARCHITECTURE")
        self.assertEqual(m["macro"], [])
        self.assertEqual(m["tensors"]["tensor"]["bytes"], 72)

    def test_unknown_llama_variant(self):
        fixture(self.path, fields={"llama.expert_count": (4, 4)})
        self.assertEqual(mm.build_map(self.path)["topology_status"], "HOLD_LLAMA_VARIANT")

    def test_optional_vocab_declaration_exact(self):
        fixture(self.path, fields={"llama.vocab_size": (4, 8)})
        m=mm.build_map(self.path)
        self.assertEqual(m["topology_status"],"STRUCTURAL_TEMPLATE")
        self.assertEqual(len(m["macro"]),7)
        self.assertEqual(m["macro"][-1]["tensors"],["token_embd.weight"])
        self.assertEqual(m["runtime_status"],"NOT_ADMITTED")
        self.assertIsNotNone(m["map_sha256"])
        with patch.object(gg,"_hash_file",side_effect=AssertionError("payload read")):
            provisional=mm.build_map(self.path,full_hash=False)
            self.assertEqual(provisional["topology_status"],"STRUCTURAL_TEMPLATE")
            self.assertIsNone(provisional["map_sha256"])

    def test_optional_vocab_disagreement_and_type_rejected(self):
        for t,v in ((4,9),(4,0),(6,8.0),(8,"8")):
            with self.subTest(t=t,v=v):
                fixture(self.path,fields={"llama.vocab_size":(t,v)})
                m=mm.build_map(self.path,full_hash=False)
                self.assertEqual(m["topology_status"],"HOLD_VOCAB_DECLARATION")
                self.assertEqual(m["macro"],[])

    def test_optional_vocab_does_not_whitelist_unknown_variant(self):
        fixture(self.path, fields={"llama.vocab_size":(4,8),"llama.expert_count":(4,4)})
        m=mm.build_map(self.path)
        self.assertEqual(m["topology_status"],"HOLD_LLAMA_VARIANT")
        self.assertEqual(m["macro"],[])

    def test_vocab_value_not_inferred_from_legacy_projection(self):
        fixture(self.path,fields={"llama.vocab_size":(4,8)})
        report=gg.inspect_model(self.path,full_hash=False)
        self.assertNotIn("llama.vocab_size",report["architecture_metadata"])
        self.assertEqual(mm._from_inspection(report)["topology_status"],"HOLD_VOCAB_DECLARATION")

    def test_held_file_reads_same_optional_declaration(self):
        import backend_bridge
        fixture(self.path,fields={"llama.vocab_size":(4,8)})
        direct=mm.build_map(self.path)
        with backend_bridge.HeldFile(self.path,model=True) as owned:
            self.assertEqual(owned.model_map,direct)
            self.assertEqual(owned.model_map["topology_status"],"STRUCTURAL_TEMPLATE")

    def test_shard_hold(self):
        fixture(self.path, fields={"split.count": (4, 2)})
        self.assertEqual(mm.build_map(self.path)["topology_status"], "HOLD_SHARDED")

    def test_wrong_role(self):
        fixture(self.path, weights=dense()[:-1])
        self.assertEqual(mm.build_map(self.path)["topology_status"], "HOLD_TENSOR_ROLES")

    def test_wrong_shape(self):
        weights = dense()
        weights[0] = ("token_embd.weight", (32, 9), 2)
        fixture(self.path, weights=weights)
        self.assertEqual(mm.build_map(self.path)["topology_status"], "HOLD_TENSOR_LAYOUT")

    def test_geometry_hold(self):
        fixture(self.path, fields={"llama.attention.head_count": (4, 3)})
        self.assertEqual(mm.build_map(self.path)["topology_status"], "HOLD_GEOMETRY")

    def test_ranges_geometry(self):
        fixture(self.path, arch="future", weights=[("q", (64, 3, 2), 2)])
        m = mm.build_map(self.path)
        base = m["tensors"]["q"]["file_offset"]
        self.assertEqual(mm.block_range(m, "q", 3, 2)["offset"], base + 54)
        rows = mm.row_ranges(m, "q", 4, 2)
        self.assertIs(iter(rows), rows)
        self.assertEqual([(r["offset"], r["bytes"]) for r in rows],
                         [(base + 144, 36), (base + 180, 36)])

    def test_range_rejections(self):
        fixture(self.path)
        m = mm.build_map(self.path)
        for start, count in [(-1, 1), (0, 0), (7, 2), (True, 1), (0, 1.0)]:
            with self.subTest(start=start, count=count), self.assertRaises(ValueError):
                mm.row_ranges(m, "token_embd.weight", start, count)
        with self.assertRaises(ValueError):
            mm.block_range(m, "token_embd.weight", 7, 2)
        with self.assertRaises(ValueError):
            mm.block_range(m, "missing", 0, 1)

    def test_large_lazy_header(self):
        fixture(self.path, arch="future", weights=[("large", (32, 10000000), 2)], sparse=True)
        with patch.object(gg, "_hash_file", side_effect=AssertionError("payload read")):
            m = mm.build_map(self.path, full_hash=False)
        self.assertEqual(len(m["tensors"]), 1)
        self.assertLess(len(json.dumps(m)), 1000)
        self.assertEqual(next(mm.row_ranges(m, "large", 9999999, 1))["bytes"], 18)
        with self.assertRaises(ValueError):
            mm.row_ranges(m, "large", 0, mm.MAX_SPANS + 1)

    def test_full_hash_and_determinism(self):
        fixture(self.path)
        raw = self.path.read_bytes()
        m = mm.build_map(self.path)
        self.assertEqual(m["source_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(m, mm.build_map(self.path))
        body = dict(m)
        digest = body.pop("map_sha256")
        self.assertEqual(digest, hashlib.sha256(json.dumps(body, sort_keys=True,
                         separators=(",", ":"), ensure_ascii=True).encode("ascii")).hexdigest())
        self.assertEqual(self.path.read_bytes(), raw)
        with self.path.open("r+b") as f:
            f.seek(-1, 2)
            f.write(b"x")
        self.assertNotEqual(mm.build_map(self.path)["map_sha256"], digest)

    def test_header_only_provisional(self):
        fixture(self.path)
        m = mm.build_map(self.path, full_hash=False)
        self.assertIsNone(m["source_sha256"])
        self.assertIsNone(m["map_sha256"])
        self.assertEqual(m["fingerprint_status"], "HEADER_ONLY")

    def test_mutation_during_hash(self):
        fixture(self.path)
        real = gg._hash_file
        def mutate(f):
            result = real(f)
            with self.path.open("ab") as out:
                out.write(b"x")
            return result
        with patch.object(gg, "_hash_file", side_effect=mutate), self.assertRaises(gg.InspectionError):
            mm.build_map(self.path)

    def test_bad_sources(self):
        for options in ({"overlap": True}, {"truncate": True}, {"corrupt_offset": True},
                        {"weights": [("q", (31,), 2)]},
                        {"weights": [("q", (32,), 2), ("q", (32,), 2)]},
                        {"weights": [("q", (32,), 999)]}):
            with self.subTest(options=options):
                fixture(self.path, **options)
                with self.assertRaises(gg.InspectionError):
                    mm.build_map(self.path)

    def test_cli(self):
        fixture(self.path)
        cmd = [sys.executable, "-B", mm.__file__, str(self.path), "--header-only"]
        r = subprocess.run(cmd + ["--rows", "token_embd.weight", "2", "1"],
                           capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(r.stdout)["ranges"][0]["bytes"], 18)
        r = subprocess.run(cmd + ["--blocks", "missing", "0", "1"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(json.loads(r.stdout)["status"], "HOLD_INVALID_SOURCE_OR_RANGE")


if __name__ == "__main__":
    unittest.main()
