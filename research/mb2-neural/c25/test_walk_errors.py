"""Focused B01 regression: traversal errors must propagate. No native build."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import install_core as core


class WalkErrors(unittest.TestCase):
    def test_all_walkers_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = {"files": []}
            def broken_walk(*args, **kwargs):
                kwargs["onerror"](PermissionError("injected enumeration failure"))
                yield  # generator contract
            for operation in (
                lambda: core.verify_payload(root, manifest),
                lambda: core.partial_payload(root, manifest),
                lambda: core.remove_payload(root),
            ):
                with self.subTest(operation=operation):
                    with patch.object(core.os, "walk", broken_walk):
                        with self.assertRaises(PermissionError):
                            operation()
                    self.assertTrue(root.is_dir())


if __name__ == "__main__":
    unittest.main()
