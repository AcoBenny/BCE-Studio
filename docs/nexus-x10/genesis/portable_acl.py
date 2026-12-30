"""Windows-only owner-protected directory and credential custody.
No ACL modification of existing objects, no inherited broad access, no recursive deletion.
"""
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import struct
import uuid

from portable_manifest import need,safe_chain,unique

class SecurityAttributes(C.Structure):
    _fields_=[('nLength',W.DWORD),('lpSecurityDescriptor',C.c_void_p),('bInheritHandle',W.BOOL)]

class ACL(C.Structure):
    _fields_=[('revision',C.c_ubyte),('pad',C.c_ubyte),('size',W.WORD),('count',W.WORD),('pad2',W.WORD)]

class WindowsACL:
    def __init__(self):
        need(os.name=='nt','HOLD_WINDOWS_NATIVE_REQUIRED')
        self.a=C.WinDLL('advapi32',use_last_error=True);self.k=C.WinDLL('kernel32',use_last_error=True)
        ptr=C.c_void_p;pp=C.POINTER(ptr);d=W.DWORD;pd=C.POINTER(d)
        def signature(dll,name,restype,*args):
            f=getattr(dll,name);f.restype=restype;f.argtypes=args;return f
        self.open_token=signature(self.a,'OpenProcessToken',W.BOOL,W.HANDLE,d,C.POINTER(W.HANDLE))
        self.token_info=signature(self.a,'GetTokenInformation',W.BOOL,W.HANDLE,C.c_int,ptr,d,pd)
        self.sid_text=signature(self.a,'ConvertSidToStringSidW',W.BOOL,ptr,pp)
        self.descriptor=signature(self.a,'ConvertStringSecurityDescriptorToSecurityDescriptorW',W.BOOL,W.LPCWSTR,d,pp,pd)
        self.security_info=signature(self.a,'GetNamedSecurityInfoW',d,W.LPCWSTR,C.c_int,d,pp,pp,pp,pp,pp)
        self.control=signature(self.a,'GetSecurityDescriptorControl',W.BOOL,ptr,C.POINTER(W.WORD),pd)
        self.ace=signature(self.a,'GetAce',W.BOOL,ptr,d,pp)
        self.process=signature(self.k,'GetCurrentProcess',W.HANDLE)
        self.close=signature(self.k,'CloseHandle',W.BOOL,W.HANDLE)
        self.free=signature(self.k,'LocalFree',ptr,ptr)
        self.mkdir=signature(self.k,'CreateDirectoryW',W.BOOL,W.LPCWSTR,C.POINTER(SecurityAttributes))
        self.create=signature(self.k,'CreateFileW',W.HANDLE,W.LPCWSTR,d,d,C.POINTER(SecurityAttributes),d,d,W.HANDLE)
        self.sid=self.current_sid()

    def string_sid(self,p):
        v=C.c_void_p();need(p and self.sid_text(p,C.byref(v)),'HOLD_OWNER_SID')
        try:return C.wstring_at(v)
        finally:self.free(v)

    def current_sid(self):
        token=W.HANDLE()
        need(self.open_token(self.process(),8,C.byref(token)),'HOLD_OWNER_TOKEN')
        try:
            n=W.DWORD();self.token_info(token,1,None,0,C.byref(n))
            need(0<n.value<=65536,'HOLD_OWNER_TOKEN')
            buf=C.create_string_buffer(n.value)
            need(self.token_info(token,1,buf,n.value,C.byref(n)),'HOLD_OWNER_TOKEN')
            return self.string_sid(C.cast(buf,C.POINTER(C.c_void_p))[0])
        finally:self.close(token)

    def attributes(self,directory):
        v=C.c_void_p();sddl='O:'+self.sid+'D:P(A;'+('OICI' if directory else '')+';FA;;;'+self.sid+')'
        need(self.descriptor(sddl,1,C.byref(v),None),'HOLD_OWNER_DESCRIPTOR')
        return v,SecurityAttributes(C.sizeof(SecurityAttributes),v,False)

    def verify(self,path,directory):
        safe_chain(path);need(path.is_dir() if directory else path.is_file(),'HOLD_OWNER_PATH')
        owner=C.c_void_p();dacl=C.c_void_p();sd=C.c_void_p()
        status=self.security_info(str(path),1,5,C.byref(owner),None,C.byref(dacl),None,C.byref(sd))
        need(status==0 and sd and owner and dacl,'HOLD_OWNER_ACL_READ')
        try:
            flags=W.WORD();rev=W.DWORD()
            need(self.control(sd,C.byref(flags),C.byref(rev)) and flags.value&0x1000 and flags.value&4,'HOLD_OWNER_ACL_PROTECTED')
            need(self.string_sid(owner)==self.sid and C.cast(dacl,C.POINTER(ACL)).contents.count==1,'HOLD_OWNER_ACL_COUNT')
            ace=C.c_void_p();need(self.ace(dacl,0,C.byref(ace)) and ace,'HOLD_OWNER_ACE')
            kind,inherit,size,mask=struct.unpack('<BBHI',C.string_at(ace,8))
            need(kind==0 and inherit==(3 if directory else 0) and size>=20 and mask==0x1f01ff
                 and self.string_sid(ace.value+8)==self.sid,'HOLD_OWNER_ACE')
        finally:self.free(sd)

    def new_root(self,parent):
        parent=Path(parent);safe_chain(parent);need(parent.is_dir(),'HOLD_OWNER_PARENT')
        path=parent/('BCE-Genesis-Harness-'+uuid.uuid4().hex)
        sd,attrs=self.attributes(True)
        try:need(self.mkdir(str(path),C.byref(attrs)),'HOLD_OWNER_CREATE')
        finally:self.free(sd)
        self.verify(path,True);return path

    def write(self,path,body):
        import msvcrt
        self.verify(path.parent,True);safe_chain(path)
        raw=json.dumps(body,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()+b'\n'
        need(0<len(raw)<=4096,'HOLD_CREDENTIAL_SIZE')
        sd,attrs=self.attributes(False)
        try:h=self.create(str(path),0x40000000,0,C.byref(attrs),1,0x80,None)
        finally:self.free(sd)
        need(h not in (None,C.c_void_p(-1).value),'HOLD_CREDENTIAL_CREATE')
        try:fd=msvcrt.open_osfhandle(h,os.O_WRONLY|os.O_BINARY)
        except Exception:self.close(h);raise
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        self.verify(path,False);return self.identity(path)

    def identity(self,path):
        s=path.stat();return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns

    def read(self,path):
        self.verify(path.parent,True);self.verify(path,False);before=self.identity(path)
        with path.open('rb') as f:data=f.read(4097)
        need(0<len(data)<=4096 and self.identity(path)==before,'HOLD_CREDENTIAL_CHANGED')
        return json.loads(data,object_pairs_hook=unique)

    def remove(self,path,identity):
        self.verify(path.parent,True);self.verify(path,False)
        need(self.identity(path)==identity,'HOLD_CREDENTIAL_CHANGED')
        path.unlink()
