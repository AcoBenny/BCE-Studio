"""Policy and explicit hosted native signature tests; no AV changes, no fake module loading."""
import argparse, os, shutil, tempfile, unittest
from pathlib import Path, PureWindowsPath
import defender_trust as T
import sdm_entry as S

ROOT=r'C:\ProgramData'
GOOD=ROOT+r'\Microsoft\Windows Defender\Platform\4.18.26100.4-0\MpOAV.dll'
PROOF={'authenticode':0,'microsoft_root':True,'organization':'Microsoft Corporation','publisher':'Microsoft Windows Publisher','cache_only':True,'sha256':'a'*64,'revocation':'not checked'}

class Policy(unittest.TestCase):
    def accept(self,path=GOOD,registered=(GOOD,),evidence=None):
        return T.trust_policy(path,ROOT,registered,PROOF if evidence is None else evidence)
    def test_registered_signed_provider(self):
        self.assertIn('Microsoft Defender AMSI',self.accept())
        self.assertIn('Microsoft Defender AMSI',self.accept(GOOD.lower()))
    def test_automatic_platform_update(self):
        path=GOOD.replace('4.18.26100.4-0','4.18.27000.1-0')
        self.assertTrue(T.defender_shape(path,ROOT))
        self.assertIn('Microsoft Defender AMSI',self.accept(path,(path,)))
    def test_same_name_wrong_location(self):
        for p in (r'C:\Users\Public\MpOAV.dll',r'C:\ProgramData\MpOAV.dll',r'C:\ProgramData\Microsoft\Windows Defender\PlatformX\4.18.26100.4-0\MpOAV.dll',GOOD.replace('Platform\\','Platform\\nested\\'),r'\\server\share\MpOAV.dll'):
            with self.subTest(p=p),self.assertRaises(ValueError):self.accept(p,(p,))
    def test_wrong_name_version_ads_traversal(self):
        for p in (GOOD.replace('MpOAV.dll','extra.dll'),GOOD.replace('MpOAV.dll','vcruntime140.dll'),GOOD.replace('4.18.26100.4-0','latest'),GOOD+':hidden',GOOD.replace('4.18.26100.4-0','..')):
            with self.subTest(p=p),self.assertRaises(ValueError):self.accept(p,(p,))
    def test_unregistered(self):
        with self.assertRaisesRegex(ValueError,'not registered'):self.accept(registered=())
    def test_signature_failure(self):
        for rc in (1,0x800B0100,0x80096010,0x800B0109):
            with self.subTest(rc=rc),self.assertRaises(ValueError):self.accept(evidence={**PROOF,'authenticode':rc})
    def test_unknown_root_or_publisher(self):
        for delta in ({'microsoft_root':False},{'organization':'Other Corporation'},{'publisher':'Unknown'},{'publisher':'Microsoft Windows Publisher (fake)'}):
            with self.subTest(delta=delta),self.assertRaises(ValueError):self.accept(evidence={**PROOF,**delta})
    def test_incomplete_receipt(self):
        for delta in ({'cache_only':False},{'sha256':''}):
            with self.subTest(delta=delta),self.assertRaises(ValueError):self.accept(evidence={**PROOF,**delta})
    def test_existing_origin_guards(self):
        ns={'__name__':'fixture'};exec(compile(S.derive_probe(),'fixture','exec'),ns)
        runtime=Path('/kit/runtime');windows=Path('/Windows')
        def reject(path):raise AssertionError('external verifier must not be used')
        self.assertEqual(ns['origin'](runtime/'vcruntime140.dll',runtime,windows,{'vcruntime140.dll'},reject),'package')
        self.assertIn('Windows path',ns['origin'](windows/'System32/kernel32.dll',runtime,windows,set(),reject))
        for p in (windows/'System32/vcruntime140.dll',Path('/tools/sqlite3.dll')):
            with self.assertRaises(ValueError):ns['origin'](p,runtime,windows,{'sqlite3.dll'},reject)
        with self.assertRaises(ValueError):ns['origin'](Path('/tools/extra.dll'),runtime,windows,set())
        with self.assertRaises(ValueError):ns['origin'](Path('/tools/MpOAV.dll'),runtime,windows,set(),lambda p:T.trust_policy(p,ROOT,(str(p),),PROOF))

    def test_registration_variants(self):
        for value,kind in ((GOOD,1),('"'+GOOD+'"',1),(GOOD,2),('"'+GOOD.replace(ROOT,'%ProgramData%')+'"',2),(GOOD.replace(ROOT,'%programdata%'),2)):
            with self.subTest(value=value,kind=kind):
                path,reason=T.registration_path(value,kind,ROOT)
                self.assertEqual((PureWindowsPath(path),reason),(PureWindowsPath(GOOD),'MATCH'))
        for value,kind in ((GOOD,7),(GOOD.replace(ROOT,'%TEMP%'),2),(GOOD.replace(ROOT,'%ProgramData%'),1),(GOOD+' /arg',1),('"'+GOOD+'" /arg',2),(GOOD.replace('Platform\\','Platform\\.\\'),1),(GOOD+'\0',1)):
            with self.subTest(value=value,kind=kind):
                self.assertIsNone(T.registration_path(value,kind,ROOT)[0])
    def test_discovery_diagnostics(self):
        class Key:
            def __init__(self,name):self.name=name
            def __enter__(self):return self
            def __exit__(self,*args):pass
        class Registry:
            KEY_READ=1;KEY_WOW64_64KEY=256;KEY_WOW64_32KEY=512;HKEY_LOCAL_MACHINE=1
            id='2781761e-28e0-4109-99fe-b9d127c57afe'
            mode='match'
            def OpenKey(self,root,name,reserved,flags):
                self.flags=flags
                if self.mode=='denied':raise PermissionError()
                if self.mode=='absent':raise FileNotFoundError()
                if name.endswith('InprocServer32'):
                    assert '{'+self.id+'}' in name
                    if self.mode=='missing_com':raise FileNotFoundError()
                return Key(name)
            def QueryInfoKey(self,key):return (0 if self.mode=='empty' else 1,0,0)
            def EnumKey(self,key,i):return self.id if self.mode!='invalid' else 'invalid'
            def QueryValueEx(self,key,name):return ('"'+GOOD.replace(ROOT,'%ProgramData%')+'"',2)
        r=Registry()
        paths,receipt=T._discover(ROOT,64,r)
        self.assertEqual(paths,[GOOD]);self.assertEqual(receipt['status'],'MATCH');self.assertEqual(r.flags,257)
        paths,receipt=T._discover(ROOT,32,r)
        self.assertEqual(receipt['view'],32);self.assertEqual(r.flags,513)
        for mode,reason,status in (('denied','PROVIDERS_KEY_DENIED','INCOMPLETE'),('absent','PROVIDERS_KEY_MISSING','NO_MATCH_OBSERVED'),('empty','EMPTY_PROVIDER_LIST','NO_MATCH_OBSERVED'),('invalid','INVALID_CLSID','NO_MATCH_OBSERVED'),('missing_com','COM_KEY_MISSING','NO_MATCH_OBSERVED')):
            r.mode=mode;paths,receipt=T._discover(ROOT,64,r)
            self.assertEqual(paths,[]);self.assertEqual(receipt['status'],status);self.assertIn(reason,receipt['reasons'])


    def test_receipt_coverage(self):
        import json
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'sdm.log';b=Path(td)/'installed.log'
            base={'modules':[{'name':'vcruntime140.dll','origin':'package'}],
                  'socket_events':{'socket.bind':1,'socket.connect':1}}
            def write(path,rows):
                path.write_text(''.join('BCE023_R2_RUNTIME '+json.dumps(row)+'\n' for row in rows),encoding='utf-8')
            write(a,[base,base]);write(b,[base]);self.assertEqual(observed_receipts((a,b)),set())
            verified={**base,'modules':base['modules']+[{'name':'MpOAV.dll','origin':'Microsoft Defender AMSI (offline Authenticode; current revocation not checked)','trust':PROOF}]}
            write(a,[base,verified]);self.assertEqual(observed_receipts((a,b)),{'a'*64})
            invalid={**verified,'modules':base['modules']+[{'name':'MpOAV.dll','origin':'Microsoft Defender AMSI','trust':{**PROOF,'microsoft_root':False}}]}
            write(a,[base,invalid])
            with self.assertRaises(ValueError):observed_receipts((a,b))
            write(a,[base])
            with self.assertRaises(ValueError):observed_receipts((a,b))

