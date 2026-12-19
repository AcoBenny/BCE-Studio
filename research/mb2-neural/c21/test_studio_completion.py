"""C21 Studio delta: real synthetic service through beginner callbacks.
Headless cases do not assert Tk, worker, Windows or participant qualification.
"""
import gc
import json
import os
import time
import shutil
import threading
import unittest
from unittest.mock import Mock, patch

import test_product_execution as fixture_tests
from test_product_execution import ViewState, sp, bc, td
from studio_workflow import BeginnerStudio
from studio_help import CATALOG, legacy_help_key


class Completion(unittest.TestCase):
    setUp = fixture_tests.ProductExecution.setUp

    def adapter(self):
        app = BeginnerStudio.__new__(BeginnerStudio)
        app.profile_root = self.p.root
        app.state = ViewState()
        app.last = {}
        app.stop_event = threading.Event()
        app.render = Mock()
        app.go = Mock()
        app.home = object()
        app.dialog = Mock()
        app.messagebox = Mock()
        app.messagebox.askyesno.return_value = True
        app.simpledialog = Mock()
        app.library_box = Mock()
        app.info = Mock()
        app.answer = Mock()
        app.prompt = Mock()
        app.prompt.get.return_value = 'ab'
        app.limit = Mock()
        app.limit.get.return_value = '3'
        pending = []
        app.is_busy = lambda: bool(pending)

        def submit(op, **kw):
            self.assertFalse(pending, 'second operation admitted')
            pending.append((op, kw))

        def drain(before=None, on_progress=None, on_token=None):
            op, kw = pending[0]
            args = dict(kw)
            current = args.pop('current', lambda: True)
            observe = args.pop('observe', None)
            done = args.pop('done', None)
            event = args.pop('event', None)
            profile = sp.Profile(app.profile_root, args.pop('profile'))
            if op in ('product-convert', 'product-prepare'):
                def progress(n, total):
                    if event and current():
                        event('PROGRESS', {'done': n, 'total': total})
                    if on_progress:
                        on_progress(n, total)
                    return False
                args['progress'] = progress
            if op == 'product-run':
                def token(v):
                    if event and current():
                        event('TOKEN', v)
                    if on_token:
                        on_token(v)
                args['on_token'] = token
            if before:
                before()
            try:
                value = sp.dispatch(op[8:], profile, **args)
                ok = value.get('status') not in ('CANCELLED', 'GENERATION_REFUSED')
            except Exception as exc:
                ok = False
                value = dict(error=type(exc).__name__, detail=str(exc),
                             receipt=getattr(exc, 'receipt', None))
            pending.pop()
            if current():
                if observe:
                    observe(value)
                if ok and done:
                    done(value)
            app.render()
            return value

        app.submit = submit
        app.drain = drain
        app.pending_test = pending
        return app

    def choose(self, app, path):
        app.dialog.askopenfilename.return_value = str(path)
        app.choose_source()
        if app.pending_test:
            return app.drain()

    def select_checkpoint(self, app):
        app.dialog.askdirectory.return_value = str(bc.stage_path(self.brain))
        app.choose_recovery()
        self.assertEqual(app.state.phase, 'RECOVERY_SELECTED')

    def test_h1_help_explicit_and_unknown_refused(self):
        entry = CATALOG[legacy_help_key('Activate C19 (experimental)')]
        self.assertIn('persistentă C19', entry[2])
        self.assertIn('C17', entry[2])
        with self.assertRaises(ValueError):
            legacy_help_key('unregistered command')

    def test_first_use_and_stop(self):
        # A genuinely new profile; historical fixture rights are not inherited.
        self.p = sp.Profile(self.root/'new-profiles', 'default')
        app = self.adapter()
        original = self.src.read_bytes()
        self.choose(app, self.src)
        self.assertEqual(app.state.phase, 'RIGHTS')
        app.messagebox.askyesno.return_value = False
        app.confirm_rights()
        self.assertFalse(app.pending_test)
        app.messagebox.askyesno.return_value = True
        app.confirm_rights(); app.drain()
        self.assertEqual(app.state.phase, 'READY')
        app.dialog.asksaveasfilename.return_value = str(self.src)
        app.choose_target()
        self.assertEqual(app.state.phase, 'DESTINATION')
        app.convert()
        self.assertFalse(app.pending_test)
        app.dialog.asksaveasfilename.return_value = str(self.brain)
        app.choose_target()
        app.convert(); app.convert()
        self.assertEqual(len(app.pending_test), 1)
        converted = app.drain()
        self.assertEqual(converted['validation']['status'], 'DECODER_SCHEMA_PASS')
        self.assertEqual(app.state.phase, 'PUBLISHED')
        self.assertEqual(original, self.src.read_bytes())
        app.open_brain(); app.drain()
        self.assertEqual(app.state.phase, 'LOADED')
        self.assertFalse(self.p.db.exists(), 'C19 activated implicitly')
        app.run()
        self.assertEqual(app.pending_test[0][1]['route'], 'C17')
        first = app.drain()
        self.assertEqual(first['result']['selected_ids'], [9, 3, 5])
        app.run(); app.run()
        self.assertEqual(len(app.pending_test), 1)
        second = app.drain(on_token=lambda _: app.stop())
        self.assertEqual(second['status'], 'CANCELLED')
        self.assertNotEqual(first['receipt']['operation_id'], second['receipt']['operation_id'])
        self.assertEqual(second['receipt']['parent_operation_id'], first['receipt']['operation_id'])
        self.assertEqual(app.state.phase, 'LOADED')
        self.assertIn('Oprit', app.state.message)
        self.assertFalse(self.p.db.exists())

    def test_restart_recovery_and_redacted_report(self):
        app = self.adapter()
        self.choose(app, self.src)
        self.assertEqual(app.state.phase, 'READY')
        with patch.object(bc, 'CHUNK', 1024):
            app.convert()
            paused = app.drain(on_progress=lambda n, total: app.stop() if n >= 1024 else None)
        self.assertEqual(paused['receipt']['status'], 'PAUSED')
        self.assertEqual(app.state.phase, 'PAUSED')
        self.assertFalse(self.brain.exists())
        wrong = self.root/'wrong.gguf'
        # Structurally compatible but not the exact rights-bound source.
        raw=self.src.read_bytes()
        wrong.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        self.assertNotEqual(sp.digest(wrong),sp.rights.FIXTURE_SOURCE)
        app = self.adapter()  # new view and profile handle, not an OS restart
        self.choose(app, wrong)
        self.assertNotEqual(app.state.phase, 'READY')
        self.assertEqual(app.state.result['decoder_status'],'SCHEMA_PASS')
        app.dialog.askdirectory.return_value = str(bc.stage_path(self.brain))
        app.choose_recovery()
        self.assertFalse(app.pending_test)
        self.choose(app, self.src)
        self.select_checkpoint(app)
        journal = bc.stage_path(self.brain)/'journal.json'
        data = bc.stage_path(self.brain)/'data'
        saved = data.read_bytes()
        bad = saved[:8]+bytes([saved[8]^1])+saved[9:]
        data.write_bytes(bad)
        j = journal.read_bytes()
        app.resume(); refused = app.drain()
        self.assertIn('checkpoint corruption', refused['detail'])
        self.assertFalse(self.brain.exists())
        self.assertEqual(data.read_bytes(), bad)
        self.assertEqual(journal.read_bytes(), j)
        data.write_bytes(saved)  # test restores its own intentional fault
        self.choose(app, self.src)
        self.select_checkpoint(app)
        app.resume(); result = app.drain()
        self.assertGreaterEqual(result['reused_bytes'], 1024)
        self.assertEqual(app.state.phase, 'PUBLISHED')
        self.assertEqual(sp.digest(self.src), sp.rights.FIXTURE_SOURCE)
        app.open_brain(); app.drain()
        app.save_to_library(); app.drain()
        self.src.unlink()  # disposable synthetic fixture only
        app = self.adapter()
        app.refresh_library()
        app.library_box.curselection.return_value = (0,)
        app.library_open(); app.drain()
        self.assertEqual(app.state.phase, 'LOADED')
        app.run(); app.drain()
        report = self.root/'report.json'
        app.dialog.asksaveasfilename.return_value = str(report)
        app.share_report(); app.drain()
        app.messagebox.showinfo.assert_called()
        raw = report.read_text()
        self.assertEqual(json.loads(raw)['schema'], 'BCE-C20-REPORT-1')
        for private in ('local_prompt_digest', 'profile_local', 'generated_ids', 'selected_ids', '"text"', str(self.root)):
            self.assertNotIn(private, raw)
        self.p.configure(budget_mib=8)
        bad_report = self.root/'wrong-report.json'
        app.dialog.asksaveasfilename.return_value = str(bad_report)
        app.share_report(); refused = app.drain()
        self.assertIn('report belongs', refused['detail'])
        self.assertFalse(bad_report.exists())
        app.messagebox.showerror.assert_called_once()
        self.assertIn('report belongs', app.messagebox.showerror.call_args.args[1])
        self.assertEqual(app.state.phase, 'LOADED')

    def test_refusals_and_stale_completion(self):
        app = self.adapter()
        invalid = self.root/'unsupported.txt'; invalid.write_text('not a model')
        self.choose(app, invalid)
        self.assertEqual(app.state.phase, 'BLOCKED')
        self.assertIn('GGUF', app.state.message)
        self.choose(app, self.src)
        app.state.set_target(self.brain, free=0)
        self.assertEqual(app.state.phase, 'DESTINATION')
        self.assertIn('Spațiu insuficient', app.state.message)
        app.convert()
        self.assertFalse(app.pending_test)
        app.state.set_target(self.brain)
        app.convert(); app.drain()
        app.open_brain(); app.drain()
        app.save_to_library(); app.drain()
        h = app.state.brain_sha
        app = self.adapter()
        app.refresh_library()
        app.library_box.curselection.return_value = (0,)
        bad = self.root/'altered.bcebrain'
        shutil.copyfile(self.brain, bad)
        with bad.open('r+b') as f:
            f.seek(40); v=f.read(1); f.seek(40); f.write(bytes([v[0]^1]))
        app.dialog.askopenfilename.return_value = str(bad)
        app.library_relocate(); app.drain()
        self.assertEqual(app.state.phase, 'BRAIN_SELECTED')
        self.assertIn('Brain refuzat', app.state.message)
        self.assertEqual(sp.library(self.p)[0]['path'], str(self.brain))
        self.assertEqual(sp.digest(self.brain), h)
        app.library_open(); app.drain()
        app.run()
        app.drain(before=lambda: app.state.select_brain(self.brain, h))
        self.assertEqual(app.state.phase, 'BRAIN_SELECTED')
        self.assertEqual(app.state.preview, '')


