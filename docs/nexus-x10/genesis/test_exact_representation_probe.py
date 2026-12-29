"""G10 source-bound finite-machine, corruption and budget tests."""
from pathlib import Path
import tempfile
import unittest

import exact_representation_probe as P


class ExactRepresentationTests(unittest.TestCase):
    def assert_roundtrip(self,shape):
        raw=P.fixture(shape,128);label=shape+":128";trusted=P.identity(raw,label)
        for mode in P.MODES:
            blob,actual,receipt=P.prepare(raw,label,mode)
            self.assertEqual(P.decode_bound(blob,trusted,actual),raw)
            self.assertLessEqual(len(blob),P.HEADER.size+len(raw))
            self.assertEqual(receipt["fallback"],actual!=mode)
        return raw, trusted

    def test_random_exact(self):
        self.assert_roundtrip("random")

    def test_structured_exact_real_recipe(self):
        raw,trusted=self.assert_roundtrip("structured")
        b,actual,r=P.prepare(raw,"structured:128","recipe")
        self.assertEqual(actual,"recipe")
        self.assertEqual(r["tags"],{"C":64,"F":64})
        self.assertEqual(P.decode_bound(b,trusted,actual),raw)

    def test_unique_permutation_compact(self):
        raw,_=self.assert_roundtrip("unique")
        _,actual,r=P.prepare(raw,"unique:128","compact")
        self.assertEqual(actual,"compact")
        self.assertEqual(r["tags"],{"P":128})
        self.assertEqual(len(set(P.records(raw))),128)

    def test_shift_delta_exact(self):
        raw,_=self.assert_roundtrip("shift")
        _,actual,r=P.prepare(raw,"shift:128","delta")
        self.assertEqual(actual,"delta")
        self.assertLess(r["stored_payload_bytes"],len(raw))

    def test_repeated_rle_exact(self):
        raw,_=self.assert_roundtrip("repeat")
        _,actual,r=P.prepare(raw,"repeat:128","rle")
        self.assertEqual(actual,"rle")
        self.assertLess(r["stored_payload_bytes"],len(raw)//10)

    def test_expansion_fallback_before_dispatch(self):
        raw=P.fixture("random",128);trusted=P.identity(raw,"random:128")
        for mode in ("rle","delta","recipe"):
            blob,actual,receipt=P.prepare(raw,"random:128",mode)
            self.assertEqual(actual,"raw")
            self.assertTrue(receipt["fallback"])
            self.assertGreaterEqual(receipt["candidate_payload_bytes"],len(raw))
            with self.assertRaises(P.Hold):P.decode_bound(blob,trusted,mode)

    def test_corrupt_payload_and_truncation(self):
        raw=P.fixture("shift",128);label="shift:128";trusted=P.identity(raw,label)
        for m in P.MODES:
            blob,actual,_=P.prepare(raw,label,m)
            for bad in (blob[:-1],blob+b"X",blob[:-1]+bytes([blob[-1]^1])):
                with self.assertRaises(P.Hold):P.decode_bound(bad,trusted,actual)

    def test_rehashed_false_data_rejected(self):
        raw=P.fixture("random",128);label="random:128";trusted=P.identity(raw,label)
        blob,_,_=P.prepare(raw,label,"raw")
        payload=bytes([raw[0]^1])+raw[1:]
        head=list(P.HEADER.unpack_from(blob));head[-1]=P.sha(payload)
        with self.assertRaisesRegex(P.Hold,"source digest"):
            P.decode_bound(P.HEADER.pack(*head)+payload,trusted,"raw")

    def test_stale_revision_and_interface(self):
        raw=P.fixture("structured",128);trusted=P.identity(raw,"structured:128")
        blob,actual,_=P.prepare(raw,"structured:128","recipe")
        for other in (P.identity(raw,"changed:128"),P.identity(bytes([raw[0]^1])+raw[1:],"structured:128")):
            with self.assertRaisesRegex(P.Hold,"revision mismatch"):
                P.decode_bound(blob,other,actual)
        changed=list(trusted);changed[-1]=P.sha(b"different ordered interface")
        with self.assertRaises(P.Hold):P.decode_bound(blob,tuple(changed),actual)

    def test_rle_expansion_and_noncanonical(self):
        for bad in (b"\xff\x00",b"\x00\x00",b"\x10\x00\x11\x00",b"\x21\x08",b"\x21"):
            with self.assertRaises(P.Hold):P.decode_payload("rle",bad,1)

    def test_delta_padding_truncated_redundant(self):
        base=bytes(33)
        for bad in (base+b"\x00"*4,base+(1<<33).to_bytes(5,"little"),base+b"\x01\x00\x00\x00\x00\x00",
                    base+b"\x01\x00\x00\x00\x00"):
            with self.assertRaises(P.Hold):P.decode_payload("delta",bad,2)

    def test_program_domain_and_padding(self):
        raw=P.fixture("random",128)[:33];codec=P.import_codec()
        q,t=P.machine(raw)
        prog=codec.encode(b"T",[(q,3)]+[(x,3) for x in raw[1:]])
        for bad in (prog[:-1],prog+b"x",b"Z"+prog[1:],prog[:-1]+bytes([prog[-1]|128])):
            with self.assertRaises(ValueError):P.decode_payload("compact",bad,1)
        with self.assertRaises(P.Hold):P.decode_payload("recipe",prog,1)

    def test_source_domain_and_envelope(self):
        for raw in (b"",bytes(32),bytes([8])*33,bytes(P.MAX_RAW+33)):
            with self.assertRaises(P.Hold):P.prepare(raw,"test","raw")
        raw=bytes(33);trusted=P.identity(raw,"test")
        with self.assertRaises(P.Hold):P.decode_bound(bytes(P.HEADER.size+P.MAX_RAW+1),trusted,"raw")
        with self.assertRaises(P.Hold):P.decode_payload("rle",b"\x01\x00",P.MAX_RECORDS+1)

    def test_exclusive_output_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"result"
            P.exclusive(p,b"owned")
            with self.assertRaises(FileExistsError):P.exclusive(p,b"forged")
            self.assertEqual(p.read_bytes(),b"owned")


if __name__=="__main__":
    unittest.main()
