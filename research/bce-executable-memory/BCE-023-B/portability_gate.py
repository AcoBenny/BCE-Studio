"""Bounded PE32+ dependency inventory for the exact private BCE Windows kit."""
import argparse, hashlib, json, re, stat, struct, zipfile
from pathlib import Path

PYTHON_SHA='52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964'
MAX=96*1024**2
NATIVE={'.exe','.dll','.pyd'}
SYSTEM=set(('kernel32 kernelbase ntdll advapi32 bcrypt bcryptprimitives userenv ws2_32 dbghelp secur32 ole32 oleaut32 shell32 ucrtbase msvcrt rpcrt4 psapi user32 version normaliz crypt32 ncrypt iphlpapi winmm combase synchronization gdi32 gdi32full shlwapi comdlg32 comctl32 cabinet imm32 powrprof propsys wintrust cryptui setupapi cfgmgr32 dnsapi mswsock netapi32 wtsapi32 winhttp wininet wsock32 pathcch pdh').split())
SYSTEM={s+'.dll' for s in SYSTEM}

def need(ok,msg):
    if not ok: raise ValueError(msg)

def sha(b): return hashlib.sha256(b).hexdigest()
def api(n): return re.fullmatch(r'(?:api|ext)-ms-win-[a-z0-9-]+\.dll',n) is not None

