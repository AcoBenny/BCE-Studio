"""New B02 source/HTTP integration; real reference engine, disposable workspaces."""
import contextlib
import hashlib
import http.client
import json
import os
from pathlib import Path
import queue
import re
import signal
import subprocess
import sys
import tempfile
import threading
import unittest

APP = Path(__file__).resolve().parents[1]
LAUNCH = APP / "launch.py"
ROOT = APP.parent
TOKEN = re.compile(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"')


class Server:
    def __init__(self, data):
        self.proc = subprocess.Popen([sys.executable, "-I", "-B", str(LAUNCH),
            "--data", str(data), "--engine", "reference", "--no-browser", "--port", "0", "--supervised"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.lines = queue.Queue()
        def drain():
            for line in self.proc.stdout:
                self.lines.put(line)
            self.lines.put(None)
        self.reader = threading.Thread(target=drain, daemon=True)
        self.reader.start()
        self.port = None
        import time
        end = time.monotonic() + 15
        try:
            while time.monotonic() < end:
                line = self.lines.get(timeout=max(.01, end-time.monotonic()))
                if line is None:
                    raise RuntimeError("Arena exited before readiness")
                m = re.fullmatch(r"BCE READY http://127\.0\.0\.1:(\d+)/\s*", line)
                if m:
                    self.port = int(m[1])
                    return
            raise RuntimeError("readiness timeout")
        except BaseException:
            self.stop(abrupt=True)
            raise

    def stop(self, abrupt=False):
        if self.proc.poll() is None:
            if abrupt:
                self.proc.kill()
            else:
                self.proc.stdin.close()
            try:
                self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=5)
                raise
        self.reader.join(2)
        if not self.proc.stdin.closed: self.proc.stdin.close()
        self.proc.stdout.close()

    def call(self, path, *, token=None, data=None, headers=None):
        h = dict(headers or {})
        if token:
            h["X-BCE-Session"] = token
        if data is not None:
            h.update({"Origin": "http://127.0.0.1:%d" % self.port,
                      "Content-Type": "application/json"})
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.request("GET" if data is None else "POST", path,
                         None if data is None else json.dumps(data), h)
            r = conn.getresponse(); return r.status, r.read(), dict(r.getheaders())
        finally:
            conn.close()

    def page(self, path):
        code, raw, heads = self.call(path)
        assert code == 200 and TOKEN.search(raw) and "default-src 'none'" in heads["Content-Security-Policy"], (path, code)
        return TOKEN.search(raw)[1].decode()


class ArenaIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name)
        (self.data / "keep.txt").write_text("owner data")
        self.child = self.data / "arena-v1"

    @contextlib.contextmanager
    def serving(self, abrupt=False):
        s = Server(self.data)
        try:
            yield s
        finally:
            s.stop(abrupt)

    def json_call(self, s, path, token=None, data=None, status=200):
        code, raw, _ = s.call(path, token=token, data=data)
        self.assertEqual(code, status, (path, raw[:400]))
        return json.loads(raw)

    def populate(self, s, token):
        data = {"source": "B02 synthetic owned graph", "facts": [
            ["edge", "alpha", "beta"], ["edge", "beta", "gamma"]],
            "rules": ["reach-direct", "reach-recursive"]}
        p = self.json_call(s, "/preview", token, data)
        return self.json_call(s, "/commit", token,
                              {"data": data, "digest": p["digest"], "rights": True})["revision"]

    def test_ui_routes_real_engine_storage_and_restart(self):
        with self.serving() as s:
            tokens = {p: s.page(p) for p in ("/", "/evolution", "/cognition", "/imagination", "/plasticity")}
            info = self.json_call(s, "/arena-info")
            self.assertEqual(info["mode"], "explicit-symbolic")
            self.assertFalse(info["converter"])
            for p in ("/studio.js", "/evolution.js", "/cognition.js", "/imagination.js", "/plasticity.js"):
                code, raw, _ = s.call(p)
                self.assertEqual(code, 200)
                self.assertIn(b"theme-switch", raw)
                self.assertIn(b"arena-mode", raw)
            rev = self.populate(s, tokens["/"])
            query = self.json_call(s, "/query", tokens["/"], ["reach", "alpha", "gamma"])
            self.assertTrue(query["verified"])
            self.assertEqual(query["matches"], [["reach", "alpha", "gamma"]])
            self.assertEqual(query["revision"], rev)
            page = self.json_call(s, "/page", tokens["/cognition"],
                    {"revision": rev, "path": [], "tags": [], "after": 0, "limit": 16})
            self.assertEqual(page["total"], 4)
            self.assertEqual(self.json_call(s, "/plasticity-state", tokens["/plasticity"])["revision"], rev)
            self.assertEqual(self.json_call(s, "/history", tokens["/evolution"])[0]["revision"], rev)
            state = self.json_call(s, "/state", tokens["/"])
            self.assertEqual(state["active"], 4)
            before_handle=state["second_brain"]
            self.assertEqual(before_handle["namespace"],"arena-r2")
            self.assertEqual(before_handle["revision"],rev)
        with self.serving() as s:
            state = self.json_call(s, "/state", s.page("/"))
            self.assertEqual(state["revision"], rev)
            self.assertEqual(state["active"], 4)
            self.assertEqual(state["second_brain"],before_handle)
        self.assertEqual((self.data / "keep.txt").read_text(), "owner data")

    def test_hypothetical_isolation_real_service(self):
        with self.serving() as s:
            token = s.page("/")
            rev = self.populate(s, token)
            db = self.child / ("rev-" + rev) / "store.db"
            before = hashlib.sha256(db.read_bytes()).hexdigest()
            result = self.json_call(s, "/imagine", s.page("/imagination"), {
                "revision": rev, "goal": ["reach", "alpha", "?v"],
                "scenarios": [{"name": "newedge", "steps": [
                    {"old": None, "new": ["edge", "gamma", "delta"], "requires": []}]}]})
            self.assertTrue(result["base_unchanged"])
            self.assertTrue(result["scenarios"][0]["result"]["verified"])
            self.assertIn(["reach", "alpha", "delta"], result["scenarios"][0]["result"]["matches"])
            self.assertEqual((self.child / "CURRENT").read_text().strip(), rev)
            self.assertEqual(hashlib.sha256(db.read_bytes()).hexdigest(), before)

    def test_scope_and_session_denials(self):
        with self.serving() as s:
            root = s.page("/")
            rev = self.json_call(s, "/state", root)["revision"]
            for route in ("/convert", "/profile/restore", "/api/chat"):
                self.json_call(s, route, root, {}, 404)
            self.assertNotEqual(s.call("/state")[0], 200)
            self.assertEqual(s.call("/arena-info", headers={"Host": "invalid.local"})[0], 403)
            self.assertEqual(self.json_call(s, "/state", root)["revision"], rev)

    def test_abrupt_exit_recovery_and_exclusive_writer(self):
        with self.serving(abrupt=True) as s:
            rev = self.populate(s, s.page("/"))
            blocked = subprocess.run([sys.executable, "-I", "-B", str(LAUNCH),
                "--data", str(self.data), "--engine", "reference", "--no-browser"],
                capture_output=True, text=True, timeout=15)
            self.assertNotEqual(blocked.returncode, 0)
            self.assertNotIn("BCE READY", blocked.stdout)
        self.assertTrue((self.child / ".arena-session").exists())
        self.assertTrue((self.child / "writer.lock").exists())
        with self.serving() as s:
            self.assertEqual(self.json_call(s, "/state", s.page("/"))["revision"], rev)
        self.assertFalse((self.child / "writer.lock").exists())
        self.assertFalse((self.child / ".arena-session").exists())

    def test_unowned_workspace_refusal(self):
        self.child.mkdir()
        (self.child / "foreign").write_text("foreign")
        p = subprocess.run([sys.executable, "-I", "-B", str(LAUNCH),
             "--data", str(self.data), "--engine", "reference", "--no-browser"],
             capture_output=True, text=True, timeout=15)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual((self.child / "foreign").read_text(), "foreign")
        self.assertFalse((self.child / "CURRENT").exists())

    def test_installed_source_layout_and_pin_tamper(self):
        sys.path.insert(0, str(ROOT / "research" / "mb2-neural" / "c25"))
        import assembly
        with tempfile.TemporaryDirectory() as tmp:
            payload = Path(tmp)
            roles = assembly.attach_arena_application(payload, ROOT)
            roles.update(assembly.attach_arena_installer(payload))
            self.assertIn("app/launch.py", roles)
            self.assertIn("installer/installer_cli.py", roles)
            launch = payload / "app" / "launch.py"
            isolated = subprocess.run([sys.executable, "-I", "-B", str(launch),
                "--selftest", "--engine", "reference", "--no-browser"],
                capture_output=True, text=True, timeout=15)
            self.assertEqual(isolated.returncode, 0, isolated.stderr)
            # Changed pinned input must be rejected before creating a data store.
            changed = payload / "app" / "BCE-023" / "theme.js"
            changed.write_bytes(changed.read_bytes() + b" ")
            failed = subprocess.run([sys.executable, "-I", "-B", str(launch),
                "--data", str(self.data), "--engine", "reference", "--no-browser"],
                capture_output=True, text=True, timeout=15)
            self.assertNotEqual(failed.returncode, 0)
            self.assertFalse(self.child.exists())
            self.assertNotIn("BCE READY", failed.stdout)

    def test_selftest_cannot_target_owner_workspace(self):
        p = subprocess.run([sys.executable, "-I", "-B", str(LAUNCH),
            "--selftest", "--data", str(self.data), "--engine", "reference"],
            capture_output=True, text=True, timeout=15)
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse(self.child.exists())
        isolated = subprocess.run([sys.executable, "-I", "-B", str(LAUNCH),
            "--selftest", "--engine", "reference", "--no-browser"],
            capture_output=True, text=True, timeout=15)
        self.assertEqual(isolated.returncode, 0, isolated.stderr)
        self.assertIn("BCE SELFTEST", isolated.stdout)
        self.assertFalse(self.child.exists())

    @unittest.skipIf((APP / ("engine.exe" if os.name == "nt" else "engine")).exists(),
                     "source no-engine fixture requires absent native binary")
    def test_native_missing_no_fallback_or_workspace_mutation(self):
        p = subprocess.run([sys.executable, "-I", "-B", str(LAUNCH),
            "--data", str(self.data), "--engine", "native", "--no-browser"],
            capture_output=True, text=True, timeout=15)
        self.assertNotEqual(p.returncode, 0)
        self.assertNotIn("BCE READY", p.stdout)
        self.assertFalse(self.child.exists())


if __name__ == "__main__":
    unittest.main()
