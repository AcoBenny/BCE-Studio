"""Single-flight CPU/Vulkan controller with cold default and opt-in owned residency."""
from pathlib import Path
import threading
import time
import uuid
import re
import itertools
import copy

import alpha_pilot as pilot
import backend_bridge as bridge
import hardware_governor as h
import navigator as nav
import local_preflight as export
import hardware_discovery as hd
import product_chat as chat
import model_map as mm
import product_runtime as runtime
import product_diagnostic as diagnostic
from product_settings import safe_chain

ROLES=h.ROLES
LIMIT=64


def hold(reason):
    return {"status":reason,"real_dispatches":0,"authority":False}


def local_path(value, directory=False):
    if type(value) is not str or len(value)>4096 or not value:
        raise ValueError("HOLD_PATH")
    p=Path(value)
    if not p.is_absolute() or p.is_symlink() or getattr(p,"is_junction",lambda:False)():
        raise ValueError("HOLD_PATH")
    safe_chain(p)
    if not (p.is_dir() if directory else p.is_file()):
        raise ValueError("HOLD_PATH_MISSING")
    return p


def choose(prompt, mode, role=None, allowed=None, *, gpu=False):
    suffix="-GPU" if gpu else "-CPU"
    if mode=="manual":
        if allowed is not None:
            raise ValueError("HOLD_SELECTION")
        selected=nav.select_request(mode,role=role,route=str(role)+suffix)
        return selected,"EXPLICIT_MANUAL"
    # Local bounded heuristic, *not* semantic classification or accuracy evidence.
    size=len(prompt.encode("utf-8"))
    category="simple" if size<=256 else "medium" if size<=1024 else "complex"
    routes=[r+suffix for r in allowed] if type(allowed) is list else None
    if mode=="hybrid" and (not allowed or any(r not in ROLES for r in allowed)):
        raise ValueError("HOLD_HYBRID_ALLOWLIST")
    if mode not in ("auto","hybrid") or role is not None or (mode=="auto" and allowed is not None):
        raise ValueError("HOLD_SELECTION")
    selected=nav.select_request(mode,complexity=category,allowed_routes=routes)
    if mode=="hybrid" and selected not in allowed:
        raise ValueError("HOLD_ROUTE_NOT_ALLOWED")
    return selected,"UTF8_LENGTH_HEURISTIC_"+category.upper()


