import unittest
from atlas_detached_launcher import only_flag_changed, BEFORE, AFTER, single_live_row, empty_row, accepted_membership
from types import SimpleNamespace

class LauncherTests(unittest.TestCase):
    def row(self):
        return dict(status="NATIVE_LIST_OBSERVED", owned_pid=42,list_stable=True,active_before=1,active_after=1,
                    listed_pids=[42],listed_after=[42],members=[dict(pid=42,owned_pid=True,status="HANDLE_VERIFIED",state="LIVE")])
    def test_flag_only(self):
        self.assertTrue(only_flag_changed("call("+BEFORE+")","call("+AFTER+")"))
        self.assertFalse(only_flag_changed("call("+BEFORE+")","other("+AFTER+")"))
        self.assertFalse(only_flag_changed("call("+BEFORE+")","call("+AFTER+"|0x01000000)"))
    def test_exact_member(self):
        r=self.row();self.assertTrue(single_live_row(r))
        r["active_after"]=2;self.assertFalse(single_live_row(r))
    def test_extra_and_unknown_rejected(self):
        r=self.row();r["listed_pids"]=[42,43];self.assertFalse(single_live_row(r))
        r=self.row();r["members"][0]["status"]="UNVERIFIED";self.assertFalse(single_live_row(r))
    def test_limit_and_release(self):
        r=self.row();r.update(event="ORIGINAL_SAMPLE_RETURN")
        e=dict(status="NATIVE_LIST_OBSERVED",list_stable=True,active_before=0,active_after=0,
               listed_pids=[],listed_after=[],members=[],event="ORIGINAL_CLOSE_ENTRY")
        g=dict(event="ORIGINAL_REMAINING_FIT_ENTRY",active_one=True,exact_cap=True,private_in_cap=True,peak_in_cap=True)
        o=SimpleNamespace(membership=[r,e],omitted=0,errors=0,dropped=0,rows=[g])
        self.assertTrue(empty_row(e));self.assertTrue(accepted_membership(o))
        g["active_one"]=False;self.assertFalse(accepted_membership(o))
    def test_incomplete_receipt(self):
        o=SimpleNamespace(membership=[],omitted=0,errors=0,dropped=0,rows=[])
        self.assertFalse(accepted_membership(o))

if __name__=="__main__":unittest.main()
