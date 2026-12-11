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

def native():
    if os.name!='nt':raise RuntimeError('Native Windows required')
    root=T._programdata();registered=T._registered(root)
    if not registered:raise RuntimeError('DEFENDER_TRUST_HOLD real registered provider not observed')
    # No DLL is loaded by the test. Verify actual registered bytes and reject changed copy.
    good=Path(registered[0]);label,receipt=T.verify_defender(good)
    import json
    print('BCE_SDM_DEFENDER_NATIVE '+json.dumps({'module':good.name,'classification':label,'trust':receipt},sort_keys=True),flush=True)
    with tempfile.TemporaryDirectory(prefix='bce-defender-fixture-') as td:
        fake=Path(td)/'MpOAV.dll';fake.write_bytes(b'unsigned test fixture')
        try:T._verify_file(fake)
        except ValueError as e:
            if 'WinVerifyTrust' not in str(e):raise AssertionError('Signature rejection was not reached') from e
            print('BCE_SDM_UNSIGNED_REJECTED '+str(e),flush=True)
        else:raise AssertionError('Unsigned file accepted')
        shutil.copyfile(good,fake)
        with fake.open('r+b') as f:
            # Mutate the signed PE header, never execute this copy.
            f.seek(0);first=f.read(1);f.seek(0);f.write(bytes([first[0]^1]))
        try:T._verify_file(fake)
        except ValueError as e:
            if 'WinVerifyTrust' not in str(e):raise AssertionError('Signature rejection was not reached') from e
            print('BCE_SDM_TAMPER_REJECTED '+str(e),flush=True)
        else:raise AssertionError('Changed signed file accepted')
    print('BCE_SDM_DEFENDER_NATIVE PASS real signature and two negative files',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--native',action='store_true');a=p.parse_args()
    if a.native:native()
    else:
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Policy))
        raise SystemExit(0 if result.wasSuccessful() else 1)
