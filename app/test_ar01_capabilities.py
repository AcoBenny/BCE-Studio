"""AR01 focused controls; no model, native executable, GUI or Windows build."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import arena_service as routes
import launch
import start_center


class AR01(unittest.TestCase):
    def setUp(self):
        p = patch.object(routes.native_runtime, 'available', return_value=False)
        p.start(); self.addCleanup(p.stop)
        p = patch.object(routes.native_runtime, 'require_exe', side_effect=ValueError('AR02 unavailable'))
        p.start(); self.addCleanup(p.stop)
        p = patch.object(routes, "fcr_available", return_value=False)
        p.start(); self.addCleanup(p.stop)
        p = patch.object(start_center, 'MODES', routes.selectable_modes())
        p.start(); self.addCleanup(p.stop)

    def test_selectable_modes(self):
        self.assertEqual(set(start_center.MODES.values()), {
            ("symbolic", "reference"), ("c17", None), ("hybrid", None), ("gguf", None)})
        self.assertEqual(start_center.MODES, routes.selectable_modes())
        self.assertFalse(routes.capabilities("reference")["native_available"])
        self.assertFalse(routes.capabilities("reference")["native_qualified"])
        self.assertEqual(routes.capabilities("reference")["backend"], "Python reference")

    def test_unknown_and_native_denied(self):
        for mode, engine in (("symbolic", "native"), ("symbolic", None),
                             ("symbolic", "other"), ("c17", "reference"),
                             ("hybrid", "native"), ("unknown", None)):
            with self.subTest(mode=mode, engine=engine), self.assertRaises(ValueError):
                routes.require_route(mode, engine)
        with self.assertRaises(ValueError):
            routes.capabilities("native")

    def test_native_direct_run_before_source_or_workspace(self):
        with patch.object(launch, "verified_sources") as verify:
            with self.assertRaisesRegex(ValueError, "AR02"):
                launch.run(Path("unused"), "native", 0, True)
            verify.assert_not_called()

    def test_native_cli_refusal_even_with_file_and_restored_selection(self):
        with tempfile.TemporaryDirectory() as d:
            workspace = Path(d)
            fake_app = workspace / "app"
            fake_app.mkdir()
            (fake_app / "engine.exe").write_bytes(b"not an admitted executable")
            (fake_app / "engine").write_bytes(b"not an admitted executable")
            with patch.object(launch, "APP", fake_app), patch.object(launch, "run") as run:
                with self.assertRaises(SystemExit) as exc:
                    launch.main(["--data", d, "--engine", "native"])
                self.assertEqual(exc.exception.code, 2)
                run.assert_not_called()
            self.assertEqual(set(workspace.iterdir()), {fake_app})
            with self.assertRaises(ValueError):
                start_center.command_for({"mode": "Symbolic — native", "workspace": d})

    def test_reference_command_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            args = start_center.command_for({"mode": "Symbolic — reference", "workspace": d})
            self.assertEqual(args[-2:], ["--engine", "reference"])
            self.assertEqual(args[args.index("--product-mode")+1], "symbolic")

    def test_service_rejects_mismatch_and_native_before_bind(self):
        bind = Mock()
        for engine, selected in (("Rust native", "reference"), ("Python reference", "native")):
            store = Mock(engine=engine)
            with self.assertRaises(ValueError):
                routes.server(store, 0, bind, selected, b"", b"")
        bind.assert_not_called()

    def test_converter_backend_readiness(self):
        for mode, backend in (("c17", "C17 CPU"), ("hybrid", "C19 / H1–H4"),
                              ("gguf", "GGUF → Brain")):
            state = {"mode": mode, "engine": backend, "status":
                     "INSPECTION_REQUIRED" if mode == "gguf" else "LOADED_EXPERIMENTAL",
                     "source_sha256" if mode == "gguf" else "brain_sha256": "a"*64}
            for accepted in (True, False):
                with self.subTest(mode=mode, accepted=accepted):
                    value = dict(state, engine=backend if accepted else "Python reference")
                    conn = Mock()
                    page, response = Mock(status=200), Mock(status=200)
                    page.read.return_value = b'<meta name="bce-session" content="' + b'a'*43 + b'">'
                    response.read.return_value = json.dumps(value).encode()
                    conn.getresponse.side_effect = [page, response]
                    with patch.object(launch.http.client, "HTTPConnection", return_value=conn):
                        if accepted:
                            launch.converter_ready(1, mode, "a"*64)
                        else:
                            with self.assertRaises(ValueError):
                                launch.converter_ready(1, mode, "a"*64)
                    conn.close.assert_called_once()

    def test_converter_direct_wrong_mode_before_import(self):
        with patch.object(launch, "verified_sources") as verify:
            with self.assertRaises(ValueError):
                launch.run_converter(Path("unused"), "symbolic", 0, True,
                                     None, None, "alpha", False, 4)
            verify.assert_not_called()


if __name__ == "__main__":
    unittest.main()
