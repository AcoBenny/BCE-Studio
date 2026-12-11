"""Synthetic PE/ZIP tests; no Windows execution or actual Python package qualification."""
import io, struct, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import portability_gate as G

def fixture(normal='kernel32.dll',delay=None,forward=None,machine=0x8664):
    b=bytearray(0x800);b[:2]=b'MZ';struct.pack_into('<I',b,60,0x80);b[0x80:0x84]=b'PE\0\0'
    struct.pack_into('<HHIIIHH',b,0x84,machine,1,0,0,0,240,0x22);o=0x98
    struct.pack_into('<H',b,o,0x20b);struct.pack_into('<I',b,o+108,16)
    struct.pack_into('<IIII',b,o+240+8,0x600,0x1000,0x600,0x200)
    def directory(i,rva,n):struct.pack_into('<II',b,o+112+8*i,rva,n)
    def text(off,s):b[off:off+len(s)+1]=s.encode()+b'\0'
    if normal:
        directory(1,0x1000,40);struct.pack_into('<5I',b,0x200,0,0,0,0x1100,0x1140);text(0x300,normal)
    if delay:
        directory(13,0x1180,64);struct.pack_into('<8I',b,0x380,1,0x1200,0,0,0,0,0,0);text(0x400,delay)
    if forward:
        directory(0,0x1300,0x100);struct.pack_into('<IIHHIIIIIII',b,0x500,0,0,0,0,0,1,1,0,0x1330,0,0);struct.pack_into('<I',b,0x530,0x1340);text(0x540,forward)
    return bytes(b)

class Portability(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.system=self.root/'System32';self.system.mkdir();(self.system/'kernel32.dll').write_bytes(b'fixture')
    def test_import(self):self.assertEqual(G.pe(fixture())['imports'],['kernel32.dll'])
    def test_delay(self):self.assertEqual(G.pe(fixture(delay='VCRUNTIME140.dll'))['delay'],['vcruntime140.dll'])
    def test_forwarder(self):self.assertEqual(G.pe(fixture(forward='PYTHON314.Py_Main'))['forwarders'],['python314.dll'])
    def test_wrong_machine(self):
        with self.assertRaisesRegex(ValueError,'AMD64'):G.pe(fixture(machine=0x14c))
    def test_truncated(self):
        with self.assertRaises(ValueError):G.pe(fixture()[:400])
    def test_path_import(self):
        with self.assertRaisesRegex(ValueError,'DLL name'):G.pe(fixture(normal='other/x.dll'))
    def test_bad_delay_format(self):
        b=bytearray(fixture(delay='foo.dll'));struct.pack_into('<I',b,0x380,0)
        with self.assertRaisesRegex(ValueError,'delay import'):G.pe(bytes(b))
    def test_missing_terminator(self):
        b=bytearray(fixture());struct.pack_into('<I',b,0x98+112+8+4,20)
        with self.assertRaisesRegex(ValueError,'Unterminated'):G.pe(bytes(b))
    def test_engine_cannot_use_python_crt(self):
        with self.assertRaisesRegex(ValueError,'vcruntime140'):G.inspect('engine',fixture(delay='vcruntime140.dll'),set(),self.system)
    def test_python_local_crt(self):
        r=G.inspect('python',fixture(delay='vcruntime140.dll'),{'vcruntime140.dll'},self.system);self.assertEqual(r['resolution']['vcruntime140.dll'],'official Python archive')
    def test_missing_system(self):
        with self.assertRaisesRegex(ValueError,'Missing Windows'):G.inspect('engine',fixture(normal='bcrypt.dll'),set(),self.system)
    def test_api_contract(self):
        r=G.inspect('engine',fixture(normal='api-ms-win-core-synch-l1-2-0.dll'),set(),self.system);self.assertIn('loader test',next(iter(r['resolution'].values())))
    def archive(self,extra=None):
        p=self.root/'python.zip';rows={n:fixture() for n in ('python.exe','python314.dll','python3.dll','_sqlite3.pyd','sqlite3.dll','vcruntime140.dll')};rows['LICENSE.txt']=b'fixture license';rows['python.exe']=fixture(delay='vcruntime140.dll')
        rows.update(extra or {})
        with zipfile.ZipFile(p,'w') as z:
            for n,b in rows.items():z.writestr(n,b)
        return p,rows
    def test_exact_payload_and_no_extra_native(self):
        p,rows=self.archive();payload=self.root/'payload';(payload/'runtime').mkdir(parents=True);(payload/'app').mkdir();(payload/'app/engine.exe').write_bytes(fixture())
        for n,b in rows.items():(payload/'runtime'/n).write_bytes(b)
        with patch.object(G,'PYTHON_SHA',G.sha(p.read_bytes())):
            r=G.verify(p,self.system,payload=payload);self.assertEqual(len(r['runtime']),6);self.assertIn('engine',r)
            (payload/'app/extra.dll').write_bytes(fixture())
            with self.assertRaisesRegex(ValueError,'inventory'):G.verify(p,self.system,payload=payload)
            (payload/'app/extra.dll').unlink();(payload/'runtime/LICenSE.txt').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'differs'):G.verify(p,self.system,payload=payload)
    def test_system_shadow(self):
        p,_=self.archive({'kernel32.dll':fixture()})
        with patch.object(G,'PYTHON_SHA',G.sha(p.read_bytes())):
            with self.assertRaisesRegex(ValueError,'shadow'):G.runtime(p,self.system)
    def test_zip_digest(self):
        p,_=self.archive()
        with self.assertRaisesRegex(ValueError,'digest'):G.runtime(p,self.system)
    def test_zip_collision(self):
        p,_=self.archive({'PYTHON.EXE':fixture()})
        with patch.object(G,'PYTHON_SHA',G.sha(p.read_bytes())):
            with self.assertRaisesRegex(ValueError,'collision'):G.runtime(p,self.system)
if __name__=='__main__':unittest.main(verbosity=2)