class Controller:
    IDLE_SECONDS = 90

    def _release_session(self):
        """Called under self.lock only when the generator is suspended."""
        if self.idle_timer:
            self.idle_timer.cancel()
            self.idle_timer=None
        if self.engine is None:
            return not self.quarantined
        engine,self.engine=self.engine,None
        self.binding=None
        release="HOLD_RELEASE_UNCONFIRMED"
        try:
            next(engine)
        except StopIteration as end:
            if isinstance(end.value,dict):
                release=end.value.get("release",release)
        except Exception:
            pass
        self.quarantined |= release!="OWNED_JOB_EXIT"
        if self.task and self.task.get("release")=="OWNED_JOB_RESIDENT":
            self.task.update(release=release,phase="HOLD" if self.quarantined else "UNLOADED")
        return not self.quarantined

    def _expire(self):
        with self.lock:
            if self.idle_timer is threading.current_thread():
                self._release_session()

    def _persistent_turn(self, config, request, cancel, emit, phase, activity):
        engine=self.engine
        self.engine=None
        cold=engine is None
        if cold:
            engine=pilot._engine(config["archive"],config["models"][request.role],config["work"],
                                 persistent=True,authorize=True,request=request,cancel=cancel,
                                 policy_dir=config["policy"],emit=emit,phase=phase,activity=activity)
        try:
            result=next(engine) if cold else engine.send((request,cancel,emit,phase,activity))
        except StopIteration as end:
            self.binding=None
            return end.value
        with self.lock:
            self.engine=engine
            self.binding=(request.role,request.threads,result["context_tokens"],request.gpu,config["archive"])
        return result


    def __init__(self, settings=None, *, workspace=None, runtime_root=None):
        self.settings=settings
        self.workspace=Path(workspace) if workspace is not None else None
        self.bundled=runtime.bundled_archive(runtime_root) if runtime_root is not None else runtime.bundled_archive()
        self.vulkan=self.bundled.with_name(runtime.VULKAN_ASSET)
        self.dual=self.vulkan.exists() or (self.bundled.parent.parent/"BCE-ANN-Alpha24.exe").exists()
        self.settings_status="SESSION_ONLY" if settings is None else "NOT_SAVED"
        self.lock=threading.RLock()
        self.bridge=bridge.OwnedLocalBridge()
        self.engine=self.binding=self.idle_timer=None
        self.config=None
        self.task=None
        self.cancel=None
        self.thread=None
        self.closing=False
        self.quarantined=False
        if settings is not None:
            try:
                saved=settings.load()
                if saved is not None:
                    result=self.configure(saved,persist=False)
                    self.settings_status="RESTORED_NOT_ADMITTED" if "roles" in result else result["status"]
            except (OSError,ValueError,TypeError):
                self.settings_status="HOLD_SETTINGS_READ"

    def busy(self):
        return self.thread is not None and self.thread.is_alive()

    def _task_view(self):
        if self.task is None:return None
        result=dict(self.task)
        if result["status"]=="EXECUTION_PENDING":
            now=time.monotonic()
            result.update(elapsed_ms=round((now-self.task_at)*1000),
                          phase_elapsed_ms=round((now-self.phase_at)*1000),
                          activity_age_ms=round((now-self.activity_at)*1000))
        return result

    def status(self):
        with self.lock:
            models=self.config["models"] if self.config else {}
            return {"status":"HOLD_RELEASE_UNCONFIRMED" if self.quarantined else
                    "BUSY" if self.busy() else "CONFIGURED_NOT_ADMITTED" if self.config else "NOT_CONFIGURED",
                    "roles":{r:{"status":"CONFIGURED_NOT_ADMITTED" if r in models else "UNAVAILABLE",
                                "name":models[r].name if r in models else None,
                    "duplicate_path":r in models and sum(p==models[r] for p in models.values())>1} for r in ROLES},
                    "gpu":"VULKAN_BUNDLED_REQUIRES_ADMISSION" if self.dual else "VULKAN_ZIP_REQUIRED","runtime":"LLAMA_CPP_B13667",
                    "resident":self.engine is not None,"task":self._task_view(),"active":self.busy(),
                    "memory_policy":"ADVISORY_ONLY","settings":self.settings_status,
                    "capabilities":{"CPU":"PINNED_RUNTIME_REQUIRED","GPU":"VULKAN_PIN_AND_OFFLOAD_WITNESS_REQUIRED",
                        "AUTO":"GPU_FIRST_NO_RETRY" if self.dual else "GPU_WITH_EXPLICIT_ZIP_ELSE_CPU","chat":"NATIVE_TEMPLATE_REQUIRED","stream":"NATIVE_SSE_REQUIRED","residency":"COLD_DEFAULT_SESSION_OPT_IN","context_profiles":list(pilot.CONTEXT_PROFILES),"max_output":2048,"live_activity":"MEASURED_HOST_AND_HASH_PROGRESS","reasoning_summary":"OPTIONAL_EXPLICIT_PROVIDER_FIELD"}}

    def configuration(self):
        with self.lock:
            vk="HOLD_VULKAN_CUSTODY"
            try:
                if self.dual and pilot.native.file_sha(local_path(str(self.vulkan)))==pilot.native.VULKAN_SHA:
                    vk="VULKAN_VERIFIED"
            except (OSError,ValueError):pass
            defaults=dict(archive="",work_dir=str(self.workspace / "work") if self.workspace else "",
                          policy_dir=str(self.workspace / "policy") if self.workspace else "")
            if self.config is None:return {"status":self.settings_status,"config":None,"defaults":defaults,
                                            "vulkan_status":vk,"runtime_status":runtime.runtime_status(self.bundled)}
            return {"status":self.settings_status,"config":dict(
                archive="" if self.config["archive"]==self.bundled else str(self.config["archive"]),work_dir=str(self.config["work"]),
                models={k:str(v) for k,v in self.config["models"].items()},
                policy_dir=str(self.config["policy"]) if self.config["policy"] else ""),
                    "defaults":defaults,"vulkan_status":vk,"runtime_status":runtime.runtime_status(self.config["archive"])}

    def configure(self, body, *, persist=True):
        with self.lock:
            if self.busy() or self.closing or self.quarantined:
                return hold("HOLD_CONTROLLER_OCCUPIED")
            if not self._release_session():return hold("HOLD_RELEASE_UNCONFIRMED")
            try:
                if type(body) is not dict or set(body)-{"archive","work_dir","models","policy_dir"}:
                    raise ValueError("HOLD_CONFIG")
                archive=local_path(body["archive"]) if body.get("archive") else runtime.verify_archive(self.bundled)
                if self.workspace is not None and body.get("archive"):
                    runtime.verify_archive(archive)
                if archive.suffix.lower()!=".zip":
                    raise ValueError("HOLD_EXACT_RUNTIME_ARCHIVE_REQUIRED")
                if type(body["models"]) is not dict or not body["models"] or set(body["models"])-set(ROLES):
                    raise ValueError("HOLD_ROSTER")
                models={r:local_path(v) for r,v in body["models"].items()}
                if any(p.suffix.lower()!=".gguf" for p in models.values()):
                    raise ValueError("HOLD_GGUF_REQUIRED")
                if self.workspace is not None:
                    # Production-owned workspace only; legacy paths are not migrated silently.
                    work=self.workspace / "work"
                    policy=self.workspace / "policy"
                    for folder in (work,policy):
                        safe_chain(folder)
                        if any(model.is_relative_to(folder) or folder==model.parent for model in models.values()):
                            raise ValueError("HOLD_WORK_MODEL_OVERLAP")
                        folder.mkdir(parents=True,exist_ok=True)
                        safe_chain(folder)
                    # Explicitly selected legacy custom locations remain on disk untouched.
                    # No inference until the model is separately admitted.
                else:
                    work=local_path(body["work_dir"],True)
                    policy=local_path(body["policy_dir"],True) if body.get("policy_dir") else None
            except (ValueError,TypeError,KeyError,OSError) as exc:
                reason=str(exc)
                return hold(reason if re.fullmatch("HOLD_[A-Z0-9_]+",reason) else "HOLD_CONFIG")
            if persist and self.settings is not None:
                saved=dict(archive="" if archive==self.bundled else str(archive),work_dir=str(work),models={k:str(v) for k,v in models.items()},
                           policy_dir=str(policy) if policy else "")
                try:
                    self.settings.save(saved)
                    self.settings_status="SAVED_NOT_ADMITTED"
                except (OSError,ValueError,TypeError):
                    return hold("HOLD_SETTINGS_WRITE")
            self.config=dict(archive=archive,work=work,models=models,policy=policy)
            self.task=None
            return self.status()

    def hardware(self):
        with self.lock:
            if self.config is None:return hold("HOLD_CONFIGURE_MODELS_FIRST")
            import product_discovery
            work=self.config["work"]
            result=product_discovery.hardware(str(work))
            policy=self.config["policy"]
            if policy is not None:
                result["policy_storage"]=product_discovery.hardware(str(policy))["storage"]
            return result

    def inspect_model(self, role):
        with self.lock:
            if self.busy() or self.closing or self.quarantined:
                return hold("HOLD_CONTROLLER_OCCUPIED")
            if self.config is None or type(role) is not str or role not in self.config["models"]:
                return hold("HOLD_SELECTED_ROLE_UNAVAILABLE")
            try:
                mapped=mm.build_map(self.config["models"][role],full_hash=False)
                return dict(status="MODEL_MAP_HEADER_ONLY",role=role,
                    architecture=mapped["architecture"],topology_status=mapped["topology_status"],
                    file_bytes=mapped["file_bytes"],tensor_count=len(mapped["tensors"]),
                    macro_nodes=len(mapped["macro"]),map_sha256=None,authority=False,
                    carrier="HOLD_NO_OPERATOR_CONTROL",spark="HOLD_NO_OPERATOR_CONTROL",real_dispatches=0)
            except (ValueError,OSError,TypeError,RuntimeError):
                return hold("HOLD_MODEL_MAP_INSPECTION")

    def provider(self):
        with self.lock:
            if self.busy() or self.closing or self.quarantined:return hold("HOLD_CONTROLLER_OCCUPIED")
            if self.config is None and not self.bundled.is_file():return hold("HOLD_NOT_CONFIGURED")
            try:
                with bridge.HeldFile(self.config["archive"] if self.config else self.bundled,runtime_max_bytes=pilot.native.MAX_ARCHIVE) as artifact:
                    if artifact.sha256!=pilot.native.ARCHIVE_SHA:return hold("HOLD_ARCHIVE_DIGEST")
                return dict(status="CPU_ARCHIVE_IDENTITY_MATCH_NOT_ADMITTED",
                            archive_sha256=pilot.native.ARCHIVE_SHA,server_sha256=pilot.real.SERVER_SHA,
                            gpu=self.configuration()["vulkan_status"] if self.dual else "HOLD_NO_ENGINE_GPU_ADMISSION",real_dispatches=0,authority=False)
            except (ValueError,OSError,TypeError,RuntimeError):return hold("HOLD_RUNTIME_IDENTITY")

    def diagnose(self, body):
        with self.lock:
            if self.busy() or self.closing or self.quarantined:return hold("HOLD_CONTROLLER_OCCUPIED")
            if not self.config:return hold("HOLD_NOT_CONFIGURED")
            if (type(body) is not dict or set(body)!={"role","context_tokens","threads","authorize"}
                or body["authorize"] is not True or type(body["role"]) is not str
                or body["role"] not in self.config["models"]
                or type(body["context_tokens"]) is not int or body["context_tokens"] not in pilot.CONTEXT_PROFILES
                or type(body["threads"]) is not int or body["threads"] not in (1,2,4,8)):
                return hold("HOLD_DIAGNOSTIC_REQUEST")
            if not self.dual or self.configuration()["vulkan_status"]!="VULKAN_VERIFIED":
                return hold("HOLD_VULKAN_CUSTODY")
            if not self._release_session():return hold("HOLD_RELEASE_UNCONFIRMED")
            self.task_at=self.phase_at=self.activity_at=time.monotonic()
            self.task=dict(id=uuid.uuid4().hex,status="EXECUTION_PENDING",diagnostic=True,
                           role=body["role"],phase="VERIFYING",authority=False)
            self.cancel=threading.Event()
            self.thread=threading.Thread(target=diagnostic.execute,
                args=(self,body["role"],body["context_tokens"],body["threads"]))
            self.thread.start()
            return dict(self.task)

    def generate(self, body):
        with self.lock:
            if self.busy() or self.closing or self.quarantined:
                return hold("HOLD_CONTROLLER_OCCUPIED")
            if self.config is None:
                return hold("HOLD_NOT_CONFIGURED")
            try:
                if type(body) is not dict or set(body)-{"prompt","mode","role","allowed","max_tokens","device","authorize","messages","stream","context_tokens","threads","persistent","gpu_archive"}:
                    raise ValueError("HOLD_REQUEST")
                if body.get("authorize") is not True:
                    raise ValueError("HOLD_EXPLICIT_INFERENCE_AUTHORIZATION")
                persistent=body.get("persistent",False)
                if type(persistent) is not bool:raise ValueError("HOLD_REQUEST")
                device=body.get("device","CPU")
                if device not in ("CPU","AUTO","GPU"):raise ValueError("HOLD_DEVICE_SELECTION")
                config=self.config
                gpu=body.get("gpu_archive","")
                if type(gpu) is not str or (device=="CPU" and gpu):
                    raise ValueError("HOLD_GPU_ARCHIVE_SELECTION")
                if self.dual and device!="CPU" and not gpu:
                    gpu=str(self.vulkan)
                if device=="GPU" and not gpu:
                    raise ValueError("HOLD_NO_ENGINE_GPU_ADMISSION")
                if gpu:
                    archive=local_path(gpu)
                    if archive.suffix.lower()!=".zip":raise ValueError("HOLD_GPU_ARCHIVE_SELECTION")
                    config=dict(config,archive=archive)
                history=chat.messages(body["messages"]) if "messages" in body else None
                prompt=history[-1]["content"] if history is not None else body["prompt"]
                if history is not None and "prompt" in body and body["prompt"]!=prompt:
                    raise ValueError("HOLD_CHAT_BINDING")
                if type(prompt) is not str or not prompt.strip() or len(prompt.encode("utf-8"))>12000:
                    raise ValueError("HOLD_REQUEST_BOUND")
                role,reason=choose(prompt,body.get("mode","manual"),body.get("role"),body.get("allowed"),gpu=bool(gpu))
                if body.get("mode")=="auto" and len(self.config["models"])==1:
                    role=next(iter(self.config["models"]));reason="AUTO_ONLY_CONFIGURED_ROLE"
                request=pilot.CompletionRequest(prompt,role,body.get("max_tokens",64),history,body.get("stream",False),body.get("context_tokens",256),body.get("threads",2),gpu=bool(gpu))
                request.workload()
                if role not in self.config["models"]:
                    raise ValueError("HOLD_SELECTED_ROLE_UNAVAILABLE")
            except (ValueError,TypeError,KeyError,UnicodeError) as exc:
                why=str(exc)
                return hold(why if re.fullmatch("HOLD_[A-Z0-9_]+",why) else "HOLD_REQUEST")
            if self.engine is not None:
                if (persistent and self.binding[:2]==(role,request.threads)
                        and request.context_tokens in (0,self.binding[2])
                        and self.binding[3:]==(request.gpu,config["archive"])):
                    self.idle_timer.cancel()
                    self.idle_timer=None
                elif not self._release_session():
                    return hold("HOLD_RELEASE_UNCONFIRMED")
            taskid=uuid.uuid4().hex
            self.cancel=threading.Event()
            self.task_at=self.phase_at=self.activity_at=time.monotonic()
            self.task=dict(id=taskid,status="EXECUTION_PENDING",role=role,selection=reason,
                           device="HYBRID" if gpu else "CPU",
                           device_selection="VULKAN_GPU_FIRST" if gpu else "AUTO_CPU_NO_GPU_ZIP" if device=="AUTO" else "EXPLICIT_CPU",
                           real_dispatches=None,authority=False,stream_text="",streaming=request.stream,
                           phase="VERIFYING",context_tokens=request.context_tokens,max_tokens=request.output_tokens,
                           activity={},telemetry={},stream_chunks=0)
            self.thread=threading.Thread(target=self._execute,args=(taskid,config,request,self.cancel,persistent))
            self.thread.start()
            return dict(self.task)

    def _execute(self, taskid, config, request, cancel, persistent=False):
        monitor_stop=threading.Event()
        def monitor():
            before=None
            while not monitor_stop.is_set():
                row={}
                try:
                    memory=pilot.real.host_memory()
                    row.update(ram_available=memory["ram"],ram_total=memory["ram_total"],
                               commit_available=memory["commit"])
                except (OSError,ValueError,TypeError,KeyError,AttributeError):
                    pass
                try:
                    ticks=pilot.real.host_cpu_ticks()
                    row["cpu_percent"]=pilot.real.cpu_percent(before,ticks);before=ticks
                except (OSError,ValueError,TypeError,KeyError,AttributeError):
                    before=None
                # Independent metrics; missing values are never invented.
                with self.lock:
                    if self.task and self.task["id"]==taskid:self.task["telemetry"]=row
                if monitor_stop.wait(1):return
        watcher=threading.Thread(target=monitor)
        watcher.start()
        try:
            def emit(piece):
                with self.lock:
                    if self.task and self.task["id"]==taskid:
                        self.task["stream_text"]+=piece
                        self.task["stream_chunks"]+=1
                        self.activity_at=time.monotonic()
            def phase(value):
                with self.lock:
                    if self.task and self.task["id"]==taskid:
                        self.task["phase"]=value
                        self.task["activity"]={}
                        self.phase_at=self.activity_at=time.monotonic()
            def activity(data):
                with self.lock:
                    if self.task and self.task["id"]==taskid:
                        if "step" in data:self.task["activity"]={k:data[k] for k in ("step","bytes_done","bytes_total") if k in data}
                        if "process" in data:self.task["live_process"]=copy.deepcopy(data["process"])
                        if "gpu_os" in data:self.task["gpu_os"]=copy.deepcopy(data["gpu_os"])
                        if "diagnostics" in data:self.task["diagnostics"]=copy.deepcopy(data["diagnostics"])
                        if "step" in data:self.activity_at=time.monotonic()
            if persistent:
                r=self._persistent_turn(config,request,cancel,emit if request.stream else None,phase,activity)
            else:
                r=self.bridge.generate(config["archive"],config["models"][request.role],config["work"],
                                   request=request,cancel=cancel,policy_dir=config["policy"],emit=emit if request.stream else None,phase=phase,activity=activity)
            # Retain only necessary UI fields; never export prompts, responses or private paths.
            view={k:r[k] for k in ("status","reason","real_dispatches","neural_inference","release","load_ms","load_kind","turn","turn_ms",
                    "wall_us","memory","policy","policy_observation","model_sha256","map_sha256","runtime_sha256",
                    "resource_scope","chat_template","model_map","diagnostics","context_tokens","max_tokens","phase") if k in r}
            resident=persistent and r.get("status")=="SESSION_COMPLETION_RESIDENT" and r.get("release")=="OWNED_JOB_RESIDENT"
            if resident or (r.get("status")=="PILOT_COMPLETION_RELEASE_PASS" and r.get("release")=="OWNED_JOB_EXIT"):
                view["completion"]=r["completion"]
                elapsed=r.get("wall_us")
                view["tokens_per_second"]=round(r["completion"]["tokens_predicted"]*1e6/elapsed,2) if elapsed else None
                view["observation_export"]="SESSION_ONLY" if resident else self._observe(config,r)
            elif r.get("release") not in ("NOT_STARTED","OWNED_JOB_EXIT","OWNED_PROCESS_EXIT_UNASSIGNED"):
                with self.lock:
                    self.quarantined=True
        except Exception:
            # Unknown adapter failure is never retried. Reopening does not assert release.
            with self.lock:
                self.quarantined=True
            view={"status":"HOLD_CONTROLLER_UNKNOWN","release":"HOLD_RELEASE_UNCONFIRMED","real_dispatches":None}
        finally:
            monitor_stop.set();watcher.join()
        with self.lock:
            if self.task and self.task["id"]==taskid:
                self.task.update(view)
                self.task["elapsed_ms"]=round((time.monotonic()-self.task_at)*1000)
                self.task["activity"]={}
                self.task.pop("live_process",None)
                if self.engine is not None:
                    if self.closing or cancel.is_set() or self.quarantined:
                        self._release_session()
                        self.task.update(status="HOLD_SESSION_STOPPED",phase="HOLD",stream_text="")
                        self.task.pop("completion",None)
                    else:
                        self.idle_timer=threading.Timer(self.IDLE_SECONDS,self._expire)
                        self.idle_timer.daemon=True
                        self.idle_timer.start()
                if view["status"] not in ("PILOT_COMPLETION_RELEASE_PASS","SESSION_COMPLETION_RESIDENT"):
                    self.task["stream_text"]=""

    @staticmethod
    def _observe(config,r):
        folder=config["policy"]
        if folder is None or not r.get("policy",{}).get("storage_verified"):
            return "HOLD_NO_VERIFIED_SSD"
        try:
            host=hd.discover(folder)
            if host.get("cpu_hardware_sha256")!=r.get("hardware_sha256") or host.get("volume_sha256")!=r.get("volume_sha256") or host.get("storage",{}).get("medium")!="SSD":
                return "HOLD_OBSERVATION_SCOPE_CHANGED"
            if len(list(itertools.islice(folder.glob("bce-ann-preflight-*.json"),LIMIT)))>=LIMIT:
                return "HOLD_OBSERVATION_LIMIT"
            record={k:r[k] for k in ("model_sha256","map_sha256","runtime_sha256","strategy_sha256",
                                     "hardware_sha256","volume_sha256","role","load_ms","wall_us","memory",
                                     "resource_scope","release") if k in r}
            record.update(schema="BCE-ANN-MEASURED-OBSERVATION-1",origin="MEASURED_NOT_EQUIVALENCE",
                          authority=False,policy_promotion=False)
            record["tokens"]={k:r["completion"][k] for k in ("tokens_predicted","tokens_evaluated")}
            export.export_report(dict(report=record,sha256=h.identity(record)),folder)
            return "OBSERVATION_SAVED_NOT_PROMOTED"
        except (OSError,ValueError,TypeError,KeyError):
            return "HOLD_OBSERVATION_EXPORT"

    def snapshot(self, taskid):
        with self.lock:
            if self.task is None or self.task["id"]!=taskid:return hold("HOLD_TASK_CHANGED")
            return dict(self.task)

    def stop_task(self, taskid):
        with self.lock:
            if self.task is not None and self.task["id"]==taskid:return self.stop()
            return hold("HOLD_TASK_CHANGED")

    def stop(self):
        with self.lock:
            if self.engine is not None and self.idle_timer is not None:
                ok=self._release_session()
                return {"status":"UNLOADED" if ok else "HOLD_RELEASE_UNCONFIRMED","release":self.task["release"]}
            if self.busy():
                self.cancel.set()
                return {"status":"STOP_REQUESTED","release":"PENDING"}
            return {"status":"IDLE","release":self.task.get("release") if self.task else "NOT_STARTED"}

    def close(self):
        with self.lock:
            self.closing=True
            self.stop()
            thread=self.thread
        if thread:
            thread.join()  # worker owns handles; never abandon it on shutdown
        with self.lock:self._release_session()
        return self.status()

    def wait(self, taskid, seconds=1000):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            with self.lock:
                if self.task is None or self.task["id"]!=taskid:
                    return hold("HOLD_TASK_CHANGED")
                if not self.busy():
                    return dict(self.task)
            time.sleep(.1)
        return hold("HOLD_WAIT_TIMEOUT")
