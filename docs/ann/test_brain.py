import unittest
import copy
import json
from pathlib import Path
import brain

class BrainTests(unittest.TestCase):
    def setUp(self):
        self.d = json.loads(Path(brain.__file__).with_name("brain.json").read_text(encoding="utf-8"))
    def test_valid(self):
        self.assertIs(brain.validate(self.d),self.d)
    def test_duplicate(self):
        self.d["records"].append(copy.deepcopy(self.d["records"][0]))
        with self.assertRaises(ValueError): brain.validate(self.d)
    def test_branch(self):
        self.d["branch"]="development/bce-llm-converter"
        with self.assertRaises(ValueError): brain.validate(self.d)
    def test_dangling(self):
        self.d["records"][0]["links"]=["missing"]
        with self.assertRaises(ValueError): brain.validate(self.d)
    def test_search(self):
        self.assertEqual(brain.search(self.d,"ANS-M01")[0]["id"],"ANS-M01")
    def test_traverse(self):
        rows=brain.traverse(self.d,"ANS-M02a")
        self.assertIn("D-001",[r["id"] for r in rows])
        self.assertEqual(len(rows),len({r["id"] for r in rows}))
    def test_status(self):
        changed=brain.set_status(self.d,"ANS-M02a","blocked")
        self.assertEqual(brain.search(changed,"ANS-M02a")[0]["status"],"blocked")
        self.assertNotEqual(brain.search(self.d,"ANS-M02a")[0]["status"],"blocked")
    def test_dependency(self):
        with self.assertRaises(ValueError): brain.set_status(self.d,"ANS-M02b","done")
    def test_render(self):
        self.assertIn("ANS-M02a",brain.render(self.d))
        self.assertEqual(brain.render(self.d),brain.render(self.d))

if __name__=="__main__": unittest.main()
