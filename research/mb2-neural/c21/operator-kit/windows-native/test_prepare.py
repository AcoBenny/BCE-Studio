import tempfile,unittest,struct
from pathlib import PureWindowsPath
from pathlib import Path
from build_windows import portable_capture,pe_x64,CAPTURE_SHA,sha,inject_probe,cmake_path_arg
class Controls(unittest.TestCase):
 def test_capture(self):
    p=Path(__file__).parent.parent.parent/'reference-capture/reference_capture.cpp'
    if not p.exists(): p=Path(__file__).parent/'original-capture.tmp'
    s=p.read_text()
    self.assertEqual(portable_capture(s).count('#ifdef __linux__'),4)
    self.assertIn('Windows real capture not admitted',portable_capture(s))
 def test_probe_injection(self):
    out=inject_probe('int main(int argc,char**argv){try{return 2;}catch(...){return 2;}}')
    self.assertIn('--handle-probe',out)
    self.assertIn('bce_unadmitted_handle_loader',out)
    self.assertNotIn('--model',out)
 def test_ambiguous_main(self):
    with self.assertRaises(RuntimeError):inject_probe('no main')
 def test_windows_cmake_paths(self):
    for key in ('LLAMA_SOURCE','CAPTURE_SOURCE','TOKENIZER_SOURCE'):
       self.assertEqual(cmake_path_arg(key,PureWindowsPath(r'D:\a\_temp\folder with spaces\file.cpp')),f'-D{key}:FILEPATH=D:/a/_temp/folder with spaces/file.cpp')
 def test_changed_anchor(self):
    with self.assertRaises(RuntimeError): portable_capture('wrong')
 def test_pe(self):
    with tempfile.TemporaryDirectory() as d:
      p=Path(d)/'fixture';b=bytearray(128);b[:2]=b'MZ';struct.pack_into('<I',b,60,64);b[64:68]=b'PE\0\0';struct.pack_into('<H',b,68,0x8664);struct.pack_into('<H',b,88,0x20b);p.write_bytes(b);pe_x64(p)
      b[68]=0;p.write_bytes(b)
      with self.assertRaises(RuntimeError):pe_x64(p)
 def test_invalid_pe(self):
    with tempfile.TemporaryDirectory() as d:
      p=Path(d)/'fixture';p.write_bytes(b'bad')
      with self.assertRaises(RuntimeError):pe_x64(p)
if __name__=='__main__':unittest.main()
