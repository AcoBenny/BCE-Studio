"""Narrow offline trust exception for the registered Microsoft Defender AMSI DLL.
No registry writes, AV configuration changes, network retrieval or DLL execution.
Authenticode file verification; catalog-only/unavailable trust stays HOLD.
"""
import re, stat, uuid
from pathlib import PureWindowsPath

def trust_need(ok, reason):
    if not ok: raise ValueError('DEFENDER_TRUST_HOLD '+reason)

def defender_shape(path, programdata):
    p=PureWindowsPath(path); root=PureWindowsPath(programdata)/'Microsoft'/'Windows Defender'/'Platform'
    if not p.is_absolute() or not re.fullmatch(r'[A-Za-z]:',p.drive) or not p.is_relative_to(root):return False
    parts=p.relative_to(root).parts
    return (len(parts)==2 and re.fullmatch(r'[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,8}\.[0-9]{1,5}-[0-9]{1,5}',parts[0]) is not None
            and parts[1].casefold()=='mpoav.dll')

def trust_policy(path, programdata, registered, evidence):
    trust_need(defender_shape(path,programdata),'unexpected Defender path')
    trust_need(PureWindowsPath(path) in {PureWindowsPath(x) for x in registered},'not registered HKLM AMSI provider')
    trust_need(type(evidence) is dict and evidence.get('authenticode')==0 and evidence.get('microsoft_root') is True,'signature or Microsoft root not verified')
    trust_need(evidence.get('organization')=='Microsoft Corporation' and evidence.get('publisher') in ('Microsoft Windows','Microsoft Windows Publisher','Microsoft Corporation'),'unexpected publisher')
    trust_need(evidence.get('cache_only') is True and re.fullmatch('[a-f0-9]{64}',str(evidence.get('sha256',''))) is not None,'missing offline receipt')
    return 'Microsoft Defender AMSI (offline Authenticode; current revocation not checked)'

def _programdata():
    import ctypes as C
    from ctypes import wintypes as W
    shell=C.WinDLL('shell32',winmode=0x800); ole=C.WinDLL('ole32',winmode=0x800)
    guid=(C.c_ubyte*16).from_buffer_copy(uuid.UUID('62ab5d82-fdc1-4dc3-a9dd-070d1d495d97').bytes_le)
    out=C.c_void_p()
    shell.SHGetKnownFolderPath.argtypes=[C.c_void_p,W.DWORD,W.HANDLE,C.POINTER(C.c_void_p)]
    shell.SHGetKnownFolderPath.restype=C.c_long
    ole.CoTaskMemFree.argtypes=[C.c_void_p];ole.CoTaskMemFree.restype=None
    try:
        trust_need(shell.SHGetKnownFolderPath(C.byref(guid),0,None,C.byref(out))==0 and bool(out.value),'ProgramData lookup')
        return C.wstring_at(out.value)
    finally:
        if out.value:ole.CoTaskMemFree(out)

def registration_path(value,kind,programdata):
    """Only supported REG_SZ/REG_EXPAND_SZ, quoted or bare; no arbitrary environment expansion."""
    if kind not in (1,2) or not isinstance(value,str):return None,'VALUE_TYPE'
    if not value or len(value)>32767 or any(ord(c)<32 for c in value):return None,'VALUE_INVALID'
    if value.startswith('"') and value.endswith('"'):value=value[1:-1]
    if '"' in value:return None,'QUOTE_OR_ARGUMENTS'
    if kind==2:
        value=re.sub(r'^%ProgramData%(?=\\)',lambda _:programdata,value,flags=re.I)
    if '%' in value:return None,'UNSUPPORTED_EXPANSION'
    if not defender_shape(value,programdata):return None,'PATH_SHAPE'
    # PureWindowsPath removes redundant separators and dot components;
    # reject those lexical aliases rather than trusting normalization.
    if any(x in ('.','..','') for x in value[3:].split('\\')) or '/' in value:return None,'PATH_ALIAS'
    return value,'MATCH'

