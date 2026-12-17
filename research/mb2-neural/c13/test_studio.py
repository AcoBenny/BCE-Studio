"""Test actual studio route and picker callback in isolation, not a native GUI run."""
import ast, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock
from test_inspector import ENGINE, fixture, ins

class StudioTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.source=Path(self.temp.name)/'synthetic.gguf';self.source.write_bytes(fixture())
        self.tree=ast.parse((ENGINE/'studio.py').read_text())
    def tearDown(self):self.temp.cleanup()
    def func(self,n):
        return next(x for x in ast.walk(self.tree) if isinstance(x,ast.FunctionDef) and x.name==n)
    def isolated(self,n,env):
        node=ast.Module(body=[self.func(n)],type_ignores=[])
        exec(compile(node,'studio.py','exec'),env)
        return env[n]
    def test_route_actual_function(self):
        operate=self.isolated('operate',{})
        r=operate('inspect-gguf',path=self.source,full_hash=False)
        self.assertEqual(r['tensor_count'],2);self.assertEqual(r['hash_status'],'HEADER_ONLY')
        self.source.write_bytes(b'bad')
        with self.assertRaises(ins.InspectionError):operate('inspect-gguf',path=self.source)
    def test_picker_callback_cancel_and_select(self):
        submit=Mock();dialog=Mock();flag=Mock();flag.get.return_value=False
        callback=self.isolated('inspect_choose',dict(submit=submit,filedialog=dialog,inspect_hash=flag))
        dialog.askopenfilename.return_value='';callback();submit.assert_not_called()
        dialog.askopenfilename.return_value=str(self.source);callback()
        submit.assert_called_once_with('inspect-gguf',path=str(self.source),full_hash=False)
    def test_cli_valid_and_refusal(self):
        code=[sys.executable,str(ENGINE/'gguf_inspector.py')]
        v=subprocess.run(code+[str(self.source),'--header-only'],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(v.stdout)['tensor_count'],2)
        self.source.write_bytes(b'bad')
        v=subprocess.run(code+[str(self.source)],capture_output=True,text=True)
        self.assertEqual(v.returncode,2);self.assertEqual(json.loads(v.stderr)['status'],'REFUSED')
    def test_existing_route_buttons_preserved(self):
        s=(ENGINE/'studio.py').read_text()
        self.assertLess(s.index("button(inspect_tab,'Inspect Model'"),s.index("button(context_actions,'Run C10 adaptive'"))
        self.assertIn("route='C9'",s);self.assertIn("route='C10'",s)
        self.assertLess(s.index("button(context_actions,'Run C9 fallback'"),s.index("button(compiler_tab,'Compile fixture'"))
if __name__=='__main__':unittest.main(verbosity=2)
