import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import product_discovery as d

class DiscoveryTests(unittest.TestCase):
    def test_candidates_no_execution(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/"sub").mkdir()
            (p/"sub"/"model.gguf").touch();(p/d.PINNED_NAME).touch()
            (p/"llama-server.exe").touch();(p/"private.txt").touch()
            r=d.discover(t)
            self.assertEqual({x["kind"] for x in r["candidates"]},{"GGUF","PINNED_ARCHIVE_CANDIDATE","OTHER_RUNTIME_HOLD"})
            self.assertEqual(r["real_dispatches"],0)
            self.assertTrue(all(x["status"]=="NOT_VALIDATED" for x in r["candidates"]))
    def test_bounds_and_empty(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(d.discover(t)["candidates"],[])
            for i in range(5):(Path(t)/f"{i}.gguf").touch()
            with patch.object(d,"MAX_ENTRIES",2):
                r=d.discover(t)
                self.assertEqual(r["status"],"DISCOVERY_PARTIAL")
                self.assertEqual(r["entries"],2)
    def test_bad_path(self):
        for v in ("relative","",None):
            with self.assertRaises(ValueError):d.discover(v)
    def test_link_skip(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/"x.gguf").touch()
            try:(p/"link.gguf").symlink_to(p/"x.gguf")
            except OSError:self.skipTest("symlink permission")
            r=d.discover(t)
            self.assertEqual(len(r["candidates"]),1)
            self.assertEqual(r["skipped"],1)

    def test_http_authenticated_discovery(self):
        import http.client, json, threading
        import product_server as ps
        with tempfile.TemporaryDirectory() as t:
            (Path(t)/"test.gguf").touch()
            server=ps.Server(token="fixture")
            worker=threading.Thread(target=server.serve_forever);worker.start()
            try:
                def post(auth):
                    c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
                    try:
                        headers={"Content-Type":"application/json"}
                        if auth:headers["Authorization"]="Bearer fixture"
                        c.request("POST","/api/discover",json.dumps({"root":t}),headers)
                        r=c.getresponse();return r.status,json.loads(r.read())
                    finally:c.close()
                self.assertEqual(post(False)[0],401)
                status,body=post(True)
                self.assertEqual(status,200)
                self.assertEqual(body["candidates"][0]["name"],"test.gguf")
                self.assertEqual(body["real_dispatches"],0)
            finally:server.shutdown();worker.join();server.server_close()