def data(p):
    s=p.lstat();need(stat.S_ISREG(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400 and 0<s.st_size<=MAX,'Nonregular or oversized: '+p.name)
    return p.read_bytes()

def pe(raw):
    need(64<=len(raw)<=MAX and raw[:2]==b'MZ','Invalid DOS header')
    def u(fmt,off):
        need(0<=off<=len(raw)-struct.calcsize(fmt),'Truncated PE');return struct.unpack_from(fmt,raw,off)
    off=u('<I',60)[0];need(64<=off<=1048576 and raw[off:off+4]==b'PE\0\0','Invalid PE signature')
    machine,nsec,_,_,_,optsize,_=u('<HHIIIHH',off+4);opt=off+24
    need(machine==0x8664 and 1<=nsec<=96 and optsize>=112 and u('<H',opt)[0]==0x20b,'Expected AMD64 PE32+')
    need(opt+optsize+nsec*40<=len(raw),'Truncated section table')
    nd=u('<I',opt+108)[0];need(nd<= (optsize-112)//8 and nd<=32,'Invalid PE data directories')
    sections=[]
    for i in range(nsec):
        vsize,rva,size,ptr=u('<IIII',opt+optsize+i*40+8)
        if size:
            need(ptr+size<=len(raw) and rva+size<=2**32,'Invalid section range');sections.append((rva,rva+size,ptr))
    sections.sort();need(all(a[1]<=b[0] for a,b in zip(sections,sections[1:])),'Overlapping RVA sections')
    def locate(rva,n):
        found=[(p+rva-a,b-rva) for a,b,p in sections if a<=rva and rva+n<=b]
        need(len(found)==1,'Unmapped PE RVA');return found[0]
    def at(fmt,rva):return u(fmt,locate(rva,struct.calcsize(fmt))[0])
    def string(rva):
        p,left=locate(rva,1);end=raw.find(b'\0',p,p+min(left,512));need(end>p,'Invalid PE string');return raw[p:end].decode('ascii').lower()
    def dll(n):
        need(re.fullmatch(r'[a-z0-9_.-]+\.dll',n) and '..' not in n,'Invalid DLL name');return n
    def directory(i):
        if i>=nd:return 0,0
        a,b=u('<II',opt+112+i*8);need(bool(a)==bool(b) and a+b<=2**32,'Invalid directory range');return a,b
    result={'imports':set(),'delay':set(),'forwarders':set()}
    for index,key,width,fmt in [(1,'imports',20,'<5I'),(13,'delay',32,'<8I')]:
        rva,size=directory(index)
        if not rva:continue
        need(width<=size<=1024**2,'Invalid import directory size');terminated=False
        for k in range(min(size//width,4096)):
            row=at(fmt,rva+k*width)
            if not any(row):terminated=True;break
            if index==13:need(row[0]==1,'Unsupported delay import VA format')
            result[key].add(dll(string(row[3] if index==1 else row[1])))
        need(terminated,'Unterminated import directory')
    rva,size=directory(0)
    if rva:
        need(size>=40,'Invalid export directory');row=at('<IIHHIIIIIII',rva);count,funcs=row[6],row[8]
        need(count<=65536,'Export count limit')
        for i in range(count):
            f=at('<I',funcs+i*4)[0]
            if rva<=f<rva+size:
                value=string(f);name,sep,symbol=value.rpartition('.');need(sep and symbol,'Invalid forwarded export')
                result['forwarders'].add(dll(name if name.endswith('.dll') else name+'.dll'))
    return {k:sorted(v) for k,v in result.items()}

def dependencies(row):return set().union(*map(set,row.values()))

def inspect(name,raw,local,system32):
    row=pe(raw);resolution={}
    for n in sorted(dependencies(row)):
        if n in local:resolution[n]='official Python archive'
        elif api(n):resolution[n]='Windows API contract; loader test required'
        elif n in SYSTEM:
            need((system32/n).is_file(),'Missing Windows system DLL: '+n);resolution[n]='Windows System32'
        else:raise ValueError('Unresolved native dependency: '+name+' -> '+n)
    return {'sha256':sha(raw),'bytes':len(raw),**row,'resolution':resolution}

def runtime(archive,system32):
    raw=data(archive);need(sha(raw)==PYTHON_SHA,'Python archive digest mismatch')
    import io
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        items=z.infolist();names=[i.filename for i in items]
        need(len(items)<=100 and sum(i.file_size for i in items)<=MAX and len(set(n.lower() for n in names))==len(names),'Python archive bounds/collision')
        need(all(re.fullmatch(r'[A-Za-z0-9_.-]+',n) and n not in ('.','..') for n in names),'Nonflat Python archive')
        all_files={n.lower():z.read(n) for n in names}
    binaries={n:b for n,b in all_files.items() if Path(n).suffix in NATIVE}
    need({'python.exe','python314.dll','python3.dll','_sqlite3.pyd','sqlite3.dll','vcruntime140.dll'}<=set(binaries) and 'license.txt' in all_files,'Incomplete official Python runtime')
    need(not any(n in SYSTEM or api(n) for n in binaries),'Bundled system DLL shadow')
    return all_files,{n:inspect(n,b,set(binaries),system32) for n,b in sorted(binaries.items())}

def verify(archive,system32,engine=None,payload=None):
    files,rows=runtime(archive,system32);receipt={'python_zip_sha256':PYTHON_SHA,'runtime':rows,'scope':'PE imports/delay imports/forwarders; not all dynamic loads or offline proof'}
    if payload is not None:
        need(engine is None,'Select one engine path');engine=payload/'app/engine.exe'
        items=list((payload/'runtime').iterdir());actual={p.name.lower():data(p) for p in items};need(len(items)==len(actual) and actual==files,'Extracted Python differs from official archive')
        actual_native={p.relative_to(payload).as_posix().lower() for p in payload.rglob('*') if p.is_file() and p.suffix.lower() in NATIVE}
        expected={'runtime/'+n for n in rows}|{'app/engine.exe'};need(actual_native==expected,'Unexpected native payload inventory')
    if engine is not None:
        receipt['engine']=inspect('engine.exe',data(engine),set(),system32)
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--python-zip',type=Path,required=True);p.add_argument('--system32',type=Path,required=True);p.add_argument('--engine',type=Path);p.add_argument('--payload',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
    receipt=verify(a.python_zip,a.system32,a.engine,a.payload);s=json.dumps(receipt,sort_keys=True,indent=2)+'\n'
    if a.out:a.out.write_text(s,encoding='utf-8')
    print('BCE023_R2_PE '+json.dumps(receipt,sort_keys=True),flush=True)
