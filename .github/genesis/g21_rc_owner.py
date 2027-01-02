"""Private qualification owner. Original portable main, one observer per boundary."""
from contextlib import ExitStack, contextmanager, redirect_stdout
import socketserver
import os
import sys
import threading

import g21_rc_protocol as protocol
from g21_rc_protocol import need, q, probe


class Capture:
    """Forward only recognized service messages to the anonymous parent pipe."""
    def __init__(self,emit):
        self.emit = emit
        self.buffer = ""

    def write(self,text):
        self.buffer += text
        need(len(self.buffer)<=protocol.LIMIT)
        if "\n" in self.buffer:
            line, self.buffer = self.buffer.split("\n",1)
            key,raw = line.split(" ",1)
            need(key in ("BCE_HARNESS_READY","BCE_HARNESS_EXIT") and not self.buffer)
            self.emit(key,protocol.decode(raw.encode()))
        return len(text)

    def flush(self):
        pass


def parent_watch(server, stop, fd):
    # Raw read avoids holding the buffered stdin lock at interpreter shutdown.
    try:
        if os.read(fd,1)==b"S":
            return
    except OSError:
        pass
    if not stop.is_set() and not server.stopping:
        try:
            from g21_rc_session import shutdown
            shutdown(server.server_port,server.owner_token,server.session_id)
        except Exception:
            pass  # No retry or release claim. Outer job watchdog remains mandatory.


def monitor(server, emit, order, stop):
    """Observe through the original handler, waiting for both lease and worker."""
    step = "OPEN"
    try:
        ctrl = server.controller
        from g21_portable_controller import Controller
        need(type(ctrl) is Controller and ctrl.phase=="READY"
             and ctrl.selection[1:]==(probe.MODEL_SHA,probe.MAP_SHA)
             and ctrl.config["policy"]==ctrl.scope.policy
             and ctrl.workspace==ctrl.scope.session/"workspace")
        # A second share-zero open must be refused specifically for a sharing conflict.
        import ctypes
        acl = ctrl.scope.acl
        handle = acl.create(str(ctrl.scope.meta/"owner.guard"),0x80000000,0,None,3,0x00200000,None)
        error = ctypes.get_last_error()
        if handle not in (0,None,ctypes.c_void_p(-1).value):
            acl.close(handle)
            raise ValueError("HOLD_OWNER")
        need(error==32 and ctrl.store.fd is None)
        ctrl.store.unchanged()
        emit("opened",q.private_seal(ctrl.scope).hex())
        last = None
        for index in range(1,2 if order is not None else 3):
            while not stop.is_set():
                with server.gate:
                    if server.last != last and server.active is None:
                        worker = ctrl.thread
                        last = server.last
                        break
                stop.wait(.025)
            else:
                return
            step = "JOIN"
            worker.join(90)
            need(not worker.is_alive())
            step = "RECEIPT"
            emit("turn",protocol.owner_turn(server,index,order))
    except Exception:
        detail = {"step":step}
        # Only read terminal data after joining this worker. Never send a task,
        # request identifier or a free-form reason, even on the private pipe.
        if step=="RECEIPT":
            with server.gate, ctrl.lock:
                task = ctrl.task or {}
                if server.last==last and ctrl.thread is worker and task.get("id")==last[1]:
                    detail.update(status=task.get("status"),reason=task.get("reason"),
                                  release=task.get("release"),phase=ctrl.phase,
                                  turn=getattr(ctrl.turn,"state",None))
        emit("fault",protocol.fault_fields(detail))


@contextmanager
def observe_main(service, model, emit, order):
    """Bind the existing setup trace when the unmodified main opens its actual Scope."""
    from g21_portable_scope import Scope
    previous = sys.gettrace()
    state = {}
    seen = dict(entered_session=False,writes=0,attempts=0,accepted=False)
    stop = threading.Event()
    with ExitStack() as stack:
        def trace(frame,event,arg):
            if event!="call":
                return None
            if frame.f_code is service.WindowsACL.new_root.__code__:
                seen["entered_session"] = True
            if frame.f_code is service.WindowsACL.write.__code__:
                seen["writes"] += 1
            if frame.f_code is service.run.__code__:
                seen["accepted"] = True
            if frame.f_code is Scope.open.__code__:
                need(not state and frame.f_locals["model"]==model)
                scope = frame.f_locals["self"]
                sys.settrace(previous)
                try:
                    state["setup"] = stack.enter_context(q.setup_trace(service,scope,model))
                finally:
                    sys.settrace(trace)
                def scope_exit(f,e,value):
                    if e=="return":
                        try:
                            result = state["setup"].receipt()
                        except Exception:
                            result = None
                        emit("admission",[result,*state["setup"].progress])
                return scope_exit
            if frame.f_code is socketserver.BaseServer.serve_forever.__code__:
                server = frame.f_locals["self"]
                need(isinstance(server,service.DeliveryServer) and "worker" not in state)
                threading.Thread(target=parent_watch,args=(server,stop,sys.stdin.fileno()),
                                 daemon=True).start()
                worker = threading.Thread(target=monitor,args=(server,emit,order,stop),daemon=True)
                state["worker"] = worker
                worker.start()
            return state["setup"].trace(frame,event,arg) if "setup" in state else previous(frame,event,arg)
        try:
            sys.settrace(trace)
            yield seen
        finally:
            sys.settrace(previous)
            stop.set()
            if "worker" in state:
                state["worker"].join(6)
                need(not state["worker"].is_alive())


def run(bundle, model, second, emitter):
    import g21_portable_service as entry
    import portable_service as service
    from g21_portable_scope import known_folder
    from g21_1r_cleanup_observer import watch
    signalled = threading.Event()
    def emit(kind,data):
        if second and kind=="turn":
            need(signalled.wait(5))
        emitter.send(kind,data)
        if kind=="signal":
            signalled.set()
    capture = Capture(emit)
    trace = None
    original = sys.argv
    try:
        sys.argv = [str(entry.__file__),"--rapid",str(model)]
        with redirect_stdout(capture), watch(service,bundle,known_folder()/"BCE-Genesis-PortableCPU"/"sessions") as trace:
            with ExitStack() as stack:
                order = (stack.enter_context(q.native.observe(service.e,lambda ok:emit("signal",ok)))
                         if second else None)
                with observe_main(service,model,emit,order) as seen:
                    try:
                        return entry.main()
                    finally:
                        if not seen["accepted"]:
                            # An exception before run cannot have reached its server or worker.
                            emit("early",seen)
    finally:
        sys.argv = original
        if trace is not None:
            emit("cleanup",q.cleanup.bounded_trace(trace))
