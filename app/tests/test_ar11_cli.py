"""Focused AR11.2 controls; existing HTTP boundary, synthetic model only."""
import contextlib
import json
from pathlib import Path
import queue
import sys
import threading
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import launch
import arena_service as svc
import arena_converter as conv
import second_brain as sb
import local_cli as cli

OWNER = dict(mode="c17", scope=cli.SCOPE, workspace="/owner/workspace",
             brain="/owner/brain.bcebrain", profile="fixture", budget_mib=4,
             brain_sha="a"*64, source_sha="b"*64, plan_id="c"*64, profile_digest="d"*64)
BODY = b'{"prompt":"fixture","limit":1}'


def state():
    o = OWNER
    return dict(mode="c17", engine="C17 CPU", scope=cli.SCOPE, status="LOADED_EXPERIMENTAL",
                truth=None, profile=o["profile"], budget_mib=4, brain_sha256=o["brain_sha"],
                operations=["run", "validate"], second_brain={
                    "status":"LAST_AUTHENTICATED_LOAD_NOT_LIVE_LEASE", "source_sha256":o["source_sha"],
                    "plan_id":o["plan_id"], "profile":sb.reference("c17-profile","e"*64,o["profile_digest"],
                        "profile-config",o["profile_digest"]),
                    "brain":sb.reference("brain-container","e"*64,o["brain_sha"],
                        "authenticated-load-receipt",sb.key([o[k] for k in
                            ("brain_sha","source_sha","plan_id","profile_digest")]))})


def result():
    return dict(status="EXPERIMENTAL_GENERATION", route="NEURAL_C17", truth=None,
                result=dict(status="EXPERIMENTAL_GENERATION", text="fixture", stop_reason="TOKEN_LIMIT",
                            selected_ids=[9], generated_ids=[9]), receipt={"secret_test":"/private/path"})


class Adapter(conv.Adapter):
    def __init__(self):
        self.mode = "c17"
        self.operations = conv.COMMON
        self.owner, self.profile, self.product = Mock(), Mock(), Mock()
        self.profile.config.return_value = {"budget_mib":4}
        self.product.key.return_value = OWNER["profile_digest"]
        self.validation_config = OWNER["profile_digest"]
        self.brain = Path("never-opened-fixture.bcebrain")
        self.expected = OWNER["brain_sha"]
        self.redact = lambda obj: obj
        self.product.run.return_value = result()
        self.state = Mock(side_effect=state)


@contextlib.contextmanager
def serve():
    _, _, upstream = launch.verified_sources()
    assets = [(launch.APP / ("converter." + ext)).read_bytes() for ext in ("html", "js", "css")]
    adapter = Adapter()
    with svc.converter_server(adapter, 0, upstream, *assets) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        child = Mock(mode="c17", stopping=False, ready_port=server.server_port)
        child.proc.poll.return_value = None
        child.events = queue.Queue()
        child.events.put(("ready", "not exported"))
        try:
            yield adapter, child
        finally:
            server.shutdown()
            thread.join(5)