def diagnostics():
    import json
    root=T._programdata()
    for view in (64,32):
        _,receipt=T._discover(root,view)
        print('BCE_SDM_AMSI_DISCOVERY '+json.dumps(receipt,sort_keys=True),flush=True)

def observed_receipts(logs):
    import json
    receipts=[]
    for path in logs:
        # PowerShell Tee-Object output in pwsh is UTF-8.
        rows=[]
        for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('BCE023_R2_RUNTIME '):
                row=json.loads(line.split(' ',1)[1])
                if not isinstance(row.get('modules'),list) or not row['modules']:raise ValueError('Invalid runtime receipt')
                events=row.get('socket_events',{})
                if not all(type(events.get(k)) is int and events[k]>0 for k in ('socket.bind','socket.connect')):raise ValueError('Missing loopback receipt')
                if not any(m.get('name','').casefold()=='vcruntime140.dll' and m.get('origin')=='package' for m in row['modules']):raise ValueError('Missing packaged runtime receipt')
                rows.append(row)
        receipts.append(rows)
    if len(receipts)!=2 or len(receipts[0])!=2 or len(receipts[1])!=1:
        raise ValueError('Expected healthy, recovered, installed runtime receipts')
    hashes=set()
    for group in receipts:
        for row in group:
            for module in row['modules']:
                if 'trust' in module:
                    proof=module['trust']
                    if module['name'].casefold()!='mpoav.dll' or not module['origin'].startswith('Microsoft Defender AMSI'):
                        raise ValueError('Unexpected external trust receipt')
                    if proof.get('authenticode')!=0 or proof.get('microsoft_root') is not True or proof.get('cache_only') is not True or proof.get('organization')!='Microsoft Corporation' or proof.get('publisher') not in ('Microsoft Windows','Microsoft Windows Publisher','Microsoft Corporation'):
                        raise ValueError('Incomplete native trust receipt')
                    import re
                    digest=proof.get('sha256','')
                    if not re.fullmatch('[a-f0-9]{64}',digest):raise ValueError('Invalid trust digest')
                    hashes.add(digest)
    return hashes

