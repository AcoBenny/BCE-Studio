"""Synthetic filesystem and subprocess fixtures; not actual Rust or Windows qualification."""
import tempfile, unittest, hashlib, subprocess, json, io, tarfile
from pathlib import Path
from unittest.mock import patch
import release_gate as R

class RustNotices(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.sysroot=Path(self.tmp.name)/'sysroot'
        self.root=self.sysroot/'share/doc/rust'; self.licenses=self.root/'licenses'
        self.licenses.mkdir(parents=True)
        self.pins={}
        for name in R.RUST_REUSE_PINS:
            data=('synthetic fixture only: '+name).encode()
            (self.licenses/name).write_bytes(data);self.pins[name]=R.gitsha(data)
        for n in ('COPYRIGHT.html','COPYRIGHT-library.html'):
            (self.root/n).write_bytes(b'<!DOCTYPE html><html>synthetic copyright</html>')
        (self.sysroot/'bin').mkdir();(self.sysroot/'bin/rustc.exe').write_bytes(b'fixture only, never executed')
        self.verbose=f'rustc {R.RUST_RELEASE}\ncommit-hash: {R.RUST_COMMIT}\nhost: {R.RUST_HOST}\nrelease: {R.RUST_RELEASE}'
    def read(self):
        with patch.object(R,'RUST_REUSE_PINS',self.pins): return R.rust_notices(self.sysroot)
    def test_inventory_and_hashes(self):
        rows,payload=self.read();self.assertEqual(len(rows),14)
        for record,(path,data) in zip(rows,payload):
            self.assertEqual(record['path'],path);self.assertEqual(record['sha256'],hashlib.sha256(data).hexdigest())
            if path.startswith('share/doc/rust/licenses/'):
                self.assertEqual(record['source_git_blob'],self.pins[Path(path).name])
    def test_missing_apache(self):
        (self.licenses/'Apache-2.0.txt').unlink()
        with self.assertRaisesRegex(ValueError,'inventory mismatch'):self.read()
    def test_missing_library_copyright(self):
        (self.root/'COPYRIGHT-library.html').unlink()
        with self.assertRaisesRegex(ValueError,'Linked Rust copyright|Missing or oversized'):self.read()
    def test_tampered_mit(self):
        (self.licenses/'MIT.txt').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError,'blob mismatch: MIT.txt'):self.read()
    def test_extra_notice(self):
        (self.licenses/'unreviewed.txt').write_bytes(b'extra')
        with self.assertRaisesRegex(ValueError,'inventory mismatch'):self.read()
    def test_legacy_or_cargo_notice_cannot_substitute(self):
        (self.licenses/'Apache-2.0.txt').unlink()
        (self.root/'LICENSE-APACHE').write_bytes(b'legacy')
        cargo=self.sysroot/'share/doc/cargo';cargo.mkdir();(cargo/'LICENSE-APACHE').write_bytes(b'cargo')
        with self.assertRaisesRegex(ValueError,'inventory mismatch'):self.read()
    def test_symlink_refused(self):
        name='MIT.txt';target=self.root/'elsewhere';target.write_bytes((self.licenses/name).read_bytes());(self.licenses/name).unlink()
        try:(self.licenses/name).symlink_to(target)
        except OSError:self.skipTest('Host cannot create symlink')
        with self.assertRaisesRegex(ValueError,'Linked Rust REUSE text'):self.read()
    def test_unlinked_without_path_is_junction_api(self):
        path=self.root/'ordinary';path.write_text('fixture')
        with patch.object(R.Path,'is_junction',None,create=True):
            self.assertTrue(R.unlinked(path))
            self.assertFalse(R.unlinked(path/'missing'))
    def test_copyright_format(self):
        (self.root/'COPYRIGHT.html').write_bytes(b'not an html document')
        with self.assertRaisesRegex(ValueError,'Unexpected Rust copyright HTML'):self.read()
    def test_real_pins_reject_fixture_bytes(self):
        with self.assertRaisesRegex(ValueError,'source blob mismatch'):R.rust_notices(self.sysroot)
    def fake_run(self,args,**kwargs):
        if args[0]=='cargo':value=f'cargo {R.RUST_RELEASE} (fixture)'
        elif args[1:]==['--print','sysroot']:value=str(self.sysroot)
        else:value=self.verbose
        return subprocess.CompletedProcess(args,0,value,'')
    def test_identity_matches(self):
        with patch.object(R.subprocess,'run',side_effect=self.fake_run) as mock:
            self.assertEqual(R.rust_identity(self.sysroot)['commit-hash'],R.RUST_COMMIT);self.assertEqual(mock.call_count,4)
    def test_identity_changed(self):
        self.verbose=self.verbose.replace(R.RUST_COMMIT,'0'*40)
        with patch.object(R.subprocess,'run',side_effect=self.fake_run):
            with self.assertRaisesRegex(ValueError,'identity changed'):R.rust_identity(self.sysroot)
    def test_sysroot_mismatch(self):
        def wrong(args,**kw):
            if args[1:]==['--print','sysroot']:return subprocess.CompletedProcess(args,0,str(self.root),'')
            return self.fake_run(args,**kw)
        with patch.object(R.subprocess,'run',side_effect=wrong):
            with self.assertRaisesRegex(ValueError,'sysroot mismatch'):R.rust_identity(self.sysroot)
    def test_direct_executable_mismatch(self):
        def wrong(args,**kw):
            if args[0].endswith('rustc.exe'):return subprocess.CompletedProcess(args,0,'different','')
            return self.fake_run(args,**kw)
        with patch.object(R.subprocess,'run',side_effect=wrong):
            with self.assertRaisesRegex(ValueError,'executable identity mismatch'):R.rust_identity(self.sysroot)
    def test_cargo_version_mismatch(self):
        def wrong(args,**kw):
            if args[0]=='cargo':return subprocess.CompletedProcess(args,0,'cargo 0.0.0','')
            return self.fake_run(args,**kw)
        with patch.object(R.subprocess,'run',side_effect=wrong):
            with self.assertRaisesRegex(ValueError,'Cargo version changed'):R.rust_identity(self.sysroot)
    def test_existing_crate_policy_unchanged(self):
        for expr in ('GPL-3.0-only','MIT OR GPL-3.0-only','MIT WITH unknown'):
            with self.assertRaises(ValueError):R.policy(expr)
        R.policy('MIT OR Apache-2.0')
    def test_collect_receipt_with_synthetic_39_crates(self):
        # Actual collect(), tarfile and digest checks; synthetic inputs and mocked
        # interpreter identity only, no claim of actual license clearance.
        cache=Path(self.tmp.name)/'cache'/'idx';cache.mkdir(parents=True)
        lock=Path(self.tmp.name)/'Cargo.lock';out=Path(self.tmp.name)/'out'
        entries=[]
        for i in range(39):
            name=f'fixture{i}';label=name+'-1.0.0';p=cache/(label+'.crate')
            with tarfile.open(p,'w:gz') as t:
                for n,b in [('Cargo.toml',f'[package]\nname="{name}"\nversion="1.0.0"\nlicense="MIT"\n'.encode()),('LICENSE',b'fixture license')]:
                    m=tarfile.TarInfo(label+'/'+n);m.size=len(b);t.addfile(m,io.BytesIO(b))
            entries.append(f'[[package]]\nname="{name}"\nversion="1.0.0"\nsource="registry+https://github.com/rust-lang/crates.io-index"\nchecksum="{R.sha(p.read_bytes())}"\n')
        lock.write_text('\n'.join(entries));py=Path(self.tmp.name)/'python.zip'
        with patch.object(R,'RUST_REUSE_PINS',self.pins),patch.object(R,'LOCK_GIT',R.gitsha(lock.read_bytes())),patch.object(R,'python_input',return_value={'scope':'synthetic'}),patch.object(R.subprocess,'run',side_effect=self.fake_run),patch('builtins.print'):
            R.collect(lock,cache.parent,self.sysroot,py,out)
        receipt=json.loads((out/'license_receipt.json').read_text());self.assertEqual(len(receipt['crates']),39);self.assertEqual(len(receipt['rust_notices']),14)
        self.assertEqual(receipt['notices_sha256'],R.sha((out/'THIRD_PARTY_NOTICES.txt').read_bytes()))
        self.assertEqual(receipt['rust_identity']['commit-hash'],R.RUST_COMMIT)
if __name__=='__main__':unittest.main(verbosity=2)