@unittest.skipUnless(os.environ.get('BCE_NATIVE_TK') == '1', 'full Tk host not selected')
class NativeCompletion(unittest.TestCase):
    """Actual full studio.main, real queue/thread/service; scripted dialog choices.
    This is not a physical keyboard, DPI, participant or package test.
    """
    setUp = fixture_tests.ProductExecution.setUp

    def button(self, parent, label):
        from tkinter import ttk
        def walk(w):
            for child in w.winfo_children():
                yield child
                yield from walk(child)
        return next(w for w in walk(parent)
                    if isinstance(w, ttk.Button) and w.cget('text') == label)

    def wait(self, app, predicate):
        deadline = time.monotonic()+15
        while not predicate() and time.monotonic()<deadline:
            app.root.update()
            time.sleep(.01)
        self.assertTrue(predicate(), 'Tk operation timeout')
        app.root.update()

    def click(self, app, parent, label, wait=True):
        widget = self.button(parent, label)
        self.assertTrue(widget.winfo_ismapped(), label)
        self.assertNotEqual(str(widget.cget('state')), 'disabled', label)
        widget.invoke()
        if wait:
            self.wait(app, lambda: not app.is_busy())

    def launch(self, home, scenario):
        import tkinter as tk
        from tkinter import ttk
        import studio
        captured = []
        gc_was_enabled=gc.isenabled()
        def construct(*args, **kw):
            app = BeginnerStudio(*args, **kw)
            captured.append(app)
            return app
        def drive(root, *args, **kw):
            app = captured[0]
            root.update()
            try:
                self.assertEqual(app.nav.tab(app.nav.select(), 'text'), 'Acasă')
                self.assertEqual(len(app.nav.tabs()), 4)
                app.go(app.advanced); root.update()
                # Real advanced help selector, without activating C19.
                selector = next(w for row in app.advanced.winfo_children()
                                for w in row.winfo_children()
                                if isinstance(w, ttk.Combobox)
                                and 'Activate C19 (experimental)' in w.cget('values'))
                selector.set('Activate C19 (experimental)')
                self.click(app, app.advanced, '? Ajutor comandă')
                self.assertIsNotNone(app.help.popup)
                self.assertTrue(app.help.sticky)
                app.help.dismiss()
                self.assertIsNone(app.help.popup)
                app.go(app.home); root.update()
                scenario(app)
            finally:
                # Close via the real registered handler once idle.
                self.wait(app, lambda: not app.is_busy())
                root.tk.call(root.protocol('WM_DELETE_WINDOW'))
        try:
            with patch.object(studio, 'HOME', home), \
                 patch('studio_workflow.BeginnerStudio', side_effect=construct), \
                 patch.object(tk.Tk, 'mainloop', drive), \
                 patch('tkinter.messagebox.askyesno', return_value=True), \
                 patch('tkinter.messagebox.showinfo'), \
                 patch('tkinter.messagebox.showerror') as errors:
                self.errors = errors
                studio.main()
        finally:
            # Release the captured app and collect destroyed window cycles on
            # the owning test thread before starting another Tk session.
            captured.clear()
            gc.collect()
            self.assertEqual(gc.isenabled(), gc_was_enabled, 'worker GC state leaked')

    def open_source(self, app, path):
        with patch.object(app.dialog, 'askopenfilename', return_value=str(path)):
            label = 'Alege modelul' if app.state.phase=='EMPTY' else 'Alege alt model'
            self.click(app, app.home, label)

    def test_full_start_and_first_use(self):
        home = self.root/'native-first'
        original = self.src.read_bytes()
        def scenario(app):
            self.open_source(app, self.src)
            self.assertEqual(app.state.phase, 'RIGHTS')
            self.click(app, app.actions, 'Confirmă drepturile locale')
            self.assertEqual(app.state.phase, 'READY')
            with patch.object(app.dialog, 'asksaveasfilename', return_value=str(self.src)):
                self.click(app, app.controls, 'Schimbă destinația')
            self.assertEqual(app.state.phase, 'DESTINATION')
            with patch.object(app.dialog, 'asksaveasfilename', return_value=str(self.brain)):
                self.click(app, app.actions, 'Alege destinația')
            self.click(app, app.actions, 'Convertește', wait=False)
            self.assertTrue(app.is_busy())
            self.wait(app, lambda: not app.is_busy())
            self.assertEqual(app.state.phase, 'PUBLISHED')
            self.assertEqual(original, self.src.read_bytes())
            self.click(app, app.actions, 'Deschide Brain')
            self.assertEqual(app.state.phase, 'LOADED')
            app.prompt.set('ab'); app.limit.set('3')
            self.click(app, app.actions, 'Generează')
            self.assertEqual(app.last['result']['selected_ids'], [9, 3, 5])
            self.assertFalse((home/'c20-profiles/default/c19-registry.sqlite').exists())
            # Hold the real worker at its first token until the GUI requests stop.
            emitted = threading.Event()
            run = sp.run
            def waiting_run(*args, **kw):
                signal = kw['on_token']
                def token(v):
                    signal(v); emitted.set()
                    deadline = time.monotonic()+10
                    while not kw['cancel']() and time.monotonic()<deadline:
                        time.sleep(.01)
                kw['on_token'] = token
                return run(*args, **kw)
            with patch.object(sp, 'run', waiting_run):
                self.click(app, app.actions, 'Generează', wait=False)
                self.wait(app, emitted.is_set)
                self.click(app, app.controls, 'Oprește')
            self.assertEqual(app.last['status'], 'CANCELLED')
            self.assertEqual(app.state.phase, 'LOADED')
        self.launch(home, scenario)

    def test_full_pause_relaunch_and_refusals(self):
        home = self.root/'native-recovery'
        original = self.src.read_bytes()
        def pause(app):
            self.open_source(app, self.src)
            self.click(app, app.actions, 'Confirmă drepturile locale')
            reached = threading.Event()
            convert = sp.convert
            def waiting_convert(*args, **kw):
                progress = kw['progress']
                def tick(n,total):
                    result = progress(n,total)
                    if n>=1024:
                        reached.set()
                        deadline = time.monotonic()+10
                        while not kw['cancel']() and time.monotonic()<deadline:
                            time.sleep(.01)
                    return result
                kw['progress'] = tick
                return convert(*args, **kw)
            with patch.object(bc, 'CHUNK', 1024), patch.object(sp, 'convert', waiting_convert):
                self.click(app, app.actions, 'Convertește', wait=False)
                self.wait(app, reached.is_set)
                self.click(app, app.controls, 'Oprește')
            self.assertEqual(app.state.phase, 'PAUSED')
            self.assertFalse(self.brain.exists())
        self.launch(home, pause)
        wrong=self.root/'wrong.gguf'
        td.fixture_model(wrong,True,change='rope')
        work=bc.stage_path(self.brain)
        def recover(app):
            self.open_source(app, wrong)
            self.assertEqual(app.state.phase, 'BLOCKED')
            self.assertIn('compatibilă', app.info.get())
            self.open_source(app, self.src)
            self.assertEqual(app.state.phase, 'READY')
            alternate=self.root/'alternate.bcebrain'
            with patch.object(app.dialog, 'asksaveasfilename', return_value=str(alternate)), \
                 patch('studio_view_state.shutil.disk_usage', return_value=Mock(free=0)):
                self.click(app, app.controls, 'Schimbă destinația')
            self.assertEqual(app.state.phase, 'DESTINATION')
            self.assertIn('Spațiu insuficient',app.info.get())
            control=self.button(app.actions,'Alege destinația')
            control.focus_force();app.root.update()
            control.event_generate('<F1>');app.root.update()
            self.assertIsNotNone(app.help.popup)
            app.help.dismiss();app.root.update()
            self.assertEqual(app.root.focus_get(),control)
            with patch.object(app.dialog, 'askdirectory', return_value=str(work)):
                self.click(app, app.controls, 'Recuperează checkpoint')
            self.assertEqual(app.state.phase, 'RECOVERY_SELECTED')
            data=work/'data'; saved=data.read_bytes()
            data.write_bytes(saved[:8]+bytes([saved[8]^1])+saved[9:])
            self.click(app, app.actions, 'Reia conversia salvată')
            self.assertEqual(app.state.phase, 'FAILED')
            self.assertIn('checkpoint corruption', app.info.get())
            self.assertFalse(self.brain.exists())
            data.write_bytes(saved)
            self.click(app, app.actions, 'Verifică din nou')
            with patch.object(app.dialog, 'askdirectory', return_value=str(work)):
                self.click(app, app.controls, 'Recuperează checkpoint')
            self.click(app, app.actions, 'Reia conversia salvată')
            self.assertEqual(app.state.phase, 'PUBLISHED')
            self.assertGreaterEqual(app.last['reused_bytes'], 1024)
            self.assertEqual(original,self.src.read_bytes())
            self.click(app, app.actions, 'Deschide Brain')
            self.click(app, app.controls, 'Salvează în bibliotecă')
        self.launch(home,recover)
        self.src.unlink()
        def reopen(app):
            app.go(app.models); app.root.update()
            app.library_box.selection_set(0)
            self.click(app, app.models, 'Deschide din listă')
            self.assertEqual(app.state.phase, 'LOADED')
            good=app.state.brain_sha
            altered=self.root/'altered-native.bcebrain'
            shutil.copyfile(self.brain,altered)
            with altered.open('r+b') as f:
                f.seek(40);v=f.read(1);f.seek(40);f.write(bytes([v[0]^1]))
            app.go(app.models);app.root.update()
            app.library_box.selection_set(0)
            with patch.object(app.dialog,'askopenfilename',return_value=str(altered)):
                self.click(app,app.models,'Localizează')
            self.assertEqual(app.state.phase,'BRAIN_SELECTED')
            self.assertIn('Brain refuzat',app.info.get())
            self.assertEqual(sp.library(sp.Profile(home/'c20-profiles','default'))[0]['path'],str(self.brain))
            app.go(app.models);app.root.update()
            app.library_box.selection_set(0)
            self.click(app,app.models,'Deschide din listă')
            self.assertEqual(app.state.brain_sha,good)
            app.prompt.set('ab'); app.limit.set('3')
            self.click(app, app.actions, 'Generează')
            report=self.root/'native-report.json'
            with patch.object(app.dialog, 'asksaveasfilename', return_value=str(report)):
                self.click(app, app.controls, 'Exportă raport redactat')
            self.assertTrue(report.is_file())
            self.assertNotIn(str(self.root), report.read_text())
            sp.Profile(home/'c20-profiles','default').configure(budget_mib=8)
            bad=self.root/'native-refused.json'
            with patch.object(app.dialog, 'asksaveasfilename', return_value=str(bad)):
                self.click(app, app.controls, 'Exportă raport redactat')
            self.assertFalse(bad.exists())
            self.errors.assert_called_once()
            self.assertIn('report belongs', self.errors.call_args.args[1])
        self.launch(home,reopen)


if __name__ == '__main__':
    unittest.main(verbosity=2)
