"""Simulated Windows/Vulkan evidence: no model inference or device claims."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import alpha_pilot as a
import gpu_offload as vk
import hardware_governor as h
import product_controller as pc
import test_alpha22

ROW=dict(name="NVIDIA GeForce RTX 3070 Laptop GPU",driver="1",device_sha256="b"*64,
         bus="1",vram_total=8*h.GIB,vram_free=7*h.GIB)
REGISTRY=("  Vulkan0: Intel (8000 MiB, 5000 MiB free)\n  Vulkan1: "+ROW["name"]+
          " (8192 MiB, 6800 MiB free)\n").encode()
LOG=("load: using device Vulkan1 ("+ROW["name"]+") (id) - 6800 MiB free\n"
     "load_tensors: offloaded 2/3 layers to GPU\n"
     "load_tensors:      Vulkan1 model buffer size =     0.02 MiB\n")


class GPU(unittest.TestCase):
    def setUp(self):
        suite=test_alpha22.Recovery()
        self.addCleanup(suite.doCleanups)
        self.f=f=suite.flow(**{"gemma4."+k:(4,v) for k,v in {
            "block_count":2,"embedding_length":32,"attention.head_count":2,
            "attention.head_count_kv":1,"attention.key_length":16,"attention.value_length":16,
            "attention.key_length_swa":16,"attention.value_length_swa":16}.items()})
        self.archive=f.root/"vk.zip"
        self.archive.touch()
        self.log=LOG
        self.cmd=[]
        proc=a.SuspendedProcess
        def start(cmd,folder,env,log=None):
            self.cmd.append(cmd)
            if log:log.write_text(self.log)
            return proc(cmd,folder,env)
        f.patch(a,"SuspendedProcess",side_effect=start)
        f.patch(vk,"verify_dll")
        self.registry=f.patch(vk.subprocess,"run",return_value=SimpleNamespace(stdout=REGISTRY))
        self.sm=f.patch(vk.hd,"command",return_value=b"8.6")
        self.os=f.patch(vk.hd,"nvidia_metadata",return_value=[dict(ROW)])
        self.c=pc.Controller()
        self.addCleanup(self.c.close)
        self.c.config=dict(archive="cpu",models={"Rapid":f.path},work=f.root,policy=None)
        self.body=dict(prompt="raw",role="Rapid",authorize=True,device="GPU",gpu_archive=str(self.archive))

    def turn(self,**kw):
        t=self.c.generate(dict(self.body,**kw))
        self.assertIn("id",t,t)
        self.c.thread.join(3)
        return self.c.wait(t["id"],1)

    def test_auto_and_warm(self):
        for kind in ("COLD","WARM"):
            t=self.turn(persistent=True,device="AUTO",context_tokens=0)
            self.assertEqual(t["status"],"SESSION_COMPLETION_RESIDENT",t)
            self.assertEqual(t["load_kind"],kind)
            self.assertEqual(t["diagnostics"]["offload"]["layers"],2)
            self.assertEqual(t["device"],"HYBRID")
        self.assertEqual(len(self.cmd),1)
        cmd=self.cmd[0]
        self.assertEqual(cmd[cmd.index("--device")+1],"Vulkan1")
        self.assertEqual(cmd[cmd.index("--n-gpu-layers")+1],"2")
        self.assertEqual(cmd.count("f16"),2)
        self.assertEqual(self.c.stop()["release"],"OWNED_JOB_EXIT")

    def test_cold_no_cpu_retry(self):
        self.log=LOG.replace("2/3","0/3")
        t=self.turn()
        self.assertEqual(t.get("reason"),"HOLD_GPU_OFFLOAD_WITNESS",t)
        self.assertEqual(len(self.cmd),1)
        self.assertNotIn("/completion",self.f.events)
        self.assertEqual(t["release"],"OWNED_JOB_EXIT")

    def test_wrong_device(self):
        self.log=LOG.replace("Vulkan1","Vulkan0")
        self.assertEqual(self.turn()["reason"],"HOLD_GPU_DEVICE_WITNESS")
        self.assertNotIn("/completion",self.f.events)

    def test_absent_buffer(self):
        self.log=LOG.replace("0.02","0.00")
        self.assertEqual(self.turn()["reason"],"HOLD_GPU_BUFFER_WITNESS")
        self.assertNotIn("/completion",self.f.events)

    def test_no_driver_budget(self):
        self.registry.return_value.stdout=REGISTRY.replace(b"6800",b"8192")
        self.assertEqual(self.turn()["reason"],"HOLD_VULKAN_MEMORY")
        self.assertFalse(self.cmd)

    def test_gpu_pressure_on_warm(self):
        self.turn(persistent=True)
        self.os.return_value[0]["vram_free"]=100*h.MIB
        self.assertEqual(self.turn(persistent=True)["reason"],"HOLD_VRAM_RESERVE")
        self.assertEqual(self.f.events.count("/completion"),1)
        self.assertFalse(self.f.active)

    def test_device_switch_drains(self):
        self.turn(persistent=True)
        t=self.turn(persistent=True,device="CPU",gpu_archive="")
        self.assertEqual(t["load_kind"],"COLD")
        self.assertEqual(len(self.cmd),2)
        self.assertNotIn("--device",self.cmd[1])

    def test_duplicate_adapter(self):
        self.os.return_value=[ROW,ROW]
        self.assertEqual(self.turn()["reason"],"HOLD_GPU_INVENTORY")
        self.assertFalse(self.cmd)

    def test_partial_suffix(self):
        mapping=dict(file_bytes=7*h.GIB,tensors={"blk."+str(i)+".w":{"bytes":s*h.GIB}
                                                 for i,s in enumerate([1,2,3])})
        plan=vk.placement(mapping,dict(block_count=3),3*h.MIB,6*h.GIB)
        self.assertEqual(plan["offloaded"],1)
        self.assertEqual(plan["weight_bytes"],3*h.GIB)
        self.assertEqual(plan["kv_cpu_bytes"],2*h.MIB)
        self.assertLessEqual(plan["vram_need"],5*h.GIB)
        for kv,free in [(None,6*h.GIB),(3*h.MIB,4*h.GIB)]:
            with self.assertRaises(ValueError):
                vk.placement(mapping,dict(block_count=3),kv,free)

    def test_missing_archive(self):
        self.assertEqual(self.c.generate(dict(self.body,gpu_archive=""))["status"],
                         "HOLD_NO_ENGINE_GPU_ADMISSION")
        self.assertFalse(self.cmd)

    def test_require_sm86(self):
        self.sm.return_value=b"8.9"
        self.assertEqual(self.turn()["reason"],"HOLD_GPU_SM86")
        self.assertFalse(self.cmd)
