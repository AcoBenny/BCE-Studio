"""Synthetic parser-contract tests only; no native host receipts, models or probes."""
import json
import unittest

from observer import InvalidTrace, observe


def event(method, **params):
    return json.dumps({"method": method, "params": params}).encode()


def thread():
    return event("thread/started", thread={"id": "fixture-thread", "sessionId": "fixture-session",
                 "ephemeral": True, "model": "fixture-alias", "modelProvider": "fixture-provider",
                 "preview": "private-fixture-message"})


def turn():
    return event("turn/started", threadId="fixture-thread", turn={"id": "fixture-turn"})


def usage(n=20, out=5):
    return event("thread/tokenUsage/updated", threadId="fixture-thread", turnId="fixture-turn",
                 tokenUsage={"total": {"inputTokens": n, "outputTokens": out,
                 "cachedInputTokens": 0, "reasoningOutputTokens": 0, "totalTokens": n + out}})


def item(method, key="fixture-item", kind="commandExecution", **extra):
    return event(method, threadId="fixture-thread", turnId="fixture-turn",
                 item={"id": key, "type": kind, "command": "private-fixture-command", **extra})


def finish():
    return event("turn/completed", threadId="fixture-thread",
                 turn={"id": "fixture-turn", "status": "completed", "durationMs": 11})


class ObserverTests(unittest.TestCase):
    def test_empty_is_hold(self):
        r = observe([])
        self.assertEqual(r["decision"], "HOLD_INCOMPLETE")
        self.assertIsNone(r["reported_thread_total_tokens"])
        self.assertFalse(r["p03_execution_authorized"])

    def test_technical_projection_never_admits(self):
        r = observe([thread(), turn(), usage(), item("item/started"),
                     item("item/completed"), finish()])
        self.assertEqual(r["decision"], "PARTIAL_DIAGNOSTIC")
        self.assertEqual(r["observed_action_like_start_items"], 1)
        self.assertEqual(r["reported_thread_total_tokens"]["inputTokens"], 20)
        self.assertEqual(r["reported_turn_duration_ms"], 11)
        self.assertEqual(r["exact_model_build"], "UNKNOWN")
        self.assertEqual(r["memory_isolation"], "NOT_VERIFIED")
        self.assertEqual(r["rca_host_intervention"], "NOT_VERIFIED")
        self.assertFalse(r["p03_execution_authorized"])
        self.assertNotIn("HOST_TOOL_OBSERVATION", json.dumps(r))

    def test_redacts_identifiers_text_and_arguments(self):
        r = observe([thread(), turn(), usage(),
                     item("item/started", kind="reasoning", text="private-fixture-reasoning"),
                     item("item/completed", kind="reasoning", text="private-fixture-reasoning"),
                     item("item/started"), item("item/completed"), finish()])
        text = json.dumps(r)
        self.assertNotIn("fixture-", text)
        self.assertNotIn("private-fixture", text)
        self.assertEqual(r["observed_action_like_start_items"], 1)

    def test_cross_thread_refused(self):
        with self.assertRaises(InvalidTrace):
            observe([thread(), event("turn/started", threadId="foreign", turn={"id": "different"})])

    def test_multiple_turn_refused(self):
        with self.assertRaises(InvalidTrace):
            observe([thread(), turn(), turn()])

    def test_duplicate_action_refused(self):
        with self.assertRaises(InvalidTrace):
            observe([thread(), turn(), item("item/started"), item("item/started")])

    def test_orphan_completion_refused(self):
        with self.assertRaises(InvalidTrace):
            observe([thread(), turn(), item("item/completed")])

    def test_missing_usage_or_unmatched_action_hold(self):
        self.assertEqual(observe([thread(), turn(), finish()])["decision"], "HOLD_INCOMPLETE")
        self.assertEqual(observe([thread(), turn(), usage(), item("item/started"),
                                  finish()])["decision"], "HOLD_INCOMPLETE")

    def test_counter_decrease_refused(self):
        with self.assertRaises(InvalidTrace):
            observe([thread(), turn(), usage(), usage(10)])

    def test_bool_counter_refused(self):
        with self.assertRaises(InvalidTrace):
            observe([thread(), turn(), usage(True)])

    def test_bad_json_and_duplicate_keys_refused(self):
        for raw in (b'{', b'{"method":"a","method":"b"}', b'{"x":NaN}'):
            with self.subTest(raw=raw):
                with self.assertRaises(InvalidTrace):
                    observe([raw])

    def test_reported_reroute_not_model_build(self):
        r = observe([thread(), turn(), usage(), event("model/rerouted",
                    threadId="fixture-thread", turnId="fixture-turn",
                    fromModel="fixture-old", toModel="fixture-new"), finish()])
        self.assertEqual(r["observed_model_reroute_notifications"], 1)
        self.assertEqual(r["exact_model_build"], "UNKNOWN")
        self.assertFalse(r["p03_execution_authorized"])

    def test_rpc_error_refused_without_leaking_error(self):
        with self.assertRaises(InvalidTrace) as e:
            observe([b'{"error":{"message":"private-fixture-error"}}'])
        self.assertNotIn("private-fixture-error", str(e.exception))


if __name__ == "__main__":
    unittest.main()
