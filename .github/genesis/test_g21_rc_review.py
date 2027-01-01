"""Offline pre-RC trust and control-plane deltas. No child launch or HTTP."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

import g21_rc_launcher as launcher
import g21_rc_session as session
from test_g21_rc_protocol import terminal


class Review(unittest.TestCase):
    def test_import_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"g21_rc_launcher.py").touch()
            launcher.import_tree(root)
            (root/"__pycache__").mkdir()
            with self.assertRaises(ValueError):
                launcher.import_tree(root)

    def test_shadow(self):
        for name in ("json.py","g21_rc_owner.pyd","g21_rc_plan.pyc","g21_rc_protocol"):
            with tempfile.TemporaryDirectory() as tmp:
                (Path(tmp)/name).touch()
                with self.assertRaises(ValueError):
                    launcher.import_tree(Path(tmp))

    def test_inherited_environment(self):
        env = session.owner_env(dict(SystemRoot="Windows",PATH="private",GITHUB_TOKEN="private",
                                     BCE_HARNESS_TOKEN="private",USERPROFILE="user",LOCALAPPDATA="local"))
        self.assertNotIn("private",json.dumps(env))
        self.assertEqual((env["USERPROFILE"],env["LOCALAPPDATA"]),("user","local"))
        self.assertIn("WindowsPowerShell",env["PATH"])

    def test_missing_is_not_null(self):
        row = dict(terminal(True),authority=False)
        with patch.object(session,"control_http",return_value=(200,row)):
            self.assertIsNone(session.terminal_plan(1,"a","b")["real_dispatches"])
            del row["real_dispatches"]
            with self.assertRaises(ValueError):
                session.terminal_plan(1,"a","b")

    def test_duplicate_control(self):
        conn = Mock()
        conn.getresponse.return_value.read.return_value = b'{"role":"a","role":"b"}'
        with patch.object(session.http.client,"HTTPConnection",return_value=conn):
            with self.assertRaises(ValueError):
                session.control_http(1,"GET","/v1/models")
        conn.close.assert_called_once()

    def test_bounds_before_spawn(self):
        with patch.object(session.subprocess,"Popen") as start:
            with self.assertRaises(ValueError):
                session.child_process(Path("/bundle"),"x"*9000,True,"private","pin",{})
            start.assert_not_called()
