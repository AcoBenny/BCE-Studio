"""Cloud fixtures at Windows API boundaries. No hardware commands, model or dispatch."""
import io
import json
from pathlib import Path
import subprocess
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_g21_policy_store as fixtures
import g21_integrated as run
import g21_stream_policy as sp
from g21_integrated import setup_observer as diag

service, ps = fixtures.service, sp.ps
hd = ps.product.hd
PRIVATE = "private-test-value"
VOLUME = "c"*64
NA = diag.NA


class Setup(unittest.TestCase):
    def exercise(self, *, media="SSD", cpu=True, volume=VOLUME, model=VOLUME,
                 output=None, path_fail=False, discovery_fail=False, writes=2, partial=False,
                 dirty=False, untrusted=False):
        discover, collect = hd.discover, hd.WindowsProbe.collect
        local = ps.product.local_path
        f = fixtures.Lifecycle()
        self.addCleanup(f.doCleanups)
        f.setUp()
        session, state = f.ws.parent,f.root/"state"
        calls = []
        native = []

        def windows_volume(folder):
            native.append(folder == f.root)
            if folder == f.root and isinstance(model,Exception):
                raise model
            return model if folder == f.root else volume

        def local_path(value,directory=False):
            if path_fail and directory:
                raise ValueError(PRIVATE)
            return local(value,directory)

        def probe(obj,folder,run):
            if discovery_fail == "collect":
                raise OSError(PRIVATE)
            return collect(obj,SimpleNamespace(drive="D:"),run)

        def command(args, **kw):
            self.assertEqual(kw["timeout"],8)
            storage = "Get-Volume -FilePath" in args[-1]
            calls.append(storage)
            if storage:
                if isinstance(output,Exception):
                    raise output
                data = output if output is not None else json.dumps(dict(media=media,bus=PRIVATE)).encode()
            else:
                data = json.dumps(dict(cpu=[dict(Name=PRIVATE)] if cpu else [],machine=PRIVATE,gpu=[])).encode()
            return SimpleNamespace(stdout=data)

        class ACL(fixtures.FixtureACL):
            def write(self,path,body):
                with path.open("xb") as file:
                    file.write(b"fixture")
                if partial and path.name == "owner.json":
                    raise OSError(PRIVATE)
                return self.identity(path)

        ctrl = sp.streaming_controller(service.e.Controller)
        for obj,key,value in (
            (hd,"discover",discover), (hd.WindowsProbe,"collect",probe),
            (hd,"windows_volume",windows_volume), (hd.platform,"system",lambda:"Windows"),
            (hd,"windows_cpu_fallback",lambda:(None,None)), (hd.subprocess,"run",command),
            (hd.shutil,"which",lambda n:n if n=="powershell.exe" and output!="missing" else None),
            (ps.product,"local_path",local_path), (service,"WindowsACL",ACL),
            (service.e,"Controller",ctrl), (sp,"protect_store",lambda s:None),
            (service.e.launch.membership,"MemberReader",lambda runtime:None),
            (sp,"send",lambda *a:None)):
            self.enterContext(patch.object(obj,key,value))
        self.enterContext(patch.dict(discover.__kwdefaults__,resources=lambda p:dict(ram_total=100)))
        if discovery_fail == "discover":
            self.enterContext(patch.object(hd.shutil,"disk_usage",side_effect=OSError(PRIVATE)))
        c = ctrl(workspace=f.ws)
        created = {}
        acl = ACL()
        with run.observer.watch(service,fixtures.repo,state) as full:
            previous = sys.gettrace()
            with run.witness.observe(service.e,lambda ok:None) as order:
                worker_trace = threading.gettrace()
                with diag.watch(service,ps,state) as witness:
                    seen = []
                    worker = threading.Thread(target=lambda:seen.append((sys.gettrace(),sys.getprofile())))
                    worker.start()
                    worker.join()
                    self.assertEqual(seen,[(worker_trace,None)])
                    self.assertIsNone(sys.getprofile())
                    try:
                        c.configure(f.body,persist=False)
                        for name in list(run.observer.CREDENTIALS)[:writes]:
                            created[name] = acl.write(session/name,{})
                    except (ValueError,OSError):
                        pass
                    if dirty:
                        (c.store.path/"foreign").touch()
                        (f.ws/"work"/"foreign").touch()
                    if untrusted:
                        (session/"owner.json").symlink_to(f.root/ps.MODEL)
                    cleaned = service.cleanup(acl,session,created,f.ws)
                self.assertIs(sys.gettrace(),previous)
        self.assertIsNone(sys.gettrace())
        self.assertIsNone(threading.gettrace())
        self.assertIsNone(threading.getprofile())
        row = witness.receipt()
        self.assertEqual(row["storage_calls"],int(discovery_fail != "collect"))
        self.assertEqual(calls.count(True),int(discovery_fail != "collect" and output != "missing"))
        self.assertLessEqual(calls.count(True),1)
        self.assertEqual(native.count(True),int(row["native_match"] != NA))
        records = {"G211R_STORE_SETUP":witness.stage}
        if len(created)==2:
            records["BCE_HARNESS_READY"] = {}
            self.assertEqual(run.cleanup.observation(full),("NONE",True))
        else:
            self.assertFalse(run.cleanup.observation(full)[1])
        records["BCE_HARNESS_EXIT"] = dict(status="HOLD",release="NOT_STARTED",cleanup="PASS" if cleaned else "HOLD_RESIDUAL")
        records["G211R_CLEANUP_OBSERVER"] = run.cleanup.bounded_trace(full)
        records["G211R_ORDER"] = order
        records["G211R_SETUP_DIAGNOSTIC"] = row
        self.row, self.stage, self.records = row,witness.stage,dict(records)
        result = run.setup_evidence(records)
        raw = json.dumps(result)
        for secret in (PRIVATE,VOLUME,str(f.root),session.name,"Get-Volume","powershell.exe","fixture"):
            self.assertNotIn(secret,raw)
        return result

    def test_ssd_bound_and_original_observers(self):
        r = self.exercise()
        self.assertEqual([r[k] for k in diag.GATES],["SSD","PRESENT","PRESENT","MATCH","BOUND"])
        self.assertEqual((r["first_failure"],r["ssd"],r["storage_calls"]),("NONE","RETURNED",1))
        self.assertIsNone(r["startup"])

    def test_hdd_and_precredential_cleanup(self):
        r = self.exercise(media="HDD")
        self.assertEqual([r[k] for k in diag.GATES],["HDD",NA,NA,NA,NA])
        self.assertEqual((r["first_failure"],r["ssd"]),("medium","RAISED"))
        s = r["startup"]
        self.assertEqual(s["credentials"],dict(api="NOT_CREATED",owner="NOT_CREATED"))
        self.assertEqual(set(s["directories"].values()),{"ABSENT"})
        self.assertEqual((s["cleanup"],s["store"],s["disposal"]),("RETURNED_TRUE","CREATED_EMPTY","WITHHELD"))

    def test_no_media(self):
        r = self.exercise(media=None)
        self.assertEqual((r["command"],r["medium"]),("MEDIA_ABSENT","UNKNOWN"))

    def test_unrecognized_media(self):
        self.assertEqual(self.exercise(media=PRIVATE)["command"],"MEDIA_UNRECOGNIZED")

    def test_timeout(self):
        r = self.exercise(output=subprocess.TimeoutExpired(PRIVATE,8))
        self.assertEqual((r["command"],r["first_failure"]),("TIMEOUT","medium"))

    def test_process_error(self):
        self.assertEqual(self.exercise(output=subprocess.CalledProcessError(2,PRIVATE))["command"],"PROCESS_ERROR")

    def test_absent_command(self):
        self.assertEqual(self.exercise(output="missing")["command"],"UNAVAILABLE")

    def test_empty_output(self):
        self.assertEqual(self.exercise(output=b"")["command"],"JSON_ABSENT")

    def test_oversize(self):
        self.assertEqual(self.exercise(output=b"x"*(hd.MAX_OUTPUT+1))["command"],"OUTPUT_LIMIT")

    def test_bad_json(self):
        self.assertEqual(self.exercise(output=PRIVATE.encode())["command"],"JSON_INVALID")

    def test_discovery_failure(self):
        r = self.exercise(discovery_fail="discover")
        self.assertEqual((r["first_failure"],r["medium"],r["storage_calls"]),("discovery",NA,1))

    def test_collection_normalized_unknown(self):
        r = self.exercise(discovery_fail="collect")
        self.assertEqual((r["first_failure"],r["medium"],r["storage_calls"]),("collect","UNKNOWN",0))

    def test_contradictory_attempt_before_ready(self):
        self.exercise(media="HDD")
        self.records["G211R_ORDER"]["attempts"] = 1
        with self.assertRaises(ValueError):
            run.setup_evidence(self.records)

    def test_cpu_missing(self):
        r = self.exercise(cpu=False)
        self.assertEqual([r[k] for k in diag.GATES],["SSD","ABSENT",NA,NA,NA])

    def test_volume_missing(self):
        r = self.exercise(volume=None)
        self.assertEqual([r[k] for k in diag.GATES],["SSD","PRESENT","ABSENT",NA,NA])

    def test_native_failed(self):
        r = self.exercise(model=OSError(PRIVATE))
        self.assertEqual((r["native_match"],r["local_path"]),("FAILED",NA))

    def test_native_unavailable(self):
        self.assertEqual(self.exercise(model=None)["native_match"],"UNAVAILABLE")

    def test_volume_mismatch(self):
        r = self.exercise(model="d"*64)
        self.assertEqual((r["native_match"],r["local_path"]),("DIFFERENT",NA))

    def test_failed_local_binding(self):
        r = self.exercise(path_fail=True)
        self.assertEqual((r["ssd"],r["native_match"],r["first_failure"]),("RETURNED","MATCH","local_path"))

    def test_one_created(self):
        r = self.exercise(writes=1)
        self.assertEqual(r["first_failure"],"credential_startup")
        self.assertEqual(r["startup"]["credentials"],dict(api="REMOVED",owner="NOT_CREATED"))

    def test_interrupted_second_write(self):
        s = self.exercise(partial=True)["startup"]
        self.assertEqual(s["credentials"],dict(api="REMOVED",owner="RESIDUAL"))
        self.assertEqual(s["directories"]["session"],"PRESENT")

    def test_foreign_entries(self):
        s = self.exercise(dirty=True,media="HDD")["startup"]
        self.assertEqual((s["store"],s["directories"]["work"]),("CONTAMINATED","PRESENT"))

    def test_untrusted_path(self):
        s = self.exercise(untrusted=True,media="HDD")["startup"]
        self.assertEqual(s["credentials"]["owner"],"UNKNOWN")

    def test_private_pipe_roundtrip(self):
        expected = self.exercise(media="HDD")
        lines = [name.encode()+b" "+run.probe.canonical(value)+b"\n" for name,value in self.records.items()]
        for raw in (lines,lines[:-1],lines+[lines[-1]]):
            received = {}
            run.collect(io.BytesIO(b"".join(raw)),received,run.Queue(),run.Queue(),run.Queue())
            if raw is lines:
                self.assertEqual(run.setup_evidence(received),expected)
            else:
                with self.assertRaises(ValueError):
                    run.setup_evidence(received)

    def test_bad_receipts(self):
        self.exercise(media="HDD")
        d = self.row
        for bad in (None, {}, dict(d,extra=PRIVATE),dict(d,storage_calls=True),dict(d,storage_calls=2),
                    dict(d,command="SSD"),dict(d,cpu_identity="ABSENT"),dict(d,ssd="RETURNED"),
                    dict(d,startup=None),dict(d,startup=dict(d["startup"],store=PRIVATE)),
                    dict(d,startup=dict(d["startup"],disposal="PASS"))):
            with self.assertRaises(ValueError):
                diag.bounded(bad,self.stage)
        with self.assertRaises(ValueError):
            run.setup_evidence(dict(self.records,G211R_STORE_SETUP="configured"))


if __name__ == "__main__":
    unittest.main()
