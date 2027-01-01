"""Cloud-only tests at the existing discovery boundary. No native claims."""
import json
from types import ModuleType, SimpleNamespace
import re
from unittest.mock import patch

import g21_cim_delta as delta
import g21_portable_qualification as q
import g21_rc_session as session
from test_g21_portable_store import PortableBase, ps
from test_g21_policy_store import repo, service


def typed(code, label):
    return dict(state="UINT16",code=code,label=label)


class Cim(PortableBase):
    def setUp(self):
        super().setUp()
        self.previous = delta.parent.recipe.probe((repo/delta.HD).read_bytes())
        self.hd = self.module(delta.probe(self.previous))
        self.enterContext(patch.object(ps.product,"hd",self.hd))

    @staticmethod
    def module(raw):
        hd = ModuleType("discovery")
        exec(compile(raw,delta.HD,"exec"),vars(hd))
        return hd

    def test_numeric_limitation_and_binding(self):
        prior = self.module(self.previous)
        def run(*a):
            return b'{"media":"4"}'
        with patch.object(prior,"windows_volume",return_value="a"*64):
            row = prior.WindowsProbe().collect(SimpleNamespace(drive="C:"),run)
        self.assertEqual(row["storage"]["medium"],"UNKNOWN")
        script = self.hd.STORAGE
        self.assertEqual(script.count("Storage\\Get-PhysicalDisk"),1)
        self.assertEqual(re.findall(r"mark '([A-Z][+-];)'",script),
                         [m.decode() for m in q.FRAMES[1:]])
        for part in ("$p.Count -ne 1","Microsoft.Management.Infrastructure.CimInstance",
                     "MSFT_PhysicalDisk",r"root\Microsoft\Windows\Storage",
                     "$p[0].CimInstanceProperties['MediaType']","::UInt16","$prop.Value -is [UInt16]",
                     "$label=[string]$p[0].MediaType","code=$prop.Value"):
            self.assertIn(part,script)
        self.assertNotIn("[UInt16]$",script)

    def test_closed_mapping(self):
        for code,label,name in ((0,"Unspecified","UNSPECIFIED"),(3,"HDD","HDD"),
                                (4,"SSD","SSD"),(5,"SCM","SCM"),(65535,"65535","OTHER")):
            for text in (str(code),label):
                self.assertEqual(self.hd.cim_medium(typed(code,text)),name)
        for media in ("SSD","4",4,False,{},{"state":"UINT16","code":4},
                      typed("4","SSD"),typed(4.0,"4"),typed(True,"1"),
                      typed(65536,"SSD"),typed(-1,"4"),dict(typed(4,"SSD"),extra=True)):
            self.assertEqual(self.hd.cim_medium(media),"INVALID_TYPE")
        for media in (typed(4,"HDD"),typed(0,"SSD"),typed(4,4),typed(3,"4"),
                      typed(4,"04"),typed(4," SSD"),typed(4,"private"),typed(4,None)):
            self.assertEqual(self.hd.cim_medium(media),"CONFLICT")
        for media in (None,dict(state="MISSING")):
            self.assertEqual(self.hd.cim_medium(media),"MISSING")

    def exercise(self, media, expected, other_volume=False):
        import g21_portable_scope as scope
        hd = self.hd
        collect = hd.WindowsProbe.collect
        def probe(obj,folder,run):
            return collect(obj,SimpleNamespace(drive="C:"),run)
        def windows_volume(folder):
            return ("d" if folder==self.model.parent and other_volume else "c")*64
        calls = []
        def run(args,**kw):
            disk = "Get-Volume -FilePath" in args[-1]
            calls.append(disk)
            self.assertTrue(0<kw["timeout"]<=(30 if disk else 8))
            if not disk:
                return SimpleNamespace(stdout=b'{"cpu":[{"Name":"private"}],"machine":"private","gpu":[]}')
            return SimpleNamespace(stdout=json.dumps(dict(media=media)).encode(),stderr=b"".join(q.FRAMES[1:]))
        for obj,key,value in ((hd.WindowsProbe,"collect",probe),(hd,"windows_volume",windows_volume),
                (hd.platform,"system",lambda:"Windows"),(hd,"system_probe",lambda disk:("system",{})),
                (hd.subprocess,"run",run)):
            self.enterContext(patch.object(obj,key,value))
        self.enterContext(patch.dict(hd.discover.__kwdefaults__,resources=lambda p:dict(ram_total=100)))
        target = scope.Scope()
        self.addCleanup(target.close)
        passed = expected=="SSD" and not other_volume
        with q.setup_trace(service,target,self.model) as observer:
            if passed:
                target.open(self.package,self.model)
            else:
                with self.assertRaisesRegex(ValueError,"HOLD_POLICY_SSD"):
                    target.open(self.package,self.model)
                self.assertFalse(target.root.exists())
        self.assertEqual(calls,[False,True])
        self.assertEqual(observer.progress,(20,False))
        row = session.sanitized(observer.receipt())
        self.assertEqual(row["command"],expected)
        self.assertEqual(row["first_failure"],"NONE" if passed else "native_match" if other_volume else "medium")
        self.assertEqual(q.admission(row),"SSD_SAME_VOLUME" if passed else "HOLD")
        self.assertNotIn("private",json.dumps(row))

    def test_ssd(self):
        self.exercise(typed(4,"4"),"SSD")

    def test_different_volume(self):
        self.exercise(typed(4,"SSD"),"SSD",True)

    def test_refusals(self):
        for media,reason in ((typed(0,"Unspecified"),"UNSPECIFIED"),(typed(3,"3"),"HDD"),
                             (typed(5,"SCM"),"SCM"),(typed(8,"8"),"OTHER"),("4","INVALID_TYPE"),
                             ("SSD","INVALID_TYPE"),(None,"MISSING"),(typed(4,"private"),"CONFLICT")):
            with self.subTest(reason=reason):
                case = Cim()
                try:
                    case.setUp()
                    case.exercise(media,reason)
                finally:
                    case.doCleanups()
