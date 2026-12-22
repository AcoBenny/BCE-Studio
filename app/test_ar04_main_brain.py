"""AR04 exact source/HTTP integration; no models, build or Windows qualification."""
import contextlib
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import tempfile
import time
import unittest
from unittest.mock import patch

import launch
import start_center
import arena_fcr as fcr
import arena_service as routes
import arena_workspace
import second_brain as sb

def snapshot(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}

@contextlib.contextmanager
def center(workspace,create):
    label=next(k for k,v in start_center.MODES.items() if v==("fcr015",None))
    args=start_center.command_for({"mode":label,"workspace":str(workspace),"create":create})
    session=start_center.Session(args)
    try:
        kind,url=session.events.get(timeout=15)
        assert kind=="ready", (kind,url)
        port=int(re.search(r":(\d+)/",url)[1])
        conn=http.client.HTTPConnection("127.0.0.1",port,timeout=35)
        def req(path,body=None,token=None):
            headers={}
            if token:headers["X-BCE-Session"]=token
            if body is not None:
                headers.update({"Content-Type":"application/json","Origin":f"http://127.0.0.1:{port}"})
            conn.request("GET" if body is None else "POST",path,
                         None if body is None else json.dumps(body),headers)
            res=conn.getresponse()
            raw=res.read()
            return res.status,raw
        status,page=req("/")
        assert status==200 and b"Main Brain" in page
        token=re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"',page)[1].decode()
        def api(path,body=None,authenticated=True):
            status,raw=req(path,body,token if authenticated else None)
            return status,json.loads(raw)
        yield api
        conn.close()
    finally:
        session.stop()
        try:session.proc.wait(timeout=15)
        except Exception:
            session.proc.kill();session.proc.wait();raise
        finally:session.finish()
        assert session.proc.returncode==0

class AR04(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.w=Path(temp.name)/"workspace";self.w.mkdir()
        self.packet={"nodes":["a","b"],"edges":[["a","b"]],"facts":[
            {"node":"b","source":"lab-a","fact":"ready","revision":1,"sign":1}]}

    def test_real_main_brain_flow_and_reopen(self):
        # Actual existing R2 Store and a distinct C3 sentinel; no native binary run.
        _, Store, _=launch.verified_sources()
        with arena_workspace.session(self.w,protected=(launch.REPO,)) as p:
            with Store(p,None) as store:
                r2=sb.OwnedArena(store,p,arena_workspace.OWNER).state()["second_brain"]
        c3=self.w/"cognitive-memory.db";c3.write_bytes(b"untouched C3 sentinel")
        before=snapshot(self.w)
        with center(self.w,True) as api:
            self.assertEqual(api("/fcr-state",authenticated=False)[0],403)
            status,state=api("/fcr-state");self.assertEqual(status,200)
            initial=state["second_brain"];self.assertFalse(state["initialized"])
            def query(fact,ref):
                return api("/fcr/query",{"seeds":["a"],"fact":fact,"limit":128,"second_brain":ref})
            def imp(packet,ref,confirm=True):
                return api("/fcr/import",{"packet":packet,"confirm":confirm,"second_brain":ref})
            self.assertEqual(query("ready",initial)[0],400)
            self.assertEqual(imp(self.packet,r2)[0],400)
            self.assertEqual(imp(self.packet,initial,False)[0],400)
            bad={"facts":[{"node":"b","source":"","fact":"x","revision":1,"sign":1}]}
            self.assertEqual(imp(bad,initial)[0],400)
            self.assertEqual(imp({"machines":[]},initial)[0],400)
            self.assertEqual(api("/commit",{})[0],404)
            self.assertEqual(api("/converter/query",{})[0],404)
            status,receipt=imp(self.packet,initial);self.assertEqual(status,200)
            ref=receipt["second_brain"]
            self.assertNotEqual(ref["revision"],initial["revision"])
            self.assertIn("FCR015/studio.py:operate",receipt["handler"])
            self.assertEqual(imp(self.packet,initial)[0],400)
            status,out=query("ready",ref);self.assertEqual(status,200)
            self.assertEqual(out["result"]["status"],"supported")
            self.assertEqual(out["result"]["evidence"],[{"node":"b","source":"lab-a","fact":"ready","revision":1,"sign":1,"path":["a","b"]}])
            self.assertEqual(out["second_brain"],ref)
            status,out=query("unknown",ref);self.assertEqual(status,200)
            self.assertEqual(out["result"]["status"],"unknown")
            self.assertEqual(out["result"]["evidence"],[])
            status,out=imp({"facts":[{"node":"b","source":"lab-b","fact":"ready","revision":1,"sign":-1}]},ref)
            self.assertEqual(status,200);after=out["second_brain"]
            self.assertEqual(out["result"]["transaction_strategy"],"single-sqlite-transaction")
            status,out=query("ready",after);self.assertEqual(status,200)
            self.assertEqual(out["result"]["status"],"contradicted")
            self.assertEqual({e["sign"] for e in out["result"]["evidence"]},{-1,1})
            self.assertEqual(out["second_brain"],after)
        self.assertEqual({k:v for k,v in snapshot(self.w).items() if not k.startswith(fcr.NAME+"/")},before)
        disk=snapshot(self.w/fcr.NAME)
        with center(self.w,False) as api:
            self.assertEqual(api("/fcr-state")[1]["second_brain"],after)
            status,out=api("/fcr/query",{"seeds":["a"],"fact":"ready","limit":128,"second_brain":after})
            self.assertEqual(status,200);self.assertEqual(out["result"]["status"],"contradicted")
        self.assertEqual(snapshot(self.w/fcr.NAME),disk)

    def test_route_availability_and_pin_refusal(self):
        self.assertEqual(routes.require_route("fcr015"),fcr.BACKEND)
        self.assertIn(("fcr015",None),routes.selectable_modes().values())
        with patch.object(fcr,"ROOT",self.w):
            self.assertNotIn(("fcr015",None),routes.selectable_modes().values())
            with self.assertRaises(ValueError):routes.require_route("fcr015")
        with self.assertRaises(ValueError):routes.require_route("fcr015","native")

    def test_owner_lease_and_foreign_entry(self):
        with fcr.session(self.w,True) as a:
            with self.assertRaises(OSError):
                with fcr.session(self.w,False):pass
            with self.assertRaises(ValueError):sb.external_directory(a.owner.root)
            outsider=a.owner.root/"foreign.db";outsider.write_bytes(b"keep")
            with self.assertRaises(ValueError):a.state()
            self.assertEqual(outsider.read_bytes(),b"keep")
            outsider.unlink()
        with self.assertRaises(FileExistsError):
            with fcr.session(self.w,True):pass

    def test_worker_invalid_update_rollback(self):
        with fcr.session(self.w,True) as a:
            first=a.call("import",{"packet":self.packet,"confirm":True,"second_brain":a.state()["second_brain"]})
            ref=first["second_brain"]
            bad={"nodes":["new"],"edges":[["new","missing"]]}
            with self.assertRaises(ValueError):
                a.call("import",{"packet":bad,"confirm":True,"second_brain":ref})
            self.assertEqual(a.state()["second_brain"],ref)
            self.assertEqual(a.call("query",{"seeds":["a"],"fact":"ready","limit":128,"second_brain":ref})["result"]["status"],"supported")

if __name__=="__main__":unittest.main()
