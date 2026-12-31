"""Cloud unit checks for ordering and rejection. No model or completion fixture."""
import io
import json
from pathlib import Path
from queue import Queue
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import g21_cancel as run
from g21_cancel import witness as w

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"docs/nexus-x10/genesis"))
import portable_service as service


def evidence():
    events = list(w.ORDER)
    events.insert(events.index("native_cancel"),"live_at_cancel")
    events.insert(events.index("native_cancel"),"stop_requested")
    events.insert(events.index("native_return"),"reader_exit")
    return dict(events=events, attempts=1, signal_count=1, fault="NONE", real_dispatches=None,
                effect="HOLD_UNKNOWN_EFFECT", status="HOLD_PILOT", owned_exit=True, task_bound=True)


class Evidence(unittest.TestCase):
    def test_strict_order(self):
        self.assertEqual(w.assess(evidence()),("NONE",True))
        for name in evidence()["events"]:
            d = evidence()
            d["events"].remove(name)
            with self.subTest(name=name):
                self.assertNotEqual(w.assess(d)[0],"NONE")

    def test_premature_and_races(self):
        for early,late in (("cancel_request","nonterminal_content"),("reader_exit","event_set"),
                           ("native_return","native_cancel"),("process_exit","event_set"),
                           ("empty_job","process_exit"),("event_set","cancel_request")):
            d = evidence()
            events = d["events"]
            events.remove(early)
            events.insert(events.index(late),early)
            self.assertNotEqual(w.assess(d)[0],"NONE")

    def test_terminal_sse(self):
        for i in (0,7,9,13):
            d = evidence()
            d["events"].insert(i,"terminal_sse")
            self.assertEqual(w.assess(d),("terminal_sse",True))

    def test_no_invented_outcome_or_duplicate_attempt(self):
        for extra in (dict(attempts=2),dict(signal_count=2),dict(real_dispatches=0),
                      dict(real_dispatches=1),dict(effect="COMPLETION_OBSERVED"),
                      dict(status="PILOT_COMPLETION_RELEASE_PASS"),dict(task_bound=False)):
            self.assertNotEqual(w.assess(dict(evidence(),**extra))[0],"NONE")

    def test_release_independent(self):
        self.assertEqual(w.assess(dict(evidence(),fault="observer")),("observer",True))
        for key in ("owned_exit","task_bound"):
            self.assertEqual(w.assess(dict(evidence(),**{key:False})),("unconfirmed",False))

    def test_redaction(self):
        for extra in (dict(task="private"),dict(effect="private"),dict(events=["private"]),
                      dict(fault="private"),dict(status="private"),dict(attempts=True)):
            with self.assertRaises(ValueError):
                w.validate(dict(evidence(),**extra))
        records, ready, signal = {}, Queue(), Queue()
        run.collect(io.BytesIO(b"private\nG211R_SIGNAL true\nG211R_SIGNAL true\n"),records,ready,signal)
        self.assertTrue(records["invalid"])
        self.assertNotIn("private",json.dumps(records))

    def test_cancel_stream_not_just_header(self):
        role = dict(id="chatcmpl-"+"b"*32,object="chat.completion.chunk",model="Rapid",usage=None,
                    choices=[dict(index=0,delta=dict(role="assistant"),finish_reason=None)])
        err = dict(error=dict(message="HOLD_CANCELLED",type="bce_hold",code="HOLD_CANCELLED"))
        def encode(row):
            return b"data: "+json.dumps(row).encode()+b"\n\n"
        raw = encode(role)+b": waiting\n\n"+encode(err)
        run.cancelled_stream(raw)
        for bad in (encode(role),raw+b"data: [DONE]\n\n",encode(err),raw.replace(b"null",b'"stop"'),
                    raw.replace(b"HOLD_CANCELLED",b"other")):
            with self.assertRaises(ValueError):
                run.cancelled_stream(bad)

    def test_actual_stop_path_and_mismatched_request(self):
        # Original handler and stop logic, with no server socket, worker or inference.
        cold = service.e.cold
        for match in (True,False):
            lease = cold.Lease("a"*32,"b"*32,"Rapid",512,64)
            server = object.__new__(cold.Server)
            controller = object.__new__(cold.Controller)
            server.active, server.controller, server.gate, server.blocked = lease, controller, threading.RLock(), False
            controller.lock, controller.task = threading.RLock(), dict(id=lease.task)
            controller.cancel, controller.engine, controller.thread = threading.Event(), None, threading.current_thread()
            replies = []
            handler = SimpleNamespace(permitted=lambda:True,path="/v1/bce/cancel", server=server,
                body=lambda:dict(request_id=lease.request if match else "c"*32),
                reply=lambda status,body:replies.append(status),error=lambda status,code:replies.append(status))
            with patch.object(service.e.launch.membership,"MemberReader",return_value=None):
                obj = w.Witness(service.e, None)
            obj.server, obj.lease, obj.controller, obj.cancel = server, lease, controller, controller.cancel
            obj.data["signal_count"] = 1
            obj.proc = SimpleNamespace(alive=lambda:False)
            try:
                sys.settrace(obj.trace)
                cold.Handler.do_POST(handler)
            finally:
                sys.settrace(None)
            self.assertEqual(replies,[202 if match else 409])
            self.assertEqual(controller.cancel.is_set(),match)
            self.assertEqual("event_set" in obj.data["events"],match)
            self.assertEqual(obj.data["fault"],"live_at_cancel" if match else "cancel_request")
            self.assertNotIn(lease.request,json.dumps(obj.data))
            self.assertNotIn(lease.task,json.dumps(obj.data))


if __name__ == "__main__":
    unittest.main()