def _discover(programdata,view=64,registry=None):
    """Bounded read-only registry observation; only 64-bit machine matches authorize."""
    if registry is None:
        import winreg as registry
    R=registry
    trust_need(view in (32,64),'registry view')
    flags=R.KEY_READ|(R.KEY_WOW64_64KEY if view==64 else R.KEY_WOW64_32KEY)
    result=[]; reasons={}; complete=True
    def mark(reason):
        reasons[reason]=reasons.get(reason,0)+1
    def error(stage,exc):
        nonlocal complete
        code=getattr(exc,'winerror',None)
        if isinstance(exc,FileNotFoundError) or code in (2,3):mark(stage+'_MISSING')
        elif isinstance(exc,PermissionError) or code==5:mark(stage+'_DENIED');complete=False
        else:mark(stage+'_ERROR');complete=False
    try:
        with R.OpenKey(R.HKEY_LOCAL_MACHINE,r'SOFTWARE\Microsoft\AMSI\Providers',0,flags) as key:
            initial=R.QueryInfoKey(key);count=initial[0]
            if not 0<=count<=64:
                mark('PROVIDER_COUNT_BOUND');complete=False
            else:
                if count==0:mark('EMPTY_PROVIDER_LIST')
                for i in range(count):
                    try:raw=R.EnumKey(key,i)
                    except OSError as e:error('ENUM',e);continue
                    try:
                        clsid=uuid.UUID(raw)
                        if raw.casefold() not in (str(clsid),'{'+str(clsid)+'}'):raise ValueError()
                    except (ValueError,AttributeError,TypeError):
                        mark('INVALID_CLSID');continue
                    # COM machine registration is canonically braced, even if the
                    # provider list records the UUID without braces.
                    canonical='{'+str(clsid)+'}'
                    try:
                        with R.OpenKey(R.HKEY_LOCAL_MACHINE,'SOFTWARE\\Classes\\CLSID\\'+canonical+r'\InprocServer32',0,flags) as server:
                            try:value,kind=R.QueryValueEx(server,'')
                            except OSError as e:error('DEFAULT_VALUE',e);continue
                    except OSError as e:error('COM_KEY',e);continue
                    path,reason=registration_path(value,kind,programdata)
                    mark(reason)
                    if path is not None:result.append(path)
                if R.QueryInfoKey(key)!=initial:mark('REGISTRY_CHANGED');complete=False
    except OSError as e:error('PROVIDERS_KEY',e)
    result=list(dict.fromkeys(result))
    status='MATCH' if result and complete else 'NO_MATCH_OBSERVED' if complete else 'INCOMPLETE'
    receipt={'view':view,'status':status,'complete':complete,'matches':len(result),'reasons':reasons}
    return result,receipt

def _registered(programdata):
    import json
    result,receipt=_discover(programdata,64)
    print('BCE_SDM_AMSI_DISCOVERY '+json.dumps(receipt,sort_keys=True),flush=True)
    trust_need(receipt['complete'],'incomplete 64-bit machine discovery')
    return result

def _safe_file(path):
    import os
    from pathlib import Path
    p=Path(path)
    for x in (p,*p.parents):
        s=x.lstat()
        trust_need(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'link or reparse path')
    s=p.stat();trust_need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=64*1024**2,'file identity or size')
    return p

