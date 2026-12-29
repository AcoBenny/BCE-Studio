"""G12.1 focused tests: declared asset type and actual callback timer contract."""
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import sys
import atlas_adapter as A
import atlas_dynamic as D

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"ann"))
try:
    from test_model_map import fixture
finally:
    sys.path.pop(0)


class DeclaredTypeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"fixture.gguf"

    def map(self, field=None):
        fixture(self.path,fields={} if field is None else {"general.type":field})
        return A.mm.build_map(self.path)

    def opened(self,m,**kw):
        return A.Atlas(self.path,m["source_sha256"],m["map_sha256"],**kw)

    def test_exact_model_opt_in(self):
        m=self.map((8,"model"))
        with self.opened(m,project_declared_model=True) as a:
            self.assertEqual(a.receipt()["declared_type_projection"],"EXACT_MODEL_SAME_HELD_HEADER")
            self.assertEqual(a.receipt()["map_sha256"],m["map_sha256"])
            self.assertEqual(a.receipt()["runtime_status"],"NOT_ADMITTED")
            a.verify_current()

    def test_default_preserves_g11_hold(self):
        m=self.map((8,"model"))
        with self.assertRaisesRegex(A.Hold,"HOLD_GENERAL_TYPE_UNPROJECTED"):
            with self.opened(m): pass

    def test_no_inference_from_absent(self):
        m=self.map()
        with self.opened(m,project_declared_model=True) as a:
            self.assertNotIn("declared_type_projection",a.receipt())

    def test_other_values_hold(self):
        for v in ("adapter","unknown","MODEL","model ","","mmproj"):
            m=self.map((8,v))
            with self.subTest(v=v), self.assertRaisesRegex(A.Hold,"HOLD_GENERAL_TYPE_NOT_MODEL"):
                with self.opened(m,project_declared_model=True): pass

    def test_wrong_metadata_type_hold(self):
        with self.assertRaises(ValueError):
            self.map((4,1))

    def test_unprojected_value_hold(self):
        m=self.map((8,"model"))
        with patch.object(A,"_declared_model_type",return_value=None):
            with self.assertRaisesRegex(A.Hold,"HOLD_GENERAL_TYPE_UNPROJECTED"):
                with self.opened(m,project_declared_model=True): pass

    def test_same_file_digest_stays_required(self):
        m=self.map((8,"model"))
        with self.path.open("r+b") as f:
            f.seek(-1,2); f.write(b"x")
        with self.assertRaisesRegex(A.Hold,"HOLD_MODEL_DIGEST"):
            with self.opened(m,project_declared_model=True): pass

    def test_header_only_never_authority(self):
        self.map((8,"model"))
        r=A.header_preview(self.path)
        self.assertEqual(r["status"],"HOLD_HEADER_ONLY")
        self.assertIsNone(r["source_sha256"])

    def test_option_is_boolean(self):
        m=self.map((8,"model"))
        with self.assertRaisesRegex(A.Hold,"HOLD_DECLARED_TYPE_OPTION"):
            self.opened(m,project_declared_model="yes")


class MeasuredCallbackTests(unittest.TestCase):
    def test_actual_callback_body_timing(self):
        c=D._Collector();t=D._TimedCallbacks(c)
        t.phase("VERIFYING")
        t.activity({"step":"MODEL_SHA256","bytes_done":1,"bytes_total":2})
        r=t.receipt()
        self.assertEqual(r["handler_calls"],2)
        self.assertGreaterEqual(r["handler_wall_sum_ns"],r["handler_wall_max_ns"])
        self.assertEqual(r["scope"],"MEASURED_CALLBACK_BODY_WALL_SUM_NOT_E2E_DELTA")
        self.assertEqual(len(c.finish()[0]),2)

    def test_explicit_cap_is_narrow(self):
        b=D.Binding("1"*64,"2"*64,D.SERVER,"3"*64,"4"*64)
        for v in (True,2049,2048.0,1024,0):
            self.assertEqual(D.run_local_cpu(b,None,None,None,authorize=True,cap_mib=v)["status"],"HOLD_OBSERVER_CAP")

    def test_timer_threadsafe_bounded_collector(self):
        c=D._Collector();t=D._TimedCallbacks(c)
        def run():
            for _ in range(100): t.phase("VERIFYING")
        threads=[threading.Thread(target=run) for _ in range(4)]
        for th in threads: th.start()
        for th in threads: th.join()
        rows,drops,invalid=c.finish()
        self.assertEqual(t.receipt()["handler_calls"],400)
        self.assertEqual((len(rows),drops,invalid),(128,272,0))


if __name__=="__main__":
    unittest.main()
