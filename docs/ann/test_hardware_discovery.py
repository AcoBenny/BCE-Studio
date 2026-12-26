"""Portable contract checks with injected platform metadata; no physical GPU or inference."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import hardware_discovery as d
import hardware_governor as h
import navigator as n
import backend_bridge as b
import policy_memory as pm
from test_model_map import fixture


class HostProbe:
    def __init__(self, *, gpu=True, medium="SSD", host="host", driver="1"):
        self.gpu, self.medium, self.host, self.driver = gpu, medium, host, driver

    def collect(self, folder, run):
        return dict(cpu_model=["fixture CPU"],host_sha256=h.identity(self.host),
                    devices=[dict(device_sha256=h.identity("GPU"),name="fixture GPU",
                                  driver=self.driver,vram_total=None,vram_free=None)] if self.gpu else [],
                    storage=dict(medium=self.medium,volume_sha256=h.identity("volume")),
                    inventory_scope="FIXTURE")


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def report(self, probe=None, system="Linux", total=32, free=24, run=lambda *_:None):
        return d.discover(self.root,probe=probe or HostProbe(),system=system,run=run,
                          resources=lambda _:dict(ram_total=total*h.GIB,ram=free*h.GIB,origin="fixture"))

    def test_dynamic_sizes_and_platform_contract(self):
        for system,ram,free in (("Windows",8,5),("Linux",64,40),("Darwin",128,100)):
            with self.subTest(system=system):
                r = self.report(system=system,total=ram,free=free)
                self.assertEqual(r["ram"]["total_bytes"],ram*h.GIB)
                self.assertEqual(r["ram"]["available_bytes"],free*h.GIB)
                self.assertEqual(r["os"]["system"],system)
                self.assertEqual(r["identity_status"],"VISIBLE_METADATA_BOUND")
                self.assertEqual(r["engine_budget"],"UNKNOWN")
                self.assertEqual(r["admission"],"HOLD")

    def test_identity_change_and_free_does_not_invalidate(self):
        first = self.report()
        self.assertEqual(first["hardware_sha256"],self.report(free=12)["hardware_sha256"])
        for other in (self.report(total=64),self.report(HostProbe(driver="2")),
                      self.report(HostProbe(host="another")),self.report(HostProbe(gpu=False))):
            self.assertNotEqual(first["hardware_sha256"],other["hardware_sha256"])

    def test_unknown_inventory_no_identity(self):
        class Partial(HostProbe):
            def collect(self,folder,run):
                return dict(super().collect(folder,run),devices=None)
        r = self.report(Partial())
        self.assertIsNone(r["hardware_sha256"])
        self.assertEqual(r["identity_status"],"HOLD_PARTIAL_IDENTITY")

    def test_cpu_only_and_hdd(self):
        r = self.report(HostProbe(gpu=False,medium="HDD"))
        self.assertEqual(r["accelerators"]["platform_devices"],[])
        self.assertEqual(r["storage"]["medium"],"HDD")
        self.assertTrue(h.digest(r["hardware_sha256"]))

    def test_os_gpu_is_never_engine_qualification(self):
        raw = b"GPU-fixture, RTX fixture, 0000:01:00.0, 123, 24576, 22000\n"
        r = self.report(run=lambda *_:raw)
        gpu = r["accelerators"]["nvidia_metadata"][0]
        self.assertEqual(gpu["vram_total"],24*h.GIB)
        self.assertEqual(gpu["budget_scope"],"OS_ONLY")
        self.assertEqual(gpu["memory_kind"],"UNVERIFIED")
        self.assertTrue(all(v=="NOT_QUALIFIED" for v in r["accelerators"]["api_capabilities"].values()))

    def test_malformed_nvidia_output_rejected(self):
        for raw in (b"bad",b"u,n,b,d,8192,9000",b"u,n,b,d,0,0",b"u,n,b,d,8192,-1"):
            self.assertIsNone(d.nvidia_metadata(lambda *_:raw))

    def test_wrong_ram_free_unknown(self):
        self.assertIsNone(self.report(total=4,free=5)["ram"]["available_bytes"])

    def test_windows_metadata_adapter(self):
        class Folder:
            drive = "C:"
            def __str__(self):
                return "C:\\fixture'folder"
        responses = [dict(cpu=[dict(Name="CPU",ProcessorId="ignored")],
                          gpu=[dict(Name="GPU",PNPDeviceID="raw-pnp",DriverVersion="1")],machine="raw-machine"),
                     dict(volume="raw-volume",media="SSD",bus="NVMe")]
        cmds = []
        def run(name,args):
            cmds.append((name,args))
            return json.dumps(responses.pop(0)).encode()
        r = d.WindowsProbe().collect(Folder(),run)
        self.assertEqual(r["storage"]["medium"],"SSD")
        self.assertEqual(r["storage"]["transport"],"NVMe")
        self.assertTrue(h.digest(r["host_sha256"]))
        self.assertNotIn("raw-machine",json.dumps(r))
        self.assertNotIn("fixture'folder",cmds[1][1][-1])

    def test_windows_unknown_media_not_assumed(self):
        responses = [dict(cpu=[],gpu=[],machine="m"),dict(volume="v",media="Unspecified",bus="USB")]
        class Folder:
            drive="D:"
            def __str__(self): return "D:\\"
        r = d.WindowsProbe().collect(Folder(),lambda *_:json.dumps(responses.pop(0)).encode())
        self.assertEqual(r["storage"]["medium"],"UNKNOWN")

    def test_mac_probe_partial(self):
        def run(name,args):
            if name=="sysctl":
                return b"68719476736" if args[-1]=="hw.memsize" else b"Apple fixture"
            if name=="system_profiler":
                return b'{"SPDisplaysDataType":[{"sppci_model":"Apple GPU"}]}'
            return None
        r = d.MacProbe().collect(self.root,run)
        self.assertEqual(r["ram_total"],64*h.GIB)
        self.assertEqual(r["devices"][0]["memory_kind"],"UNKNOWN")
        self.assertIsNone(r["host_sha256"])

    def test_preflight_metadata_and_export(self):
        model = self.root/"model.gguf"
        fixture(model)
        report = self.root/"report.json"
        with patch.object(d,"discover",return_value=self.report()), contextlib.redirect_stdout(io.StringIO()):
            code = d.main(["--folder",str(self.root),"--model",str(model),"--output",str(report)])
            self.assertEqual(code,2)
            payload = json.loads(report.read_text())
            self.assertEqual(payload["checks"]["model"]["fingerprint_status"],"HEADER_ONLY")
            self.assertEqual(payload["policy_memory"],"SSD_SCOPE_ONLY")
            self.assertEqual(payload["real_dispatches"],0)
            original = report.read_bytes()
            d.main(["--folder",str(self.root),"--output",str(report)])
            self.assertEqual(report.read_bytes(),original)

    def test_runtime_identity_metadata_only(self):
        import hashlib
        f = self.root/"runtime"
        f.write_bytes(b"fixture")
        with patch.object(d,"discover",return_value=self.report()):
            r = d.preflight(self.root,runtime=f,runtime_sha256=hashlib.sha256(b"fixture").hexdigest(),
                            provider="LOCAL_GGUF")
            self.assertEqual(r["checks"]["runtime"]["status"],"METADATA_RUNTIME_MATCH")
            self.assertEqual(r["checks"]["runtime"]["backend_admission"],"NOT_ADMITTED")
            self.assertEqual(r["status"],"HOLD_REAL_BACKEND_NOT_QUALIFIED")
            bad = d.preflight(self.root,runtime=f,runtime_sha256="0"*64,provider="LOCAL_GGUF")
            self.assertEqual(bad["checks"]["runtime"]["status"],"HOLD_METADATA")

    def test_hybrid_selection_and_no_fallback(self):
        paths = n.fixture_paths(self.root)
        nav = n.Navigator(paths,self.root)
        r = nav.run(mode="hybrid",complexity="simple",allowed_routes=["Rapid-CPU"])
        self.assertEqual(r["status"],"SYNTHETIC_COMPLETE")
        self.assertEqual(r["route"],"Rapid-CPU")
        self.assertEqual(r["selection_mode"],"hybrid")
        self.assertEqual(nav.run(mode="hybrid",complexity="simple",allowed_routes=["Mediu-CPU"])["status"],
                         "HOLD_NO_ROUTE")
        with self.assertRaises(ValueError):
            nav.run(mode="hybrid",complexity="simple")
        with self.assertRaises(ValueError):
            nav.run(mode="auto",complexity="simple",allowed_routes=["Rapid-CPU"])

    def test_old_policy_cannot_be_used_with_new_hardware(self):
        paths = n.fixture_paths(self.root)
        nav = n.Navigator(paths,self.root)
        nav.run(mode="manual",role="Rapid",route="Rapid-CPU")
        plan = nav.governor.preview(complexity="simple",workload=nav.workload)["candidates"][0]
        sample = dict(nav.adapter.sample(),hardware_sha256="f"*64)
        with self.assertRaisesRegex(ValueError,"HARDWARE_OR_VOLUME_CHANGED"):
            nav.memory.lookup(plan,n.ORIGIN,sample)
        new = dict(plan,hardware_sha256="f"*64)
        self.assertEqual(nav.memory.lookup(new,n.ORIGIN,sample)["status"],"MISS")


if __name__ == "__main__":
    unittest.main()
