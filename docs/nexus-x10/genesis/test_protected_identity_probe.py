from dataclasses import replace
import hashlib
import mmap
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

from protected_identity_probe import Binding, Hold, IdentityFile, Pair, fixture, gg

class ContractTests(unittest.TestCase):
    def test_exact_binding(self):
        b=Binding("owner","a"*64,"b"*64,"c"*32,os.getpid())
        self.assertTrue(b.valid())
        for changed in (replace(b,owner=""),replace(b,source_sha256="bad"),replace(b,runtime_sha256="bad"),
                        replace(b,epoch="old"),replace(b,pid=os.getpid()+1)):
            self.assertFalse(changed.valid())
    def test_non_windows_fails_closed(self):
        with self.assertRaises(Hold):IdentityFile("unused","bad",True)
        if os.name!="nt":
            with self.assertRaises(Hold):
                with IdentityFile("unused","a"*64,True):pass

@unittest.skipUnless(os.name=="nt","native Windows required")
class NativeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="bce-g13-native-")
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve(strict=True)
        self.a=self.root/"source.bin";self.b=self.root/"runtime.bin"
        self.sh=fixture(self.a,65536);self.rh=fixture(self.b,10240,b"runtime")

    def pair(self,**kw):
        return Pair(self.a,self.b,self.sh,self.rh,"owner",protected=True,**kw)

    def test_parity_baseline_and_protected(self):
        for protected in (False,True):
            with Pair(self.a,self.b,self.sh,self.rh,"owner",protected=protected) as p:
                for t in (1,2,3):self.assertEqual(p.verify(p.binding,t),(self.sh,self.rh,t))
                self.assertEqual(p.bytes_hashed,(65536+10240)*(1 if protected else 4))

    def test_write_and_truncate_denied(self):
        with self.pair() as p:
            with self.assertRaises(OSError) as exc:gg._win_open(self.a,0x40000000,7)
            self.assertEqual(exc.exception.winerror,32)
            with self.assertRaises(OSError):self.a.open("wb").close()
            with self.assertRaises(OSError):
                with self.a.open("r+b") as f:mmap.mmap(f.fileno(),0,access=mmap.ACCESS_WRITE).close()
            self.assertEqual(p.verify(p.binding,1),(self.sh,self.rh,1))
        with self.a.open("r+b") as f:self.assertEqual(f.read(1),self.a.read_bytes()[:1])

    def test_preexisting_native_writer_excluded(self):
        h=gg._win_open(self.a,0x40000000,7)
        try:
            with self.assertRaises(OSError) as e:
                with self.pair():pass
            self.assertEqual(e.exception.winerror,32)
        finally:gg._win_close(h)
        with self.pair() as p:p.verify(p.binding,1)

    def test_preexisting_writable_mapping_excluded(self):
        # Native view remains, both original file and mapping handles are closed.
        import ctypes as C
        from ctypes import wintypes as W
        k=C.WinDLL("kernel32",use_last_error=True)
        create=k.CreateFileMappingW;create.argtypes=[W.HANDLE,C.c_void_p,W.DWORD,W.DWORD,W.DWORD,W.LPCWSTR];create.restype=W.HANDLE
        mapview=k.MapViewOfFile;mapview.argtypes=[W.HANDLE,W.DWORD,W.DWORD,W.DWORD,C.c_size_t];mapview.restype=C.c_void_p
        unmap=k.UnmapViewOfFile;unmap.argtypes=[C.c_void_p];unmap.restype=W.BOOL
        h=gg._win_open(self.a,0xc0000000,7);view=None
        try:
            mapping=create(h,None,4,0,0,None)
            self.assertTrue(mapping)
            try:
                view=mapview(mapping,2,0,0,0)
                self.assertTrue(view)
            finally:gg._win_close(mapping)
        finally:gg._win_close(h)
        try:
            with self.assertRaises(OSError) as e:
                with self.pair():pass
            self.assertEqual(e.exception.winerror,32)
        finally:
            if view:self.assertTrue(unmap(view))
        with self.pair() as p:p.verify(p.binding,1)

    def test_external_process_write_delete_open(self):
        code=("import sys,ctypes as C;from ctypes import wintypes as W;"
              "k=C.WinDLL('kernel32',use_last_error=True);f=k.CreateFileW;"
              "f.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,W.HANDLE];f.restype=W.HANDLE;"
              "r=f(sys.argv[1],int(sys.argv[2]),7,None,3,0,None);"
              "bad=r==C.c_void_p(-1).value;print(C.get_last_error() if bad else 0);"
              "k.CloseHandle.argtypes=[W.HANDLE];k.CloseHandle(r) if not bad else None")
        def attempt(access):
            r=subprocess.run([sys.executable,"-I","-B","-c",code,str(self.a),str(access)],
                             capture_output=True,text=True,timeout=10,check=True)
            return int(r.stdout.strip())
        with self.pair() as p:
            self.assertEqual(attempt(0x40000000),32)
            self.assertEqual(attempt(0x10000),32)
            p.verify(p.binding,1)
        self.assertEqual(attempt(0x40000000),0)
        self.assertEqual(attempt(0x10000),0)

    def test_delete_rename_replace_denied(self):
        other=self.root/"other";other.write_bytes(b"other")
        moved=self.root/"moved"
        with self.pair() as p:
            for op in (lambda:self.a.unlink(),lambda:self.a.rename(moved),lambda:os.replace(other,self.a)):
                with self.assertRaises(OSError):op()
            self.assertEqual(p.verify(p.binding,1),(self.sh,self.rh,1))
        self.a.rename(moved);moved.rename(self.a)

    def test_ancestor_replacement_is_not_path_authority(self):
        folder=self.root/"folder";folder.mkdir()
        original=folder/"x.bin";sh=fixture(original,4096)
        alternate=self.root/"moved"
        with IdentityFile(original,sh,True) as f:
            try:folder.rename(alternate)
            except OSError:
                f.verify()
            else:
                folder.mkdir();fixture(folder/"x.bin",4096)
                with self.assertRaises(Hold):f.verify()
        if alternate.exists():
            (folder/"x.bin").unlink();folder.rmdir();alternate.rename(folder)

    def test_same_size_and_metadata_restored_mutation_rejected(self):
        st=self.a.stat()
        with self.a.open("r+b") as f:
            x=f.read(1);f.seek(0);f.write(bytes([x[0]^1]))
        os.utime(self.a,ns=(st.st_atime_ns,st.st_mtime_ns))
        with self.assertRaisesRegex(Hold,"HOLD_DIGEST_CHANGED"):
            with self.pair():pass

    def test_runtime_corruption_rejected(self):
        with self.b.open("r+b") as f:f.write(b"bad")
        with self.assertRaisesRegex(Hold,"HOLD_DIGEST_CHANGED"):
            with self.pair():pass

    def test_preexisting_hardlink_rejected_and_post_link_fail_closed(self):
        link=self.root/"alias";os.link(self.a,link)
        with self.assertRaisesRegex(Hold,"HOLD_ALIAS_LINK_COUNT"):
            with self.pair():pass
        link.unlink()
        with self.pair() as p:
            try:os.link(self.a,link)
            except OSError:
                self.assertEqual(p.verify(p.binding,1),(self.sh,self.rh,1))
            else:
                with self.assertRaises(Hold):p.verify(p.binding,1)
                self.assertTrue(p.closed)
                link.unlink()

    def test_reparse_ancestor_rejected(self):
        real=self.root/"real";real.mkdir()
        a=real/"source.bin";sh=fixture(a,4096)
        link=self.root/"junction"
        try:
            os.symlink(real,link,target_is_directory=True)
        except OSError:
            # runner-local junction only; target and link are generated absolute paths
            r=subprocess.run(["cmd.exe","/d","/c","mklink","/J",str(link),str(real)],
                             capture_output=True,timeout=10)
            self.assertEqual(r.returncode,0,r.stderr.decode(errors="replace"))
        try:
            with self.assertRaisesRegex(Hold,"HOLD_REPARSE_PATH"):
                with IdentityFile(link/"source.bin",sh,True):pass
        finally:
            os.rmdir(link)

    def test_epoch_owner_runtime_and_revocation(self):
        for bad in ("owner","runtime","epoch","turn"):
            with self.pair() as p:
                x=p.binding;t=1
                if bad=="owner":x=replace(x,owner="foreign")
                elif bad=="runtime":x=replace(x,runtime_sha256="0"*64)
                elif bad=="epoch":x=replace(x,epoch="0"*32)
                else:t=2
                with self.assertRaises(Hold):p.verify(x,t)
                self.assertTrue(p.closed)
                with self.assertRaises(Hold):p.verify(p.binding,1)
        with self.pair() as p:
            p.verify(p.binding,1)
            with self.assertRaises(Hold):p.verify(p.binding,1)
        with self.assertRaises(Hold):p.__enter__()

    def test_cancel_releases_both_handles(self):
        cancel=threading.Event()
        with self.pair(cancel=cancel) as p:
            p.verify(p.binding,1);cancel.set()
            with self.assertRaises(Hold):p.verify(p.binding,2)
            self.assertTrue(p.closed)
            with self.a.open("r+b"),self.b.open("r+b"):pass

    def test_owned_child_exit_revokes_fixture_lease(self):
        child=subprocess.Popen([sys.executable,"-I","-B","-c","import time;time.sleep(20)"],
                               stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            with self.pair(child=child) as p:
                p.verify(p.binding,1)
                child.terminate();child.wait(timeout=10)
                with self.assertRaises(Hold):p.verify(p.binding,2)
                self.assertTrue(p.closed)
        finally:
            if child.poll() is None:child.terminate();child.wait(timeout=10)

if __name__=="__main__":unittest.main()
