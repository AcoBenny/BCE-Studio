import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from product_settings import Settings
from product_controller import Controller

class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.path=self.root/"private"/"settings.json"
        self.model=self.root/"m.gguf";self.model.touch()
        self.archive=self.root/"r.zip";self.archive.touch()
        self.config=dict(archive=str(self.archive),work_dir=str(self.root),models={"Rapid":str(self.model)})
    def test_roundtrip_no_admission(self):
        c=Controller(Settings(self.path));self.assertEqual(c.configure(self.config)["settings"],"SAVED_NOT_ADMITTED")
        c2=Controller(Settings(self.path))
        self.assertEqual(c2.status()["settings"],"RESTORED_NOT_ADMITTED")
        self.assertEqual(c2.status()["status"],"CONFIGURED_NOT_ADMITTED")
        self.assertFalse(c2.status()["active"])
        self.assertEqual(c2.configuration()["config"]["models"],self.config["models"])
        self.assertNotIn("authorize",self.path.read_text())
    def test_stale_path(self):
        c=Controller(Settings(self.path));c.configure(self.config);self.model.unlink()
        c2=Controller(Settings(self.path))
        self.assertEqual(c2.status()["status"],"NOT_CONFIGURED")
        self.assertEqual(c2.status()["settings"],"HOLD_PATH_MISSING")
    def test_corruption(self):
        self.path.parent.mkdir();self.path.write_text("invalid json")
        c=Controller(Settings(self.path))
        self.assertEqual(c.status()["settings"],"HOLD_SETTINGS_READ")
        self.assertIsNone(c.config)
    def test_save_failure_preserves_state(self):
        c=Controller(Settings(self.path))
        with patch.object(c.settings,"save",side_effect=OSError):
            self.assertEqual(c.configure(self.config)["status"],"HOLD_SETTINGS_WRITE")
        self.assertIsNone(c.config)
