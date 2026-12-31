"""Cloud boundary tests only. Windows handle and ACL evidence requires Actions."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g21_independent_report as m
from g21_fixture_storage import Diagnostic, hd
from test_g21_policy_store import FixtureACL

ps = m.ps
VOLUME = "d"*64
SECRET = "private-serial-123"


def response(disks=1, physical=1, media="SSD"):
    return json.dumps(dict(disk_count=disks, physical_count=physical, media=media,
                           volume=SECRET, bus=SECRET)).encode()


class Discovery(unittest.TestCase):
    def setUp(self):
        self.parent = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.folder = self.parent/"candidate"
        self.folder.mkdir()

    def probe(self, output, native=VOLUME, root=VOLUME):
        diag = Diagnostic()
        cpu = json.dumps(dict(machine=SECRET, cpu=[dict(Name=SECRET)], gpu=[])).encode()
        original = hd.WindowsProbe.collect

        def collect(probe, folder, run):
            class WindowsFolder:
                drive = "D:"

                def __str__(self):
                    return str(folder)
            return original(probe, WindowsFolder(), run)

        with patch.object(hd.WindowsProbe, "collect", collect), \
                patch.object(hd,"command",side_effect=lambda n,a: cpu if n=="powershell.exe" else None), \
                patch.object(hd,"windows_volume",side_effect=[native,root]), \
                patch("shutil.which",return_value="powershell.exe" if output is not None else None), \
                patch("subprocess.run", side_effect=output if isinstance(output,Exception) else None,
                      return_value=SimpleNamespace(stdout=output)) as run:
            diag.collect(self.folder)
            self.assertEqual(run.call_count, int(output is not None))
            if run.called:
                cmd = run.call_args.args[0][-1]
                for part in ("Get-Volume","Get-Partition","Get-Disk","Get-PhysicalDisk","disk_count=","physical_count="):
                    self.assertEqual(cmd.count(part), 1)
                self.assertEqual(run.call_args.kwargs, dict(stdin=subprocess.DEVNULL, capture_output=True,
                                                           timeout=8, check=True))
        self.assertEqual(diag.result["storage_calls"], 1)
        for token in (SECRET,VOLUME,str(self.folder),"Get-Volume","UniqueId"):
            self.assertNotIn(token, json.dumps(diag.result))
        self.assertEqual(diag.eligibility()["decision"], "HOLD")
        return diag

    def test_command_states(self):
        for raw, label in ((None,"UNAVAILABLE"), (subprocess.TimeoutExpired(SECRET,8),"TIMEOUT"),
                           (subprocess.CalledProcessError(1,SECRET),"PROCESS_ERROR"),
                           (b"x"*(hd.MAX_OUTPUT+1),"OUTPUT_LIMIT"), (b" ","JSON_ABSENT"),
                           (b"{private-serial-123","JSON_INVALID")):
            with self.subTest(label=label):
                diag = self.probe(raw)
                self.assertEqual(diag.result["command"],label)
                self.assertEqual(diag.result["medium"],"UNKNOWN")
                diag.require_local_identity()

    def test_cardinalities(self):
        for d,p,disks,physical in ((0,0,"ZERO","ZERO"),(2,0,"MULTIPLE","ZERO"),
                                   (1,0,"ONE","ZERO"),(1,2,"ONE","MULTIPLE")):
            r = self.probe(response(d,p,None)).result
            self.assertEqual((r["disks"],r["physical"],r["medium"]), (disks,physical,"UNKNOWN"))

    def test_media(self):
        for media,label in (("SSD","SSD"),("HDD","HDD"),(None,"ABSENT"),(SECRET,"UNRECOGNIZED")):
            diag = self.probe(response(media=media))
            self.assertEqual(diag.result["media_type"],label)
            self.assertEqual(diag.result["medium"],media if label in ("SSD","HDD") else "UNKNOWN")
            diag.require_local_identity()

    def test_inconsistent_data(self):
        for raw in (response(2,1),response(1,0),response(True,1),response(-1,1)):
            with self.assertRaises(ValueError):
                self.probe(raw).require_local_identity()

    def test_no_native_proof(self):
        for native,root in ((None,VOLUME),(VOLUME,None),(VOLUME,"c"*64)):
            with self.assertRaises(ValueError):
                self.probe(response(),native,root).require_local_identity()

    def test_missing_identities(self):
        diag = self.probe(b"bad",None)
        self.assertFalse(diag.result["volume_identity"])
        diag.finish(dict(storage=dict(medium="UNKNOWN")),None)
        self.assertFalse(diag.result["cpu_identity"])
        with self.assertRaises(ValueError):
            diag.require_local_identity()

    def test_repeat_refused(self):
        diag = self.probe(response())
        with patch("subprocess.run") as run:
            self.assertIsNone(diag.run("powershell.exe", ["Get-Volume"]))
            run.assert_not_called()
        diag.finish(dict(storage=dict(medium="UNKNOWN")),None)
        self.assertEqual(diag.result["decision"],"HOLD")

    def test_product_guard_unchanged(self):
        for medium in ("HDD","UNKNOWN"):
            host = dict(cpu_hardware_sha256="b"*64,volume_sha256=VOLUME,storage=dict(medium=medium))
            with patch.object(hd,"discover",return_value=host), patch.object(hd,"windows_volume",return_value=VOLUME):
                with self.assertRaisesRegex(ValueError,"HOLD_POLICY_SSD"):
                    ps.require_ssd(self.folder,self.parent)


class Isolation(unittest.TestCase):
    def setUp(self):
        self.parent = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, G211R_HOST="github-hosted", GITHUB_RUN_ID="123",
            RUNNER_TEMP=str(self.parent), GITHUB_REF="refs/heads/the-impossible-dreams-about-me",
            GITHUB_REPOSITORY="AcoBenny/BCE-Studio", GITHUB_RUN_ATTEMPT="1"))
        self.enterContext(patch.object(ps,"PolicyACL",FixtureACL))
        self.enterContext(patch.object(m,"fixed_drive"))
        self.enterContext(patch.object(ps.Store,"__init__",side_effect=AssertionError))
        self.enterContext(patch.object(m.q.owner.pm,"PolicyMemory",side_effect=AssertionError))
        self.enterContext(patch.object(ps,"require_ssd",side_effect=AssertionError))
        self.scope = m.PrivateFixture()
        self.obj = m.Qualification()
        self.obj.diagnostic.result.update(storage_calls=1,command="JSON",disks="ONE",
            physical="ONE",media_type="HDD")
        self.obj.diagnostic.finish(dict(storage=dict(medium="HDD",identity_source="WINDOWS_NATIVE_GUID_SERIAL"),
                                        volume_sha256=VOLUME),VOLUME)

    def test_hdd_isolated(self):
        with patch.object(m,"exclusive_read") as check:
            self.obj.compare(self.scope)
            self.assertEqual(check.call_count,4)
        result = self.obj.results()
        self.assertEqual(result["REPORT_FIXTURE"]["decision"], "PASS_REPORT_FIXTURE_ONLY")
        self.assertEqual(result["PRODUCT_STORAGE_ELIGIBILITY"]["decision"], "HOLD")
        self.assertEqual(result["FULL_LIFECYCLE"]["decision"], "HOLD")
        self.assertNotIn(str(self.parent),json.dumps(result))

    def test_measured_even_with_recomputed_digest(self):
        for key,value in (("origin","MEASURED"),("authority",True),("test_only",1),
                          ("policy_promotion",True),("history",[])):
            body = {**m.q.fixture()["report"],key:value}
            with self.assertRaises(ValueError):
                self.scope.write(m.q.Visibility(),dict(report=body,sha256=ps.product.h.identity(body)),
                                 self.scope.control)
        self.assertFalse(list(self.scope.control.iterdir()))

    def test_product_destination(self):
        dest = self.parent/"G211R-retained-123"
        dest.mkdir()
        with self.assertRaises(ValueError):
            self.scope.write(m.q.Visibility(),m.q.fixture(),dest)
        self.assertFalse(list(dest.iterdir()))

    def test_product_parent(self):
        for name in ("G211R-policy-123","g211r-RETAINED-123-abc","policy"):
            folder = self.parent/name
            folder.mkdir()
            with patch.dict(os.environ, RUNNER_TEMP=str(folder)), self.assertRaises(ValueError):
                m.PrivateFixture()
            self.assertFalse(list(folder.iterdir()))

    def test_no_adoption(self):
        with self.assertRaises(FileExistsError):
            m.PrivateFixture()
        (self.scope.root/"history").mkdir()
        with self.assertRaises(ValueError):
            self.obj.compare(self.scope)
        self.assertEqual(self.obj.results()["REPORT_FIXTURE"]["decision"],"HOLD")

    def test_reparse(self):
        self.scope.control.rename(self.parent/"foreign")
        self.scope.control.symlink_to(self.parent/"foreign")
        with self.assertRaises(ValueError):
            self.obj.compare(self.scope)

    def test_hardlink(self):
        other = self.parent/"foreign"
        other.touch()
        os.link(other,self.scope.path/"foreign")
        with self.assertRaises(ValueError):
            self.obj.compare(self.scope)

    def test_unconfirmed_volume_no_writes(self):
        self.obj.diagnostic.result["native_match"] = False
        with self.assertRaises(ValueError):
            self.obj.compare(self.scope)
        self.assertFalse(list(self.scope.control.iterdir()))

    def test_handle_failure(self):
        with patch.object(m,"exclusive_read",side_effect=OSError(SECRET)), self.assertRaises(OSError):
            self.obj.compare(self.scope)
        self.assertEqual(self.obj.receipt()["decision"], "HOLD")
        self.assertNotIn(SECRET,json.dumps(self.obj.results()))


if __name__ == "__main__":
    unittest.main()
