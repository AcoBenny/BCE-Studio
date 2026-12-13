"""Visible implementer controls; not independent qualification."""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from registry import Store, initialize_lab, C, B, S, MAX_RECORDS, digest

class RegistryTests(unittest.TestCase):
    def test_persistence_and_negative_learning(self):
        with tempfile.TemporaryDirectory() as d:
            p=initialize_lab(Path(d)/'lab')
            with Store(p) as s:
                _,db,_=s.open()
                original=B.sha(B.file_state(db))
                raw='{}'
                preview=s.preview_proposal('unregistered-source',raw)
                self.assertEqual(preview['record']['status'],'INSUFICIENT')
                s.commit_proposal('unregistered-source',raw,preview['approval'],True)
                self.assertEqual(B.sha(B.file_state(s.open()[1])),original)
                bad=dict(C.SOURCES['voltage-c0']['proposal'],value='25')
                raw=json.dumps(bad)
                preview=s.preview_proposal('voltage-c0',raw)
                self.assertEqual(preview['record']['status'],'INVALID')
                s.commit_proposal('voltage-c0',raw,preview['approval'],True)
                self.assertEqual(B.sha(B.file_state(s.open()[1])),original)
                raw=json.dumps(C.SOURCES['voltage-c0']['proposal'])
                preview=s.preview_proposal('voltage-c0',raw)
                self.assertEqual(preview['record']['status'],'VALID')
                with self.assertRaises(ValueError):
                    s.commit_proposal('voltage-c0',raw,preview['approval'],False)
                with self.assertRaises(ValueError):
                    s.commit_proposal('voltage-c0',raw,'0'*64,True)
                s.commit_proposal('voltage-c0',raw,preview['approval'],True)
                result=s.query(['voltage','c0','?v'])
                self.assertTrue(result['verified'])
                self.assertEqual(result['matches'],[['voltage','c0','24']])
                cid=preview['record']['cell_id']
                revision=s.open()[0]
            with Store(p) as s:
                self.assertEqual(s.open()[0],revision)
                self.assertEqual([x['effective_status'] for x in s.registry()['records']],['INSUFICIENT','INVALID','VALID'])
                self.assertTrue(s.query(['voltage','c0','?v'])['verified'])
                s.revoke(cid,revision)
                self.assertEqual(s.registry()['records'][-1]['effective_status'],'REVOKED')
                self.assertFalse(s.query(['voltage','c0','?v'])['verified'])

    def test_history_restore_preserves_learning(self):
        with tempfile.TemporaryDirectory() as d:
            p=initialize_lab(Path(d)/'lab')
            with Store(p) as s:
                first=s.open()[0]
                raw=json.dumps(C.SOURCES['voltage-c0']['proposal'])
                preview=s.preview_proposal('voltage-c0',raw)
                s.commit_proposal('voltage-c0',raw,preview['approval'],True)
                self.assertEqual(len(s.history()),2)
                restore=s.restore_preview(first)
                s.restore(first,restore['digest'])
                self.assertEqual(len(s.history()),3)
                self.assertEqual(s.registry()['records'][0]['effective_status'],'REVOKED')
                self.assertFalse(s.query(['voltage','c0','?v'])['verified'])

    def test_stale_preview_and_lab_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):Store(Path(d))
            p=initialize_lab(Path(d)/'lab')
            with Store(p) as s:
                a=s.preview_proposal('unregistered','{}')
                b=s.preview_proposal('other','{}')
                s.commit_proposal('other','{}',b['approval'],True)
                with self.assertRaises(ValueError):
                    s.commit_proposal('unregistered','{}',a['approval'],True)
                self.assertEqual(len(s.registry()['records']),1)

    def test_rule_admission_requires_studio_premises(self):
        self.assertEqual(C.SC, S.SC)
        with tempfile.TemporaryDirectory() as d:
            p = initialize_lab(Path(d) / 'lab')
            raw = json.dumps(C.SOURCES['power-v1']['proposal'])
            goal = ['power', 'c1', '?v']
            with Store(p) as s:
                before = B.file_state(s.open()[1])
                missing = s.preview_proposal('power-v1', raw)
                self.assertEqual(missing['record']['status'], 'INSUFICIENT')
                s.commit_proposal('power-v1', raw, missing['approval'], True)
                self.assertEqual(B.file_state(s.open()[1]), before)
                seed = {'source': 'Independent synthetic premises', 'rules': ['ohm-current'],
                        'facts': [['voltage', 'c1', '12'], ['resistance', 'c1', '3']]}
                s.commit(seed, s.preview(seed)['digest'])
                self.assertEqual(s.query(goal)['status'], 'UNKNOWN')
                preview = s.preview_proposal('power-v1', raw)
                self.assertEqual(preview['record']['status'], 'VALID')
                self.assertEqual(len(preview['record']['validation']['checks']), 9)
                with self.assertRaises(ValueError):
                    s.commit_proposal('power-v1', raw, missing['approval'], True)
                s.commit_proposal('power-v1', raw, preview['approval'], True)
                result = s.query(goal)
                self.assertTrue(result['verified'])
                self.assertEqual(result['matches'], [['power', 'c1', '48']])
                self.assertIn(preview['record']['cell_id'], [node['cell'] for node in result['proof']])
                conflict = {'source': 'Conflicting synthetic premise', 'facts': [['voltage', 'c1', '6']]}
                s.commit(conflict, s.preview(conflict)['digest'])
                result = s.query(goal)
                self.assertFalse(result['verified'])
                self.assertEqual(result['proof'], [])

    def test_macro_restart_cascade_and_full_history_backup(self):
        with tempfile.TemporaryDirectory() as d:
            p = initialize_lab(Path(d) / 'lab')
            goal = ['power', 'c1', '?v']
            with Store(p) as s:
                seed = {'source': 'Synthetic macro premises', 'rules': ['ohm-current', 'electrical-power'],
                        'facts': [['voltage', 'c1', '12'], ['resistance', 'c1', '3']]}
                base = s.commit(seed, s.preview(seed)['digest'])
                cid = s.clues(base, 'power')['candidates'][0]['id']
                preview = s.consolidate_preview(base, cid, goal)
                with self.assertRaises(ValueError):
                    s.consolidate(base, cid, goal, preview['digest'], False)
                admitted = s.consolidate(base, cid, goal, preview['digest'], True)
                row = s.registry()['records'][0]
                self.assertEqual(row['effective_status'], 'VALID')
                self.assertEqual(row['validation'], preview)
                baseline = s.reuse(admitted, cid, goal)
                self.assertEqual(baseline['matches'], [['power', 'c1', '48']])
                self.assertIn(cid, [node['cell'] for node in baseline['proof']])
            readback = """
import json, sys
from pathlib import Path
from registry import Store
with Store(Path(sys.argv[1])) as store:
    state = store.registry()
    answer = store.reuse(state['revision'], sys.argv[2], json.loads(sys.argv[3]))
    print(json.dumps({'registry': state, 'proof': answer['proof'], 'matches': answer['matches'],
                      'verified': answer['verified']}))
"""
            run = subprocess.run([sys.executable, '-B', '-c', readback, str(p), cid, json.dumps(goal)],
                                 cwd=Path(__file__).parent, check=True, capture_output=True, text=True, timeout=30)
            restarted = json.loads(run.stdout)
            self.assertEqual(restarted['registry'], {'revision': admitted, 'records': [row]})
            self.assertTrue(restarted['verified'])
            self.assertEqual(restarted['proof'], baseline['proof'])
            self.assertEqual(restarted['matches'], baseline['matches'])
            with Store(p) as s:
                dependency = preview['dependencies'][1]
                cascade = s.cascade_preview(admitted, dependency)
                self.assertEqual(set(cascade['removed']), {cid, dependency})
                with self.assertRaises(ValueError):
                    s.revoke(dependency, admitted)
                with self.assertRaises(ValueError):
                    s.cascade(admitted, dependency, '0' * 64, True)
                revoked = s.cascade(admitted, dependency, cascade['digest'], True)
            with Store(p) as s:
                self.assertEqual(s.registry()['records'][0]['effective_status'], 'REVOKED')
                self.assertFalse(s.query(goal)['verified'])
                with self.assertRaises(ValueError):
                    s.reuse(revoked, cid, goal)
                s.restore(admitted, s.restore_preview(admitted)['digest'])
                history = s.history()
                self.assertIn(revoked, [entry['revision'] for entry in history])
                self.assertEqual(s.registry()['records'][0]['effective_status'], 'VALID')
            backup = shutil.copytree(p, Path(d) / 'full-backup')
            with Store(backup) as s:
                self.assertEqual(s.history(), history)
                self.assertEqual(s.reuse(history[0]['revision'], cid, goal)['proof'], baseline['proof'])
                current = s.restore(base, s.restore_preview(base)['digest'])
                repeated = s.consolidate_preview(current, cid, goal)
                with self.assertRaisesRegex(ValueError, 'reconcile first'):
                    s.consolidate(current, cid, goal, repeated['digest'], True)
                self.assertEqual(s.registry()['records'][0]['effective_status'], 'REVOKED')
            with Store(p) as s:
                self.assertEqual(s.history(), history)

    def test_no_readmission_after_restore_without_reconciliation(self):
        with tempfile.TemporaryDirectory() as d, Store(initialize_lab(Path(d) / 'lab')) as s:
            initial = s.open()[0]
            raw = json.dumps(C.SOURCES['voltage-c0']['proposal'])
            receipt = s.preview_proposal('voltage-c0', raw)
            admitted = s.commit_proposal('voltage-c0', raw, receipt['approval'], True)
            restored = s.restore(initial, s.restore_preview(initial)['digest'])
            preview = s.preview_proposal('voltage-c0', raw)
            with self.assertRaisesRegex(ValueError, 'reconcile first'):
                s.commit_proposal('voltage-c0', raw, preview['approval'], True)
            self.assertEqual(s.open()[0], restored)
            self.assertEqual(s.registry()['records'][0]['effective_status'], 'REVOKED')
            current = s.restore(admitted, s.restore_preview(admitted)['digest'])
            self.assertEqual(s.open()[0], current)
            self.assertEqual(s.registry()['records'][0]['effective_status'], 'VALID')

    def test_record_and_database_integrity(self):
        with tempfile.TemporaryDirectory() as d, Store(initialize_lab(Path(d) / 'lab')) as s:
            raw = json.dumps(C.SOURCES['voltage-c0']['proposal'])
            entry = s.preview_proposal('voltage-c0', raw)
            s.commit_proposal('voltage-c0', raw, entry['approval'], True)
            rid, db, manifest = s.open()
            pointer = s.path / 'CURRENT'
            original = db.read_bytes()
            db.write_bytes(original + b'altered')
            with self.assertRaisesRegex(ValueError, 'Revision integrity'):
                s.open()
            db.write_bytes(original)
            damaged = json.loads(json.dumps(manifest))
            damaged['learning'][0]['validation']['checks'][0]['actual'] = '999'
            # Recompute the manifest address while leaving the original record digest.
            bad = digest(damaged)
            directory = s.path / ('rev-' + bad)
            directory.mkdir()
            (directory / 'store.db').write_bytes(original)
            (directory / 'manifest.json').write_bytes(S.encode(damaged))
            pointer.write_bytes((bad + '\n').encode('ascii'))
            with self.assertRaisesRegex(ValueError, 'Registry record integrity'):
                s.registry()
            pointer.write_bytes((rid + '\n').encode('ascii'))
            self.assertTrue(s.query(['voltage', 'c0', '?v'])['verified'])

    def test_registry_capacity_leaves_current_unchanged(self):
        with tempfile.TemporaryDirectory() as d, Store(initialize_lab(Path(d) / 'lab')) as s:
            before = B.file_state(s.open()[1])
            for index in range(MAX_RECORDS):
                source = f'unknown-{index}'
                preview = s.preview_proposal(source, '{}')
                s.commit_proposal(source, '{}', preview['approval'], True)
            current = s.open()[0]
            rejected = s.preview_proposal('overflow', '{}')
            with self.assertRaisesRegex(ValueError, 'Registry capacity'):
                s.commit_proposal('overflow', '{}', rejected['approval'], True)
            self.assertEqual(s.open()[0], current)
            self.assertEqual(B.file_state(s.open()[1]), before)
            self.assertEqual(len(s.registry()['records']), MAX_RECORDS)

    def test_compiler_publish_refuses_late_competing_output(self):
        with tempfile.TemporaryDirectory() as d, Store(initialize_lab(Path(d) / 'lab')) as s:
            base = s.open()[1]
            prior = B.file_state(base)
            raw = json.dumps(C.SOURCES['voltage-c0']['proposal'])
            packet, qid = C.quarantine(Path(d) / 'quarantine', 'voltage-c0', raw, base, 'fixture')
            backend = C.Backend()
            owner = C.OwnerSession(backend)
            review, approval = owner.prepare(packet, qid, base)
            grant = owner.authorize(review, approval, approval)
            destination = Path(d) / 'candidate.db'
            real_add = backend.add

            def competing_add(database, body):
                cell = real_add(database, body)
                if database.name == 'admitted.db':
                    destination.write_bytes(b'other writer')
                return cell

            with patch.object(backend, 'add', side_effect=competing_add):
                with self.assertRaises(FileExistsError):
                    owner.admit(packet, qid, base, destination, review, approval, grant)
            self.assertEqual(destination.read_bytes(), b'other writer')
            self.assertEqual(B.file_state(base), prior)
            with self.assertRaises(C.Rejected):
                owner.admit(packet, qid, base, Path(d) / 'new.db', review, approval, grant)

if __name__=='__main__':unittest.main(verbosity=2)