def negative(path,label):
    try:T._verify_file(path)
    except ValueError as e:
        if 'WinVerifyTrust' not in str(e):raise AssertionError('Signature rejection was not reached') from e
        if label=='TAMPER' and '0x80096010' not in str(e).lower():raise AssertionError('Expected TRUST_E_BAD_DIGEST for changed PE') from e
        print('BCE_SDM_'+label+'_REJECTED '+str(e),flush=True)
    else:raise AssertionError('Invalid signature accepted: '+label)

def native(logs):
    import json,hashlib
    if os.name!='nt':raise RuntimeError('Native Windows required')
    hashes=observed_receipts(logs)
    diagnostics()
    with tempfile.TemporaryDirectory(prefix='bce-defender-fixture-') as td:
        fake=Path(td)/'MpOAV.dll';fake.write_bytes(b'unsigned test fixture')
        negative(fake,'UNSIGNED')
        if not hashes:
            print('BCE_SDM_DEFENDER_PROCESS_COVERAGE NOT_OBSERVED; core runtime QA complete; Defender compatibility HOLD',flush=True)
            return 2
        root=T._programdata();registered=T._registered(root)
        verified=set()
        for candidate in registered:
            good=Path(candidate)
            # Match the exact observed bytes, not a random installed provider.
            try:label,receipt=T.verify_defender(good)
            except (OSError,ValueError):
                print('BCE_SDM_REGISTERED_CANDIDATE_HOLD',flush=True)
                continue
            digest=receipt['sha256']
            if digest not in hashes or digest in verified:continue
            shutil.copyfile(good,fake)
            with fake.open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=digest:raise ValueError('Tamper fixture identity mismatch')
            # Keep the PE format and signature directory intact: alter a signed
            # section byte, not the certificate table or excluded checksum.
            import struct
            with fake.open('r+b') as f:
                raw=f.read(64);pe=struct.unpack_from('<I',raw,60)[0]
                f.seek(pe);header=f.read(24)
                if len(header)!=24 or header[:4]!=b'PE\x00\x00':raise ValueError('Invalid native PE fixture')
                sections=struct.unpack_from('<H',header,6)[0];optional=struct.unpack_from('<H',header,20)[0]
                if not 1<=sections<=96:raise ValueError('PE section count')
                f.seek(pe+24+optional);target=None
                for _ in range(sections):
                    row=f.read(40)
                    if len(row)!=40:raise ValueError('Truncated PE section')
                    size,offset=struct.unpack_from('<II',row,16)
                    if row[:8].rstrip(b'\x00')==b'.text' and size>0 and offset>0 and offset+size<=fake.stat().st_size:target=offset
                if target is None:raise ValueError('Signed code section not found')
                f.seek(target);first=f.read(1);f.seek(target);f.write(bytes([first[0]^1]))
            negative(fake,'TAMPER')
            verified.add(digest)
            print('BCE_SDM_DEFENDER_NATIVE '+json.dumps({'module':good.name,'classification':label,'trust':receipt},sort_keys=True),flush=True)
        if verified!=hashes:raise ValueError('DEFENDER_TRUST_HOLD observed module digest not requalified')
    print('BCE_SDM_DEFENDER_PROCESS_COVERAGE PASS; exact observed signatures and native negative files',flush=True)
    return 0

if __name__=='__main__':
    p=argparse.ArgumentParser()
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--native',nargs=2,metavar=('SDM_LOG','LIFECYCLE_LOG'))
    mode.add_argument('--discover-only',action='store_true')
    a=p.parse_args()
    if a.discover_only:diagnostics()
    elif a.native:raise SystemExit(native(a.native))
    else:
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Policy))
        raise SystemExit(0 if result.wasSuccessful() else 1)
