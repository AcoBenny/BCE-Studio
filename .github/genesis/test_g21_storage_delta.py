"""Exercise the actual generated probe with a recording subprocess boundary."""
import ast
import base64
import json
from pathlib import PureWindowsPath
import re
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import g21_storage_delta as delta


class StorageDeadline(unittest.TestCase):
    def setUp(self):
        source = (delta.parent.HERE.parents[1]/delta.HD).read_bytes()
        source = delta.parent.delta.change(source, b"timeout=8, check=True", delta.DEADLINE)
        tree = ast.parse(source)
        tree.body = [f for f in tree.body if getattr(f, "name", "") in
                     {"command", "parse_json", "WindowsProbe"}]
        self.proc = Mock()
        self.env = dict(base64=base64, json=json, re=re, MAX_OUTPUT=1024**2,
                        hashed=lambda value:None, windows_volume=lambda path:None,
                        windows_cpu_fallback=lambda:(None,None), shutil=SimpleNamespace(which=lambda n:n), rows=lambda value:None,
                        subprocess=SimpleNamespace(run=self.proc, DEVNULL=subprocess.DEVNULL,
                                                   SubprocessError=subprocess.SubprocessError))
        exec(compile(tree, delta.HD, "exec"), self.env)

    def exercise(self, result):
        self.proc.side_effect = [SimpleNamespace(stdout=b"{}"), result]
        row = self.env["WindowsProbe"]().collect(PureWindowsPath("C:/Scope"), self.env["command"])
        cpu, storage = self.proc.call_args_list
        self.assertEqual((cpu.kwargs["timeout"], storage.kwargs["timeout"]), (8,30))
        self.assertIn("Get-PhysicalDisk", storage.args[0][-1])
        self.assertTrue(storage.kwargs["check"])
        return row["storage"].get("medium", "UNKNOWN")

    def test_one_storage_call(self):
        for media in ("SSD","HDD","Unspecified"):
            raw = json.dumps(dict(media=media)).encode()
            self.proc.reset_mock()
            self.assertEqual(self.exercise(SimpleNamespace(stdout=raw)),
                             media if media in ("SSD","HDD") else "UNKNOWN")

    def test_timeout_without_retry(self):
        self.assertEqual(self.exercise(subprocess.TimeoutExpired("powershell.exe",30)), "UNKNOWN")
