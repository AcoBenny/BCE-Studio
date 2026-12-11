"""Policy tests only; Windows API enumeration requires native qualification."""
import unittest
from pathlib import Path
import runtime_probe as P
class Probe(unittest.TestCase):
    def test_loopback(self):
        for v in ('127.0.0.1','127.2.3.4','::1',b'127.0.0.1',('127.0.0.1',1234)):self.assertTrue(P.loopback(v))
        for v in ('0.0.0.0','::','localhost','example.com','192.0.2.1',None,()):self.assertFalse(P.loopback(v))
    def test_socket_block(self):
        for e,a in [('socket.connect',(None,('192.0.2.1',80))),('socket.bind',(None,('0.0.0.0',0))),('socket.getaddrinfo',('example.com',80)),('socket.sendto',(None,('192.0.2.1',80)))]:
            with self.assertRaisesRegex(ValueError,'Non-loopback'):P.audit(e,a)
    def test_socket_permit(self):
        P.audit('socket.connect',(None,('127.0.0.1',80)));P.audit('socket.getaddrinfo',('127.0.0.1',80));P.audit('import',('os',));self.assertGreater(P.COUNTS['socket.connect'],0)
    def test_module_origin(self):
        r=Path('/bundle/runtime');w=Path('/Windows');names={'python.exe','vcruntime140.dll','sqlite3.dll'}
        self.assertEqual(P.origin(r/'vcruntime140.dll',r,w,names),'package')
        self.assertIn('Windows path',P.origin(w/'System32/kernel32.dll',r,w,names))
        for p in (w/'System32/vcruntime140.dll',w/'System32/msvcp140.dll',Path('/tools/sqlite3.dll'),Path('/tools/extra.dll')):
            with self.assertRaises(ValueError):P.origin(p,r,w,names)
if __name__=='__main__':unittest.main(verbosity=2)
