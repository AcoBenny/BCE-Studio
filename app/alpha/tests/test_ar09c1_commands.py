"""Generated command contract; no native GUI or CI execution."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import one_click_package as p

class VisualCommands(unittest.TestCase):
    def test_interactive_and_headless_routes(self):
        for action in ("setup", "center", "uninstall"):
            with self.subTest(action=action):
                cmd=p.package_command(action,"a"*64).decode("ascii")
                self.assertIn("guided --intent "+action,cmd)
                self.assertIn('if /i "%~1"=="--headless" goto headless',cmd)
                self.assertIn('" %s'%action,cmd)
                self.assertEqual(cmd.count("a"*64),2)

    def test_automation_commands_stay_headless(self):
        for action in ("verify","diagnose","center-probe"):
            with self.subTest(action=action):
                cmd=p.package_command(action,"a"*64).decode("ascii")
                self.assertNotIn("guided",cmd)
                self.assertIn("a"*64,cmd)

    def test_required_digest(self):
        with self.assertRaises(ValueError):
            p.package_command("setup","fake")

if __name__=="__main__":
    unittest.main()