def _verify_file(path):
    import ctypes as C, hashlib
    from ctypes import wintypes as W
    from pathlib import Path
    V=C.c_void_p; D=W.DWORD; B=W.BOOL
    k=C.WinDLL('kernel32',winmode=0x800,use_last_error=True)
    wt=C.WinDLL('wintrust',winmode=0x800); crypt=C.WinDLL('crypt32',winmode=0x800)
    def bind(lib,name,args,ret):
        f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f
    class File(C.Structure):
        _fields_=[('cbStruct',D),('path',W.LPCWSTR),('handle',W.HANDLE),('subject',V)]
    class Trust(C.Structure):
        _fields_=[('cbStruct',D),('policy',V),('sip',V),('ui',D),('revocation',D),('choice',D),('file',C.POINTER(File)),('action',D),('state',W.HANDLE),('url',W.LPWSTR),('flags',D),('context',D),('settings',V)]
    class Signer(C.Structure):
        _fields_=[('cbStruct',D),('time',W.FILETIME),('count',D),('certs',V),('kind',D),('info',V),('error',D),('counter_count',D),('counters',V),('chain',V)]
    class CertPrefix(C.Structure):
        _fields_=[('cbStruct',D),('cert',V),('commercial',B),('trusted',B),('selfsigned',B),('test',B)]
    class Policy(C.Structure):
        _fields_=[('cbSize',D),('flags',D),('extra',V)]
    class Status(C.Structure):
        _fields_=[('cbSize',D),('error',D),('chain',C.c_long),('element',C.c_long),('extra',V)]
    class FileInfo(C.Structure):
        _fields_=[('attr',D),('creation',W.FILETIME),('access',W.FILETIME),('write',W.FILETIME),('volume',D),('size_hi',D),('size_lo',D),('links',D),('index_hi',D),('index_lo',D)]
    trust_need(C.sizeof(V)==8 and C.sizeof(Trust)==88 and C.sizeof(File)==32 and C.sizeof(Signer)==64,'unexpected Win64 ABI')
    create=bind(k,'CreateFileW',[W.LPCWSTR,D,D,V,D,D,W.HANDLE],W.HANDLE)
    close=bind(k,'CloseHandle',[W.HANDLE],B)
    info=bind(k,'GetFileInformationByHandle',[W.HANDLE,C.POINTER(FileInfo)],B)
    final=bind(k,'GetFinalPathNameByHandleW',[W.HANDLE,W.LPWSTR,D,D],D)
    drive=bind(k,'GetDriveTypeW',[W.LPCWSTR],D)
    read=bind(k,'ReadFile',[W.HANDLE,V,D,C.POINTER(D),V],B)
    seek=bind(k,'SetFilePointerEx',[W.HANDLE,C.c_longlong,V,D],B)
    verify=bind(wt,'WinVerifyTrust',[W.HWND,V,C.POINTER(Trust)],C.c_long)
    prov=bind(wt,'WTHelperProvDataFromStateData',[W.HANDLE],V)
    signer=bind(wt,'WTHelperGetProvSignerFromChain',[V,D,B,D],C.POINTER(Signer))
    cert=bind(wt,'WTHelperGetProvCertFromChain',[C.POINTER(Signer),D],C.POINTER(CertPrefix))
    policy=bind(crypt,'CertVerifyCertificateChainPolicy',[V,V,C.POINTER(Policy),C.POINTER(Status)],B)
    name=bind(crypt,'CertGetNameStringW',[V,D,D,V,W.LPWSTR,D],D)
    p=_safe_file(path);trust_need(drive(p.anchor)==3,'not fixed local drive')
    h=create(str(p),0x80000000,1,None,3,0x00200000,None) # read, share read, existing, open reparse point
    trust_need(h not in (None,C.c_void_p(-1).value),'cannot lock module file')
    try:
        fi=FileInfo();trust_need(info(h,C.byref(fi)) and fi.links==1 and not fi.attr&0x410 and 0<((fi.size_hi<<32)|fi.size_lo)<=64*1024**2,'handle identity')
        buf=C.create_unicode_buffer(32768);n=final(h,buf,len(buf),0)
        trust_need(0<n<len(buf) and buf.value.startswith('\\\\?\\') and PureWindowsPath(buf.value[4:])==PureWindowsPath(p),'resolved handle path mismatch')
        guid=(C.c_ubyte*16).from_buffer_copy(uuid.UUID('00aac56b-cd44-11d0-8cc2-00c04fc295ee').bytes_le)
        f=File(C.sizeof(File),str(p),h,None)
        # WTD_UI_NONE, REVOKE_NONE, CHOICE_FILE, STATEACTION_VERIFY.
        # CACHE_ONLY_URL_RETRIEVAL | REVOCATION_CHECK_NONE | DISABLE_MD2_MD4.
        t=Trust(C.sizeof(Trust),None,None,2,0,1,C.pointer(f),1,None,None,0x3010,0,None)
        try:
            rc=verify(None,C.byref(guid),C.byref(t))
            trust_need(rc==0,'WinVerifyTrust 0x%08x'%(rc&0xffffffff))
            state=prov(t.state);trust_need(bool(state),'missing trust state')
            sg=signer(state,0,False,0);trust_need(bool(sg) and sg.contents.cbStruct>=C.sizeof(Signer) and sg.contents.error==0 and bool(sg.contents.chain),'missing verified signer chain')
            leaf=cert(sg,0);trust_need(bool(leaf) and bool(leaf.contents.cert) and not leaf.contents.test,'missing production signer')
            rooted=False
            for flags in (0,0x20000): # production Microsoft root or Microsoft application root; never test root
                para=Policy(C.sizeof(Policy),flags,None);status=Status(C.sizeof(Status),0,0,0,None)
                if policy(V(7),sg.contents.chain,C.byref(para),C.byref(status)) and status.error==0:rooted=True;break
            trust_need(rooted,'not a production Microsoft root')
            def attr(oid):
                attr_buf=C.c_char_p(oid); size=name(leaf.contents.cert,3,0,C.cast(attr_buf,V),None,0)
                trust_need(1<size<=512,'missing signer attribute')
                out=C.create_unicode_buffer(size)
                trust_need(name(leaf.contents.cert,3,0,C.cast(attr_buf,V),out,size)==size,'signer attribute changed')
                return out.value
            org=attr(b'2.5.4.10');publisher=attr(b'2.5.4.3')
        finally:
            t.action=2;verify(None,C.byref(guid),C.byref(t))
        trust_need(seek(h,0,None,0),'cannot rewind verified file')
        digest=hashlib.sha256();chunk=C.create_string_buffer(65536);got=D();total=0
        while True:
            trust_need(read(h,chunk,len(chunk),C.byref(got),None),'cannot hash verified file')
            if not got.value:break
            total+=got.value;trust_need(total<=64*1024**2,'hash bound');digest.update(chunk.raw[:got.value])
        trust_need(total==((fi.size_hi<<32)|fi.size_lo),'verified file length changed')
        return {'authenticode':0,'microsoft_root':True,'organization':org,'publisher':publisher,'cache_only':True,'sha256':digest.hexdigest(),'revocation':'not checked'}
    finally:close(h)

def verify_defender(path):
    root=_programdata()
    trust_need(defender_shape(path,root),'unexpected external module path')
    registered=_registered(root)
    trust_need(PureWindowsPath(path) in {PureWindowsPath(x) for x in registered},'not registered HKLM AMSI provider')
    evidence=_verify_file(path)
    classification=trust_policy(path,root,registered,evidence)
    return classification,evidence
