"""Focused G11 tests on authored local GGUF fixtures; no model/runtime."""
from dataclasses import FrozenInstanceError, replace
import hashlib
import json
import os
from pathlib import Path
import tempfile
import sys
import tracemalloc
import unittest
from unittest.mock import patch

import atlas_adapter as A
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"ann"))
try:
    from test_model_map import fixture, dense
finally:
    sys.path.pop(0)

mm=A.mm
gg=A.gg


class AtlasTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"fixture.gguf"

    def source(self, **kw):
        fixture(self.path,**kw)
        return mm.build_map(self.path)

    def opened(self,m):
        return A.Atlas(self.path,m["source_sha256"],m["map_sha256"])

    def test_exact_tied_macro_order_and_all_roles(self):
        m=self.source(weights=list(reversed(dense())))
        with self.opened(m) as a:
            r=a.receipt()
            self.assertEqual(r["source_sha256"],hashlib.sha256(self.path.read_bytes()).hexdigest())
            self.assertEqual(r["map_sha256"],m["map_sha256"])
            self.assertEqual((r["tensor_count"],r["macro_count"]),(20,7))
            self.assertEqual(r["runtime_status"],"NOT_ADMITTED")
            nodes=a.macro()
            self.assertEqual(a.dependencies("logits"),nodes)
            self.assertEqual({t for n in nodes for t in n.tensors},set(m["tensors"]))
            self.assertEqual(nodes[-1].tensors,("token_embd.weight",))
            self.assertIn("kv_history.1",nodes[3].state_inputs)
            self.assertEqual(a.dependencies("embed"),nodes[:1])
            with self.assertRaises(FrozenInstanceError):nodes[0].id="other"

    def test_untied_and_supported_types(self):
        weights=[(n,s,8 if q==2 else 1) for n,s,q in dense(False)]
        m=self.source(weights=weights)
        with self.opened(m) as a:
            self.assertEqual(a.macro()[-1].tensors,("output.weight",))
            self.assertEqual(a.tensor("logits","output.weight").type,"Q8_0")
            self.assertEqual(a.tensor("output_norm","output_norm.weight").type,"F16")

    def test_exact_optional_vocab(self):
        m=self.source(fields={"llama.vocab_size":(4,8)})
        with self.opened(m) as a:self.assertEqual(a.receipt()["status"],"VERIFIED_STRUCTURAL_ONLY")

    def test_all_tensor_boundary_spans_against_ann(self):
        m=self.source()
        with self.opened(m) as a:
            checked=0
            for node in a.macro():
                for tensor in node.tensors:
                    t=a.tensor(node.id,tensor)
                    nt=t.bytes//t.block_bytes
                    for i in (0,nt-1):
                        actual=a.blocks(node.id,tensor,i,1)
                        expect=mm.block_range(m,tensor,i,1)
                        self.assertEqual((actual.offset,actual.bytes),(expect["offset"],expect["bytes"]))
                        checked+=1
                    nr=__import__("math").prod(t.shape[1:])
                    for i in (0,nr-1):
                        actual=next(a.rows(node.id,tensor,i,1))
                        expect=next(mm.row_ranges(m,tensor,i,1))
                        self.assertEqual((actual.offset,actual.bytes),(expect["offset"],expect["bytes"]))
                        checked+=1
            self.assertEqual(checked,84)

    def test_actual_nonzero_payload_read_and_unchanged(self):
        m=self.source()
        p=m["tensors"]["token_embd.weight"]["file_offset"]
        pattern=bytes(range(18))
        with self.path.open("r+b") as f:f.seek(p+18);f.write(pattern)
        m=mm.build_map(self.path);before=self.path.read_bytes()
        with self.opened(m) as a:
            span=a.blocks("embed","token_embd.weight",1,1)
            self.assertEqual(a.read(span),pattern)
            a.verify_current()
            self.assertEqual(a.receipt()["runtime_status"],"NOT_ADMITTED")
        self.assertEqual(self.path.read_bytes(),before)

    def test_header_only_never_opens_verified_route(self):
        self.source()
        with patch.object(gg,"_hash_file",side_effect=AssertionError("payload hash")):
            r=A.header_preview(self.path)
            self.assertEqual(r["status"],"HOLD_HEADER_ONLY")
            self.assertFalse(r["range_access"])
            self.assertIsNone(r["source_sha256"]);self.assertIsNone(r["map_sha256"])
            with self.assertRaisesRegex(A.Hold,"HOLD_TRUSTED_DIGESTS"):
                A.Atlas(self.path,r["source_sha256"],r["map_sha256"])

    def test_wrong_trusted_source_digest(self):
        m=self.source()
        session=A.Atlas(self.path,"0"*64,m["map_sha256"])
        with self.assertRaisesRegex(A.Hold,"HOLD_MODEL_DIGEST"):
            session.__enter__()
        with self.assertRaisesRegex(A.Hold,"HOLD_CLOSED_SESSION"):
            session.receipt()

    def test_wrong_map_digest(self):
        m=self.source()
        with self.assertRaisesRegex(A.Hold,"HOLD_MAP_DIGEST"):
            with A.Atlas(self.path,m["source_sha256"],"0"*64):pass

    def test_rehashed_forged_macro_dependencies(self):
        m=self.source()
        for change in ("missing_dependency","missing_state","missing_node","duplicate_role"):
            d=json.loads(json.dumps(m))
            if change=="missing_dependency":d["macro"][1]["depends_on"]=[]
            elif change=="missing_state":d["macro"][1]["state_inputs"]=["position"]
            elif change=="missing_node":d["macro"].pop(2)
            else:d["macro"][1]["tensors"].append(d["macro"][1]["tensors"][0])
            d["map_sha256"]=A.canonical_digest({k:v for k,v in d.items() if k!="map_sha256"})
            with patch.object(mm,"_from_inspection",return_value=d):
                with self.assertRaisesRegex(A.Hold,"HOLD_MACRO_CONTRACT"):
                    with self.opened(d):pass

    def test_rehashed_forged_tensor_interval_shape_type(self):
        m=self.source()
        for field,value in (("file_offset",0),("shape",[32,9]),("type_id",8),("block_bytes",34),
                            ("bytes",2**63),("block_elements",1)):
            d=json.loads(json.dumps(m))
            d["tensors"]["token_embd.weight"][field]=value
            d["map_sha256"]=A.canonical_digest({k:v for k,v in d.items() if k!="map_sha256"})
            with patch.object(mm,"_from_inspection",return_value=d):
                with self.assertRaisesRegex(A.Hold,"HOLD_TENSOR_PROJECTION"):
                    with self.opened(d):pass

    def test_unknown_architecture_hold(self):
        m=self.source(arch="future",weights=[("tensor",(32,4),2)])
        with self.assertRaisesRegex(A.Hold,"HOLD_ARCHITECTURE"):
            with self.opened(m):pass

    def test_unknown_variant_or_shard_hold(self):
        for fields,code in (({"llama.expert_count":(4,4)},"HOLD_LLAMA_VARIANT"),
                            ({"split.count":(4,2)},"HOLD_SHARDED"),
                            ({"llama.vocab_size":(4,9)},"HOLD_VOCAB_DECLARATION")):
            m=self.source(fields=fields)
            with self.assertRaisesRegex(A.Hold,code):
                with self.opened(m):pass

    def test_incomplete_role_and_geometry_hold(self):
        for kw,code in (({"weights":dense()[:-1]},"HOLD_TENSOR_ROLES"),
                        ({"fields":{"llama.attention.head_count":(4,3)}},"HOLD_GEOMETRY"),
                        ({"weights":[("token_embd.weight",(32,9),2)]+dense()[1:]},"HOLD_TENSOR_LAYOUT")):
            m=self.source(**kw)
            with self.assertRaisesRegex(A.Hold,code):
                with self.opened(m):pass

    def test_known_format_but_unqualified_quant_hold(self):
        weights=[(n,s,3 if q==2 else q) for n,s,q in dense()]
        m=self.source(weights=weights)
        with self.assertRaisesRegex(A.Hold,"HOLD_TENSOR_LAYOUT"):
            with self.opened(m):pass

    def test_unprojected_asset_type_hold(self):
        # C13 validates STRING but does not retain its value in the report.
        # Avoid a secondary header parser: this explicit type is HOLD.
        m=self.source(fields={"general.type":(8,"model")})
        self.assertEqual(m["topology_status"],"STRUCTURAL_TEMPLATE")
        with self.assertRaisesRegex(A.Hold,"HOLD_GENERAL_TYPE_UNPROJECTED"):
            with self.opened(m):pass

    def test_invalid_source_bounds_and_types(self):
        for opts in ({"overlap":True},{"truncate":True},{"corrupt_offset":True},
                     {"weights":[("q",(32,),999)]},{"weights":[("q",(31,),2)]},
                     {"weights":[("q",(32,),2),("q",(32,),2)]}):
            fixture(self.path,**opts)
            with self.assertRaisesRegex(A.Hold,"HOLD_INVALID_SOURCE"):
                with A.Atlas(self.path,"a"*64,"b"*64):pass

    def test_typed_geometry_restriction(self):
        m=self.source()
        real=mm._parse_ann_header
        def wrong(stream,size):
            r=real(stream,size)
            r["metadata_fields"]["llama.block_count"]["type"]="INT32"
            return r
        with patch.object(mm,"_parse_ann_header",side_effect=wrong):
            with self.assertRaisesRegex(A.Hold,"HOLD_GEOMETRY_FIELD_TYPE"):
                with self.opened(m):pass

    def test_range_rejections_and_role_boundary(self):
        m=self.source()
        with self.opened(m) as a:
            for start,count in ((-1,1),(0,0),(7,2),(True,1),(0,1.0)):
                with self.assertRaises(A.Hold):a.rows("embed","token_embd.weight",start,count)
                with self.assertRaises(A.Hold):a.blocks("embed","token_embd.weight",start,count)
            with self.assertRaises(A.Hold):a.tensor("embed","output_norm.weight")
            with self.assertRaises(A.Hold):a.dependencies("missing")

    def test_forged_span_and_session_reuse(self):
        m=self.source()
        with self.opened(m) as a:
            s=a.blocks("embed","token_embd.weight",0,1)
            for forged in (replace(s,offset=0),replace(s,bytes=s.bytes+1),
                           replace(s,node="output_norm"),replace(s,map_sha256="0"*64),
                           replace(s,start_block=True),replace(s,session="foreign")):
                with self.assertRaises(A.Hold):a.read(forged)
        with self.opened(m) as b:
            with self.assertRaisesRegex(A.Hold,"HOLD_SPAN_IDENTITY"):b.read(s)

    def test_close_invalidates_lazy_spans(self):
        m=self.source()
        with self.opened(m) as a:
            spans=a.rows("embed","token_embd.weight",0,2)
            first=next(spans)
        with self.assertRaises(A.Hold):next(spans)
        with self.assertRaises(A.Hold):a.read(first)
        with self.assertRaises(A.Hold):a.__enter__()

    def test_path_identity_change_closes_session(self):
        m=self.source()
        with self.opened(m) as a:
            s=a.blocks("embed","token_embd.weight",0,1)
            with patch.object(gg,"_path_identity",return_value=(0,0,0,0,0)):
                with self.assertRaisesRegex(A.Hold,"HOLD_SOURCE_CHANGED"):a.read(s)
            with self.assertRaisesRegex(A.Hold,"HOLD_CLOSED_SESSION"):a.receipt()

    def test_mutation_detected_after_read_no_bytes_returned(self):
        m=self.source()
        with self.opened(m) as a:
            span=a.blocks("embed","token_embd.weight",0,1)
            real=gg._path_identity(self.path)
            with patch.object(gg,"_path_identity",side_effect=[real,real,(0,0,0,0,0)]):
                with self.assertRaisesRegex(A.Hold,"HOLD_READ_SOURCE_CHANGED"):a.read(span)
            with self.assertRaises(A.Hold):a.receipt()

    def test_header_only_forged_hash_cannot_be_authority(self):
        m=self.source();d=json.loads(json.dumps(m))
        d["fingerprint_status"]="HEADER_ONLY"
        d["map_sha256"]=A.canonical_digest({k:v for k,v in d.items() if k!="map_sha256"})
        with patch.object(mm,"_from_inspection",return_value=d):
            with self.assertRaisesRegex(A.Hold,"HOLD_MAP_IDENTITY"):
                with self.opened(d):pass

    def test_full_reverify_rejects_hash_change(self):
        m=self.source()
        with self.opened(m) as a:
            with patch.object(gg,"_hash_file",return_value="0"*64):
                with self.assertRaisesRegex(A.Hold,"HOLD_SOURCE_REVERIFY"):a.verify_current()
            with self.assertRaises(A.Hold):a.receipt()

    def test_real_mutation_between_sessions_rejected(self):
        m=self.source()
        with self.opened(m) as a:a.verify_current()
        with self.path.open("r+b") as f:f.seek(-1,2);f.write(b"x")
        with self.assertRaisesRegex(A.Hold,"HOLD_MODEL_DIGEST"):
            with self.opened(m):pass

    def test_large_sparse_lazy_metadata_and_read_cap(self):
        ff=131072
        weights=[(n,(32,ff) if n.endswith(("ffn_gate.weight","ffn_up.weight")) else
                   (ff,32) if n.endswith("ffn_down.weight") else s,q) for n,s,q in dense()]
        m=self.source(weights=weights,fields={"llama.feed_forward_length":(4,ff)},sparse=True)
        self.assertLess(len(json.dumps(m)),12000)
        with self.opened(m) as a:
            t=a.tensor("layer.0.ffn","blk.0.ffn_gate.weight")
            self.assertGreater(t.bytes,A.MAX_READ_BYTES)
            tracemalloc.start()
            try:
                spans=a.rows("layer.0.ffn",t.name,ff-mm.MAX_SPANS,mm.MAX_SPANS)
                self.assertIs(iter(spans),spans)
                first=next(spans)
                _,peak=tracemalloc.get_traced_memory()
            finally:tracemalloc.stop()
            self.assertLess(peak,256*1024)
            self.assertEqual(first.offset,t.offset+(ff-mm.MAX_SPANS)*18)
            end=next(a.rows("layer.0.ffn",t.name,ff-1,1))
            self.assertEqual(end.offset+end.bytes,t.offset+t.bytes)
            self.assertEqual(a.read(end),bytes(18))
            with self.assertRaises(A.Hold):a.rows("layer.0.ffn",t.name,0,mm.MAX_SPANS+1)
            span=a.blocks("layer.0.ffn",t.name,0,t.bytes//t.block_bytes)
            with self.assertRaisesRegex(A.Hold,"HOLD_SPAN_RANGE_OR_CAP"):a.read(span)
            print("G11_LAZY "+json.dumps({"fixture_file_bytes":self.path.stat().st_size,
                      "tensors":len(m["tensors"]),"macros":len(m["macro"]),
                      "map_json_bytes":len(json.dumps(m).encode("ascii")),
                      "row_count":ff,"requested_spans":mm.MAX_SPANS,"materialized_spans":1,
                      "range_construction_tracemalloc_peak":peak,
                      "read_cap_bytes":A.MAX_READ_BYTES},sort_keys=True),flush=True)

    def test_read_only_handle_not_writable(self):
        m=self.source()
        with self.opened(m) as a:
            self.assertEqual(a._stream.mode,"rb")
            with self.assertRaises(OSError):a._stream.write(b"x")


if __name__=="__main__":
    unittest.main()
