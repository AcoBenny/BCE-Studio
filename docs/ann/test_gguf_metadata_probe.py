"""Focused metadata-only acquisition gates; no real HTTP or weight payload in tests."""
import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

import model_map as mm
import gguf_metadata_probe as probe
import gguf_inspector as gg
from test_model_map import fixture


class TestMetadataOnly(unittest.TestCase):
    def get_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"f.gguf"
            fixture(p,fields={"llama.vocab_size":(4,8)})
            raw=p.read_bytes()
            offset=mm.build_map(p,full_hash=False)["data_offset"]
            return raw,offset

    def test_exact_header_only_and_reused_inspector(self):
        raw,offset=self.get_bytes()
        ranges=[]
        def fetch(a,b):
            self.assertLess(b,offset)
            ranges.append((a,b))
            return raw[a:b+1]
        r,sc,ev=probe.scan_header(fetch,len(raw))
        self.assertEqual(ev["header_bytes"],offset)
        self.assertEqual(ev["tensor_payload_bytes"],0)
        self.assertEqual(sum(b-a+1 for a,b in ranges),offset)
        self.assertEqual(r["hash_status"],"HEADER_ONLY")
        self.assertEqual(sc["llama.embedding_length"],32)
        self.assertEqual(r["architecture_metadata"]["llama.vocab_size"],8)
        m=mm._from_inspection(r)
        self.assertEqual(m["topology_status"],"STRUCTURAL_TEMPLATE")
        self.assertIsNone(m["source_sha256"])
        self.assertIsNone(m["map_sha256"])
        self.assertEqual(m["runtime_status"],"NOT_ADMITTED")

    def test_actual_retained_metadata_macro_micro(self):
        evidence=json.loads(Path(__file__).with_name("real-gguf-metadata-evidence.json").read_text())
        r=evidence["inspection"];m=mm._from_inspection(r)
        self.assertEqual(m["topology_status"],"STRUCTURAL_TEMPLATE")
        self.assertEqual(m["runtime_status"],"NOT_ADMITTED")
        self.assertEqual(m["fingerprint_status"],"HEADER_ONLY")
        self.assertIsNone(m["source_sha256"]);self.assertIsNone(m["map_sha256"])
        self.assertEqual((len(m["macro"]),len(m["tensors"])),(63,272))
        # Reconstruct the historical pre-fix map body ONLY to compare its receipt.
        historical=dict(m)
        historical.pop("map_sha256")
        historical.update(source_sha256=evidence["source"]["linked_sha256"],
                          fingerprint_status="FULL_SHA256",topology_status="HOLD_LLAMA_VARIANT",macro=[])
        digest=hashlib.sha256(json.dumps(historical,sort_keys=True,separators=(",",":"),
                           ensure_ascii=True,allow_nan=False).encode("ascii")).hexdigest()
        self.assertEqual(digest,evidence["prior_comparison"]["prior_map_sha256"])
        seen=set();covered=set()
        for node in m["macro"]:
            self.assertTrue(set(node["depends_on"])<=seen)
            self.assertNotIn(node["id"],seen)
            seen.add(node["id"]);covered.update(node["tensors"])
        self.assertEqual(covered,set(m["tensors"]))
        for name,t in m["tensors"].items():
            total=t["bytes"]//t["block_bytes"]
            first,last=mm.block_range(m,name,0,1),mm.block_range(m,name,total-1,1)
            self.assertEqual(first["offset"],t["file_offset"])
            self.assertEqual(last["offset"]+last["bytes"],t["file_offset"]+t["bytes"])
            rows=math.prod(t["shape"][1:])
            first,last=(next(mm.row_ranges(m,name,0,1)),next(mm.row_ranges(m,name,rows-1,1)))
            self.assertEqual(first["offset"],t["file_offset"])
            self.assertEqual(last["offset"]+last["bytes"],t["file_offset"]+t["bytes"])
            self.assertGreaterEqual(t["file_offset"],m["data_offset"])
            self.assertLessEqual(t["file_offset"]+t["bytes"],m["file_bytes"])

    def test_header_cap_prevents_fallback(self):
        raw,_=self.get_bytes()
        ranges=[]
        def fetch(a,b):
            self.assertLess(b,128)
            ranges.append((a,b));return raw[a:b+1]
        with self.assertRaisesRegex(gg.InspectionError,"cap"):
            probe.scan_header(fetch,len(raw),cap=128)
        self.assertEqual(ranges,[(0,23)])

    def test_partial_response_rejects_full_before_body(self):
        client=probe.PinnedHFRange("a/b","1"*40,"test.gguf",1000,"2"*64)
        client.bound=True
        client.opener=MagicMock()
        resp=MagicMock(status=200,headers={"Content-Length":"1000"})
        client.opener.open.return_value.__enter__.return_value=resp
        with self.assertRaisesRegex(gg.InspectionError,"partial response"):
            client(0,23)
        resp.read.assert_not_called()

    def test_range_mismatch_and_unverified_identity(self):
        client=probe.PinnedHFRange("a/b","1"*40,"test.gguf",1000,"2"*64)
        client.opener=MagicMock()
        with self.assertRaisesRegex(gg.InspectionError,"unverified source"):
            client(0,23)
        client.opener.open.assert_not_called()
        client.bound=True
        resp=MagicMock(status=206,headers={"Content-Range":"bytes 0-23/999","Content-Length":"24"})
        client.opener.open.return_value.__enter__.return_value=resp
        with self.assertRaisesRegex(gg.InspectionError,"partial response"):
            client(0,23)
        resp.read.assert_not_called()

    def test_exact_range_and_etag_change(self):
        client=probe.PinnedHFRange("a/b","1"*40,"test.gguf",1000,"2"*64)
        client.bound=True
        client.opener=MagicMock()
        resp=MagicMock(status=206,headers={"Content-Range":"bytes 0-23/1000",
                           "Content-Length":"24","ETag":"stable"})
        resp.geturl.return_value="https://cdn.hf.co/temporary"
        resp.read.return_value=b"x"*24
        client.opener.open.return_value.__enter__.return_value=resp
        self.assertEqual(client(0,23),b"x"*24)
        resp.headers={"Content-Range":"bytes 24-31/1000","Content-Length":"8","ETag":"changed"}
        resp.read.reset_mock()
        with self.assertRaisesRegex(gg.InspectionError,"identity changed"):
            client(24,31)
        resp.read.assert_not_called()


if __name__=="__main__":
    unittest.main()