class BridgeTests(unittest.TestCase):
    def test_strict_input(self):
        self.assertEqual(cli.strict(cli.generation_body(BODY)),
                         {"prompt":"fixture","limit":1,"persist":False})
        for raw in (b'{}', b'{"prompt":"a","limit":true}', b'{"prompt":"a","limit":0}',
                    b'{"prompt":"a","limit":513}', b'{"prompt":"","limit":1}',
                    b'{"prompt":"a","limit":1,"persist":false}', b'{"prompt":"a","limit":1,"route":"hybrid"}',
                    b'{"prompt":"a","prompt":"b","limit":1}', b'{"prompt":"a","limit":NaN}',
                    b'x'*16385, json.dumps({"prompt":"x"*4097,"limit":1}).encode(),
                    json.dumps({"prompt":"😀"*4096,"limit":1},ensure_ascii=False).encode()):
            with self.subTest(raw=raw[:40]), self.assertRaises((ValueError, UnicodeError)):
                cli.generation_body(raw)

    def test_binding_changes(self):
        for key, value in (("mode","hybrid"),("engine","Rust native"),("scope","INSTALLED_EXPERIMENTAL_HOLD_REFERENCE"),
                           ("truth",True),("brain_sha256","f"*64),("profile","other"),("budget_mib",True),
                           ("operations",["activate","run","validate"]),("status","UNKNOWN")):
            s = state(); s[key] = value
            with self.subTest(key=key), self.assertRaises(cli.Hold):
                cli.identity(s, OWNER)

    def test_receipt_changes(self):
        for key in ("source_sha256","plan_id","status"):
            s = state(); s["second_brain"][key] = "wrong"
            with self.subTest(key=key), self.assertRaises(cli.Hold):
                cli.identity(s, OWNER)
        for ref, key in (("profile","revision"),("brain","owner_id"),("brain","namespace")):
            s = state(); s["second_brain"][ref][key] = "f"*64
            with self.subTest(ref=ref,key=key), self.assertRaises(cli.Hold):
                cli.identity(s, OWNER)

    def test_capabilities_no_generation(self):
        with serve() as (adapter, child):
            out = cli.operate(child, OWNER, None)
            self.assertEqual(out["outcome"], "READY_EXPERIMENTAL")
            self.assertEqual(out["operations"], ["capabilities","generate"])
            self.assertNotIn("profile",out["binding"])
            adapter.product.run.assert_not_called()

    def test_generation_exact_and_redacted(self):
        with serve() as (adapter, child):
            out = cli.operate(child, OWNER, cli.generation_body(BODY))
            self.assertEqual(out["outcome"], "COMPLETED_EXPERIMENTAL")
            self.assertEqual(out["result"]["generated_ids"], [9])
            self.assertNotIn("secret_test", json.dumps(out))
            self.assertNotIn("/private/path", json.dumps(out))
            self.assertIsNone(out["truth"])
            adapter.product.run.assert_called_once()
            self.assertEqual(adapter.product.run.call_args.kwargs["route"],"C17")
            self.assertIs(adapter.product.run.call_args.kwargs["persist"],False)

    def test_wrong_state_no_post(self):
        with serve() as (adapter, child):
            s = state(); s["mode"] = "hybrid"; adapter.state.side_effect = None
            adapter.state.return_value = s
            with self.assertRaisesRegex(cli.Hold,"STATE_MISMATCH"):
                cli.operate(child, OWNER, cli.generation_body(BODY))
            adapter.product.run.assert_not_called()

    def test_http_refusal_no_replay(self):
        with serve() as (adapter, child):
            adapter.product.run.side_effect = ValueError("private path")
            with self.assertRaisesRegex(cli.Hold,"HTTP_400_REFUSED"):
                cli.operate(child, OWNER, cli.generation_body(BODY))
            adapter.product.run.assert_called_once()

    def test_unknown_not_success(self):
        with serve() as (adapter, child):
            adapter.product.run.return_value = {"status":"UNKNOWN","route":"UNKNOWN","truth":None}
            out = cli.operate(child, OWNER, cli.generation_body(BODY))
            self.assertEqual(out["outcome"],"NOT_SUCCESS")
            adapter.product.run.assert_called_once()

    def test_wrong_result_no_replay(self):
        with serve() as (adapter, child):
            adapter.product.run.return_value = {**result(),"route":"EXACT_NEURAL_REUSE"}
            with self.assertRaisesRegex(cli.Hold,"UNKNOWN_OUTCOME_NO_REPLAY"):
                cli.operate(child, OWNER, cli.generation_body(BODY))
            adapter.product.run.assert_called_once()

    def test_timeout_no_replay(self):
        with serve() as (_, child):
            original = cli.exchange
            def fail(*args, **kwargs):
                if kwargs.get("body") is not None:
                    raise TimeoutError("private")
                return original(*args, **kwargs)
            with patch.object(cli, "exchange", side_effect=fail) as exchange:
                with self.assertRaisesRegex(cli.Hold,"UNKNOWN_OUTCOME_NO_REPLAY"):
                    cli.operate(child, OWNER, cli.generation_body(BODY))
                self.assertEqual(exchange.call_count,3)

    def test_child_exit_before_connect(self):
        with serve() as (adapter, child):
            child.proc.poll.return_value = 1
            with self.assertRaisesRegex(cli.Hold,"CHILD_EXITED"):
                cli.operate(child, OWNER, None)
            adapter.state.assert_not_called()

    def test_owner_policy_and_cleanup(self):
        import start_center as center
        for change in ({"mode":"hybrid"}, {"scope":"installed"}, {"budget_mib":True}, {"brain_sha":"bad"}):
            with self.subTest(change=change), self.assertRaises(cli.Hold):
                cli.execute({**OWNER,**change},"capabilities")
        with patch.object(center,"command_for",return_value=["fixture"]) as command, \
             patch.object(center,"Session") as factory, patch.object(cli,"operate",side_effect=cli.Hold("FIXTURE")):
            child = factory.return_value; child.finish.return_value = 0
            with self.assertRaisesRegex(cli.Hold,"FIXTURE"):
                cli.execute(OWNER,"capabilities")
            self.assertIs(command.call_args.args[0]["create"],False)
            self.assertEqual(command.call_args.args[0]["mode"],"C17 — Brain")
            child.stop.assert_called_once(); child.finish.assert_called_once()

    def test_result_rejects_nonnull_truth_and_persist(self):
        for change in ({"truth":True},{"persisted":True},{"route":"C19"}):
            with self.subTest(change=change), self.assertRaises(cli.Hold):
                cli.result_projection({**result(),**change}, {})


if __name__ == "__main__":
    unittest.main()
