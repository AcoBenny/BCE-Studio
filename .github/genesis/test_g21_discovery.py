"""Generated code and real setup trace with a simulated process boundary only."""
import json
from pathlib import Path, PureWindowsPath
import re
import subprocess
from types import ModuleType, SimpleNamespace as NS
from unittest.mock import patch

import g21_discovery_delta as delta
import g21_portable_qualification as q
from test_g21_portable_store import PortableBase, ps
from test_g21_policy_store import service, repo


class Discovery(PortableBase):
    def setUp(self):
        super().setUp()
        self.hd = hd = ModuleType("discovery")
        exec(compile(delta.probe((repo/delta.HD).read_bytes()),delta.HD,"exec"),vars(hd))
        self.enterContext(patch.object(ps.product,"hd",hd))
        self.assertEqual(hd.STORAGE.count("@FOLDER@"),1)
        self.marks = b"".join(q.FRAMES[1:])

    def test_trust_and_association(self):
        hd = self.hd
        self.assertEqual(re.findall(r"mark '([A-Z][+-];)'",hd.STORAGE),
                         [f.decode() for f in q.FRAMES[1:]])
        for op in ("Get-Volume","Get-Partition","Get-Disk","Get-PhysicalDisk"):
            self.assertEqual(hd.STORAGE.count("Storage\\"+op),1)
        self.assertIn("Get-Volume -FilePath $path",hd.STORAGE)
        self.assertIn("[IO.Directory]::Exists($path)",hd.STORAGE)
        self.assertIn("$p.Count -ne 1",hd.STORAGE)
        self.assertIn("$_.UniqueId -eq $d[0].UniqueId",hd.STORAGE)
        self.assertIn("$PSHOME+'\\Modules\\Storage\\Storage.psd1'",hd.STORAGE)
        self.assertEqual(hd.PS_ENV,r"$env:PSModulePath=$PSHOME+'\Modules';")
        class Win(PureWindowsPath):
            def resolve(self,strict):
                return self
            def lstat(self):
                return NS(st_mode=0o100600 if self.suffix in (".exe",".psd1") else 0o40700,
                          st_file_attributes=1024 if self.name==bad else 0)
        def get(buf,length):
            buf.value = r"C:\Windows\System32"
            return len(buf.value)
        with patch.object(hd.C,"WinDLL",create=True,return_value=NS(GetSystemDirectoryW=get)), \
             patch.object(hd,"Path",Win), patch.dict(hd.os.environ,PATH="alien",PSModulePath="alien",TOKEN="private"):
            bad = None
            exe,opts = hd.system_probe(True)
            self.assertEqual(exe,r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
            self.assertEqual(opts["env"]["PSModulePath"],str(Win(exe).parent/"Modules"))
            self.assertNotIn("alien",str(opts))
            self.assertNotIn("TOKEN",opts["env"])
            for bad in ("System32","powershell.exe","Storage","Storage.psd1"):
                with self.assertRaises(OSError):
                    hd.system_probe(True)

    def test_prefix_only(self):
        for i in range(21):
            self.assertEqual(q.storage_prefix(b"".join(q.FRAMES[:i])),(i,False))
        for value in (b"I+;",b"S+;S+;",b"S+;private",b"x"*65):
            self.assertEqual(q.storage_prefix(value),(-1,False))
        for count in (True,21,-2,"private"):
            with self.assertRaises(ValueError):
                q.storage_report(count,False,"SSD")
        self.assertEqual(q.storage_report(0,False,"TIMEOUT")["entered"],"UNOBSERVED")

    def exercise(self,media,volume="c"*64):
        import g21_portable_scope as scope
        hd = self.hd
        collect = hd.WindowsProbe.collect
        def probe(obj,folder,run):
            return collect(obj,PureWindowsPath("C:/private ' path"),run)
        def windows_volume(folder):
            return volume if folder==self.model.parent else "c"*64
        calls = []
        def run(args,**kw):
            disk = "Get-Volume -FilePath" in args[-1]
            calls.append(disk)
            self.assertTrue(0<kw["timeout"]<=(30 if disk else 8))
            self.assertNotIn("private",args[-1])
            if not disk:
                return NS(stdout=b'{"cpu":[{"Name":"private"}],"machine":"private","gpu":[]}')
            if media=="timeout":
                raise subprocess.TimeoutExpired("private",30,stderr=self.marks[:24])
            if media=="ambiguous":
                raise subprocess.CalledProcessError(6,"private",stderr=self.marks[:45]+b"U!;")
            return NS(stdout=json.dumps(dict(media=media)).encode(),stderr=self.marks)

        for obj,key,value in ((hd.WindowsProbe,"collect",probe),(hd,"windows_volume",windows_volume),
                (hd.platform,"system",lambda:"Windows"),(hd,"system_probe",lambda disk:("system",{})),
                (hd.subprocess,"run",run)):
            self.enterContext(patch.object(obj,key,value))
        self.enterContext(patch.dict(hd.discover.__kwdefaults__,resources=lambda p:dict(ram_total=100)))
        target = scope.Scope()
        self.addCleanup(target.close)
        with q.setup_trace(service,target,self.model) as observer:
            if media=="SSD" and volume=="c"*64:
                target.open(self.package,self.model)
            else:
                with self.assertRaisesRegex(ValueError,"HOLD_POLICY_SSD"):
                    target.open(self.package,self.model)
        self.assertEqual(calls,[False,True])
        row = observer.receipt()
        report = q.storage_report(*observer.progress,row["command"])
        self.assertNotIn("private",json.dumps([report,row]))
        return row,report

    def test_timeout_partial_pipe(self):
        row,r = self.exercise("timeout")
        self.assertEqual((row["command"],row["medium"],row["native_match"]),("TIMEOUT","UNKNOWN","UNOBSERVED"))
        self.assertEqual((r["last_return"],r["entered"]),("get_volume","get_partition"))

    def test_ambiguous(self):
        row,r = self.exercise("ambiguous")
        self.assertEqual((r["rejected"],row["first_failure"]),("unique_id","medium"))

    def test_ssd(self):
        row,r = self.exercise("SSD")
        self.assertEqual((q.admission(row),r["frames"]),("SSD_SAME_VOLUME",20))

    def test_hdd(self):
        self.assertEqual(self.exercise("HDD")[0]["medium"],"HDD")

    def test_unrecognized(self):
        self.assertEqual(self.exercise("private")[0]["medium"],"UNKNOWN")

    def test_native_mismatch(self):
        self.assertEqual(self.exercise("SSD","d"*64)[0]["first_failure"],"native_match")
