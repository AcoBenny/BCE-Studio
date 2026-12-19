"""H3 only: real SQLite, profile ZIPs, committed synthetic Brain; no conversion."""
import hashlib, json, os, shutil, sqlite3, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'bce-executable-memory/BCE-FCR015'))
import hybrid_engine as he
import registry_validation as rv
import studio_product as sp
import operation_report as report
A=HERE.parent/'c15/tiny-mixed.bcebrain'
AH='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
X=dict(status='EXPERIMENTAL_GENERATION',stop_reason='TOKEN_LIMIT',text='private output')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

class H3(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.p=sp.Profile(self.root,'alpha');self.p.create(budget_mib=1)
    def seed(self):
        with self.p.registry() as r:
            return r.activate('text',A,AH)['revision']
    def observe(self,r,prompt='ab',persist=True):
        with patch.object(he,'direct_text',return_value=X):
            return r.text(AH,prompt,3,A,persist=persist)
    def test_private_service_no_history_or_reuse(self):
        self.seed()
        out=sp.run(self.p,A,AH,'ab',3,route='C19')
        self.assertIs(out['persisted'],False);self.assertIs(out['provisional'],True)
        with self.p.registry() as r:
            self.assertEqual(r.status()['entries'],[])
            self.observe(r);self.observe(r)
            old=r.status()
            self.assertEqual(r.text(AH,'ab',3,persist=True)['route'],'EXACT_NEURAL_REUSE')
            self.assertEqual(r.text(AH,'ab',3)['route'],'UNKNOWN')
            self.assertFalse(self.observe(r,'secret',False)['persisted'])
            self.assertEqual(r.status(),old)
        self.assertNotIn(b'secret',self.p.db.read_bytes())
        self.assertNotIn('text',report.redact(out)['result'])
    def test_backup_default_and_restore_identity(self):
        self.seed()
        with self.p.registry() as r:
            self.observe(r);self.observe(r);old_stamp=r.stamp;old=r.status()
        safe=self.root/'safe.zip';e=self.p.export(safe)
        self.assertFalse(e['includes_history'])
        with zipfile.ZipFile(safe) as z:self.assertEqual(set(z.namelist()),{'manifest.json','config.json'})
        target=self.root/'private.zip';b=self.p.export(target,include_history=True)
        self.assertTrue(b['includes_history'])
        other=sp.Profile(self.root,'restored');other.restore(target,b['sha256'])
        with other.registry() as r:
            self.assertNotEqual(r.stamp,old_stamp)
            self.assertEqual(r.status()['entries'],old['entries'])
            self.assertIsNone(r.head('text',AH))
            r.activate('text',A,AH)
            self.assertEqual(r.text(AH,'ab',3,persist=True)['route'],'UNKNOWN')
            self.assertEqual(self.observe(r)['observation_state'],'PENDING')
        with self.p.registry() as r:self.assertEqual(r.status(),old)
        self.assertFalse((other.path/'rights').exists())
    def test_corrupt_semantic_reopen_refuses_without_repair(self):
        self.seed()
        with self.p.registry() as r:
            self.observe(r);r.db.execute('update c19_entry set count=2')
        before=digest(self.p.db)
        with self.assertRaises(ValueError):
            with self.p.registry():pass
        self.assertEqual(digest(self.p.db),before)
        with self.assertRaises(ValueError):self.p.export(self.root/'bad.zip',include_history=True)
        self.assertFalse((self.root/'bad.zip').exists())
    def test_forged_archive_recomputed_hash_refused(self):
        self.seed()
        archive=self.root/'source.zip';self.p.export(archive,include_history=True)
        with zipfile.ZipFile(archive) as z:members={n:z.read(n) for n in z.namelist()}
        db=self.root/'forged.sqlite';db.write_bytes(members[self.p.db.name])
        with sqlite3.connect(db) as c:c.execute('update c19_head set revision=999')
        members[self.p.db.name]=db.read_bytes()
        manifest=json.loads(members['manifest.json'])
        manifest['members'][self.p.db.name]={'bytes':len(members[self.p.db.name]),'sha256':digest(db)}
        members['manifest.json']=rv.encoded(manifest)
        forged=self.root/'forged.zip'
        with zipfile.ZipFile(forged,'w') as z:
            for n,b in members.items():z.writestr(n,b)
        original=digest(self.p.db);other=sp.Profile(self.root,'bad')
        with self.assertRaises(ValueError):other.restore(forged,digest(forged))
        self.assertFalse(other.path.exists());self.assertEqual(digest(self.p.db),original)
    def test_event_reserve_invalidate_and_export(self):
        rev=self.seed()
        with self.p.registry() as r:
            # real journal rows up to a deliberately small policy cap
            with patch.object(rv,'MAX_EVENTS',66):
                r.rollback('text',rev)
                with self.assertRaisesRegex(ValueError,'recovery event reserve'):r.rollback('text',rev)
                r.invalidate('text',rev)
            self.assertEqual(r.status()['events'],3)
        self.assertTrue(self.p.export(self.root/'recovery.zip',include_history=True)['includes_history'])
    def test_page_reserve_refuses_new_writes(self):
        rev=self.seed()
        with self.p.registry() as r:
            old=r.status()
            with patch.object(r,'page_cap',r.db.execute('pragma page_count').fetchone()[0]):
                with self.assertRaisesRegex(ValueError,'page reserve'):self.observe(r)
                self.assertEqual(r.status(),old)
                r.invalidate('text',rev)
    def test_restore_failure_preserves_existing_and_cleans_owned_links(self):
        self.seed();archive=self.root/'profile.zip';e=self.p.export(archive,include_history=True)
        old=digest(self.p.db);other=sp.Profile(self.root,'new');link=os.link
        def fail(src,dst,*a,**kw):
            if Path(dst)==other.path/'config.json':raise OSError('injected publish failure')
            return link(src,dst,*a,**kw)
        with patch.object(sp.os,'link',side_effect=fail):
            with self.assertRaises(OSError):other.restore(archive,e['sha256'])
        self.assertFalse(other.path.exists());self.assertEqual(digest(self.p.db),old)
        other.restore(archive,e['sha256'])
        self.assertEqual(other.config(),self.p.config())
    def test_foreign_schema_not_initialized(self):
        with sqlite3.connect(self.p.db) as c:c.execute('create table rogue (data text)')
        old=digest(self.p.db)
        with self.assertRaises(ValueError):
            with self.p.registry():pass
        self.assertEqual(digest(self.p.db),old)
        self.assertFalse(Path(str(self.p.db)+'.identity').exists())
    def test_c25_scope_excludes_private_history(self):
        import c25_scope
        c25_scope.check_operation('product-export',{'include_history':False})
        with self.assertRaises(ValueError):c25_scope.check_operation('product-export',{'include_history':True})
        with self.assertRaises(ValueError):c25_scope.check_operation('product-run',{'route':'C19','persist':True})
    def test_linked_identity_refused(self):
        self.seed()
        identity=Path(str(self.p.db)+'.identity')
        os.link(identity,self.root/'alias')
        with self.assertRaises(ValueError):
            with self.p.registry():pass
if __name__=='__main__':unittest.main(verbosity=2)
