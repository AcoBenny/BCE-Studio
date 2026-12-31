"""Distinct CPU controller. Keep original generator, governor, bridge and native fence."""
import threading
import shutil
import resource_harness_endpoint as gateway
import g21_policy_store as ps
from g21_portable_lifecycle import Turn, SUCCESS
from g21_portable_store import Store, LIMIT, MAX
from g21_portable_scope import MAX_META
from portable_manifest import need, safe_chain


def bound_bridge(bridge, turn, selection):
    """Use private function bindings, preserving original code objects and all checks."""
    need(type(bridge) is gateway.ResourceBridge, "HOLD_BRIDGE_IDENTITY")

    def bind_engine(fn, **bindings):
        need(fn is gateway.pilot._engine and "lookup_policy" not in bindings, "HOLD_ENGINE_SCOPE")
        original_process = bindings["SuspendedProcess"]

        def launch(*args, **kwargs):
            gateway.pilot.check_cancel(turn.cancel)
            turn.before_process()
            return original_process(*args, **kwargs)

        bindings["SuspendedProcess"] = launch
        return gateway.bind_function(fn, lookup_policy=turn.lookup, **bindings)

    class Fence(gateway.NativeFence):
        run = gateway.bind_function(gateway.NativeFence.run, bind_function=bind_engine)

        def __init__(self, intent, plan, request, source, runtime):
            turn.failed = True
            need(turn.fence is None and (source.initial, source.sha256, source.model_map["map_sha256"])
                 == selection and plan["volume_sha256"] == plan["work_volume_sha256"]
                 == turn.store.scope.volume, "HOLD_BOUND_MODEL")
            super().__init__(intent, plan, request, source, runtime)
            turn.fence = self
            turn.failed = False

        def cpu_identity(self, host, work_host):
            turn.failed = True
            result = super().cpu_identity(host, work_host)
            need(host["storage"]["medium"] == work_host["storage"]["medium"] == "SSD",
                 "HOLD_PORTABLE_MEDIUM")
            turn.failed = False
            return result

    bridge.generate = gateway.bind_function(gateway.ResourceBridge.generate, NativeFence=Fence).__get__(bridge)
    return bridge


class Controller(gateway.Controller):
    def __init__(self, *, workspace, runtime_root, scope):
        super().__init__(workspace=workspace, runtime_root=runtime_root)
        self.phase = "STARTING"
        self.scope = scope
        self.store = Store(scope)
        self.turn = None
        self.selection = None

    def configure(self, body, *, persist=False):
        with self.lock:
            need(not persist and not self.closing and not self.busy() and not self.quarantined
                 and self.phase in ("STARTING","READY") and set(body) == {"models"}
                 and set(body["models"]) == {"Rapid"}, "HOLD_PORTABLE_SELECTION")
            self.phase = "VERIFYING"
            try:
                path = ps.product.local_path(body["models"]["Rapid"])
                safe_chain(path)
                need(path.suffix.lower() == ".gguf" and not path.is_relative_to(self.scope.root)
                     and not path.is_relative_to(gateway.cold.ROOT)
                     and ps.product.hd.windows_volume(path.parent) == self.scope.volume, "HOLD_MODEL_PATH")
                self.store.unchanged()
                with gateway.HeldFile(path, model=True) as source:
                    need(source.has_chat_template and not source.has_split_metadata, "HOLD_MODEL_FORMAT")
                    self.selection = source.initial, source.sha256, source.model_map["map_sha256"]
                result = super().configure(body, persist=False)
                need(result["status"] == "CONFIGURED_NOT_ADMITTED" and self.config["models"] == {"Rapid":path}
                     and self.config["policy"] == self.workspace/"policy"
                     and self.config["work"] == self.workspace/"work", "HOLD_CONFIGURATION")
                self.config = dict(self.config, policy=ps.product.local_path(str(self.store.path), True))
                self.phase = "READY"
                return result
            except Exception:
                # No worker or credential has been created during configuration.
                # Preserve the original owner's cleanup path for this refusal.
                self.phase = "CONFIGURATION_REFUSED"
                raise

    def quarantine(self):
        self.quarantined = True
        self.phase = "QUARANTINED"

    def generate(self, body):
        with self.lock:
            if (self.phase != "READY" or self.busy() or self.closing or self.quarantined
                    or (self.turn and not self.turn.closed)):
                return ps.product.hold("HOLD_CONTROLLER_OCCUPIED")
            if not (body.get("role") == "Rapid" and body.get("device") == "CPU"
                    and type(body.get("stream")) is bool and body.get("persistent") is False
                    and getattr(body.get("bce_plan"), "selection", None) == "EXPLICIT_ROLE"):
                return ps.product.hold("HOLD_PORTABLE_REQUEST")
            if len(self.scope.expected["reports"]) >= LIMIT:
                try:
                    self.store.unchanged()
                except Exception:
                    self.quarantine()
                    raise
                return ps.product.hold("HOLD_REPORT_QUOTA")
            # Leave room for staging and up to two new registration records.
            if shutil.disk_usage(self.store.path).free < 2*MAX + 2*MAX_META:
                return ps.product.hold("HOLD_STORAGE_BUDGET")
            turn = self.turn = Turn(self.store, body["stream"])
            self.phase = "ADMITTING"
            try:
                need(self.config["policy"] == self.store.path, "HOLD_STORE_BINDING")
                self.store.begin()
                result = super().generate(body)
                if "id" not in result:
                    turn.finish(result, original_ok=True)
                    self.phase = "READY"
                return result
            except Exception:
                self.quarantine()
                if not self.busy():
                    self.store.close()
                raise

    def _observe(self, config, result):
        with self.lock:
            turn = self.turn
            need(turn.worker is threading.current_thread() and turn.state == "RUNNING"
                 and result["model_sha256"] == self.selection[1]
                 and result["map_sha256"] == self.selection[2], "HOLD_OBSERVATION_IDENTITY")
        return self.store.observe(super()._observe, config, result)

    def _execute(self, taskid, config, request, cancel, persistent=False):
        ok = False
        with self.lock:
            turn = self.turn
        try:
            with self.lock:
                need(not persistent and self.thread is threading.current_thread() and self.cancel is cancel
                     and self.task["id"] == taskid and config["policy"] == self.store.path,
                     "HOLD_WORKER_BINDING")
                turn.bind(taskid, cancel, self.thread)
                self.bridge = bound_bridge(self.bridge, turn, self.selection)
            super()._execute(taskid, config, request, cancel, persistent)
            ok = True
        except Exception:
            ok = False
        finally:
            with self.lock:
                try:
                    turn.finish(self.task, original_ok=ok and not self.quarantined)
                    self.phase = "STOPPING" if self.closing else "READY"
                except Exception:
                    self.quarantine()
                    self.task.update(status="HOLD_PORTABLE_CUSTODY", stream_text="")
                    self.task.pop("completion", None)

    def snapshot(self, taskid):
        with self.lock:
            row = super().snapshot(taskid)
            if row.get("status") == SUCCESS and (self.turn is None or not self.turn.closed):
                row.update(status="EXECUTION_PENDING")
                row.pop("completion", None)
            return row

    def close(self):
        with self.lock:
            self.phase = "STOPPING"
        status = super().close()  # original joins the worker outside the controller lock
        with self.lock:
            if self.busy() or self.store.fd is not None or (self.turn and not self.turn.closed):
                self.quarantine()
            self.phase = "QUARANTINED" if self.quarantined else "CLOSED"
        return status
