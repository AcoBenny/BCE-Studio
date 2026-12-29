import struct
import unittest
from atlas_job_membership import MAX_MEMBERS, decode_ids

def buf(assigned,returned,ids,ptr=8):
    raw=bytearray(8+MAX_MEMBERS*ptr)
    struct.pack_into("<II",raw,0,assigned,returned)
    struct.pack_into("<"+("Q" if ptr==8 else "I")*len(ids),raw,8,*ids)
    return bytes(raw)

class MembershipTests(unittest.TestCase):
    def test_exact_native_list(self):
        self.assertEqual(decode_ids(buf(2,2,[12,15]),8),[12,15])
        self.assertEqual(decode_ids(buf(1,1,[13],4),4),[13])
        self.assertEqual(decode_ids(buf(0,0,[]),8),[])
    def test_reject_incomplete(self):
        with self.assertRaises(ValueError):decode_ids(buf(2,1,[12]),8)
    def test_reject_duplicate_and_zero(self):
        for ids in ([12,12],[0,13]):
            with self.subTest(ids=ids),self.assertRaises(ValueError):decode_ids(buf(2,2,ids),8)
    def test_reject_out_of_bound_and_bad_buffer(self):
        with self.assertRaises(ValueError):decode_ids(buf(MAX_MEMBERS+1,MAX_MEMBERS+1,[]),8)
        with self.assertRaises(ValueError):decode_ids(b"\0"*12,8)
    def test_reject_oversized_pid(self):
        with self.assertRaises(ValueError):decode_ids(buf(1,1,[2**40]),8)

if __name__=="__main__":unittest.main()
