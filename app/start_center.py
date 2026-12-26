"""One local Arena entry point; explicit experimental installed scope, no fallback."""
import http.client
import hashlib
import json
import stat
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import threading
import time
import webbrowser

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))
import launch
import arena_converter
import arena_service

core = launch.core
MODES = arena_service.selectable_modes()
READY = re.compile(r"BCE READY (http://127\.0\.0\.1:(\d{1,5})/)\s*")


def absolute(value, label):
    path = Path(value)
    core.require(path.is_absolute() and ".." not in path.parts, "Choose absolute " + label)
    return path


def local_identity(path, expected="", progress=lambda done,total: None):
    """Compute local identity, not provenance; compare external digest if supplied."""
    path = absolute(str(path), "input")
    core.safe_dir(path.parent)
    before = core.no_link(path)
    core.require(0 < before.st_size <= 64 * 1024**3, "Input outside supported size")
    core.require(not expected or core.sha(expected), "Invalid independently supplied SHA-256")
    def stamp(info):
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    h = hashlib.sha256()
    done = 0
    with path.open("rb") as f:
        opened = os.fstat(f.fileno())
        core.require(stat.S_ISREG(opened.st_mode) and stamp(opened) == stamp(before),
                     "Input changed before hashing")
        if path.suffix.lower() == ".gguf":
            core.require(f.read(4) == b"GGUF", "Not a GGUF header")
            f.seek(0)
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
            done += len(chunk)
            core.require(done <= before.st_size, "Input changed while hashing")
            progress(done, before.st_size)
        core.require(stamp(os.fstat(f.fileno())) == stamp(before), "Input changed while hashing")
    core.safe_dir(path.parent)
    core.require(stamp(core.no_link(path)) == stamp(before) and done == before.st_size,
                 "Input changed while hashing")
    digest = h.hexdigest()
    core.require(not expected or digest == expected, "External SHA-256 mismatch")
    return digest


def read_header_preview(path):
    """Bounded C13 read in a disposable process; no profile or admission."""
    path = absolute(str(path), "input")
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith("PYTHON")}
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    try:
        proc = subprocess.run([sys.executable, "-I", "-B", str(APP/"start_center.py"),
                               "--preview-header", str(path)], cwd=APP.parent, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=120, shell=False)
        core.require(proc.returncode == 0 and len(proc.stdout) <= 1024,
                     "GGUF header preflight refused; no hash or conversion attempted")
        report = json.loads(proc.stdout)
        core.require(type(report) is dict and set(report) == {
            "hash_status", "decoder_status", "architecture", "tensor_count",
            "file_bytes", "compatibility", "adapter_availability"}
            and report["hash_status"] == "HEADER_ONLY"
            and report["decoder_status"] == "NOT_VALIDATED"
            and report["architecture"] in ("llama", "gemma4", "unknown")
            and type(report["tensor_count"]) is int and report["tensor_count"] > 0
            and type(report["file_bytes"]) is int and report["file_bytes"] > 0
            and report["compatibility"] in ("UNSUPPORTED_ARCHITECTURE",
                "UNSUPPORTED_SHARDED", "INSPECTED_CANDIDATE_NOT_CONVERTIBLE")
            and report["adapter_availability"] in ("UNIMPLEMENTED",
                "UNKNOWN_ARCHITECTURE", "EXPERIMENTAL_SCHEMA_ONLY"),
            "Invalid header-only response")
        return report
    except (OSError, subprocess.TimeoutExpired, ValueError, UnicodeError) as exc:
        raise ValueError("GGUF header preflight refused; no hash or conversion attempted") from exc


def preflight_identity(path, expected="", progress=lambda done,total: None,
                       on_preview=lambda preview: None):
    preview = read_header_preview(path)
    on_preview(preview)
    # This is an early refusal only. C20 still rehashes, validates schema,
    # resource limits, exact rights and destination before any conversion.
    core.require(preview["compatibility"] == "INSPECTED_CANDIDATE_NOT_CONVERTIBLE"
                 and preview["architecture"] == "llama"
                 and preview["adapter_availability"] == "EXPERIMENTAL_SCHEMA_ONLY",
                 "Header-only HOLD: " + preview["architecture"] + " · " +
                 preview["compatibility"] + "; no full hash or conversion")
    return local_identity(path, expected, progress)


def suggested_target(source, workspace):
    """Choose a free sibling without reserving or overwriting anything."""
    source = absolute(str(source), "input")
    for n in range(100):
        name = source.stem + ("" if n == 0 else f"-{n}") + ".bcebrain"
        target = arena_converter.selected_target(Path(workspace), source, source.with_name(name))
        if not os.path.lexists(target) and not os.path.lexists(Path(str(target)+".c14-work")):
            return str(target)
    raise ValueError("No free destination; choose one explicitly")


def profile_suggestion(workspace, mode, name="alpha"):
    """Read-only suggestion; original session validates ownership and budget."""
    root = core.safe_dir(Path(workspace)) / arena_converter.MODES[mode]
    profile = root / arena_converter.profile_name(name)
    if not os.path.lexists(profile):
        return "4", True
    core.safe_dir(profile)
    owner = ("BCE-ARENA-CONVERTER-1:" + mode + "\n").encode()
    arena_converter.exact(root/".arena-owner", owner)
    arena_converter.exact(profile/".arena-profile", owner)
    import json
    config_path = profile/"config.json"
    core.require(core.no_link(config_path).st_size <= 16384, "Profile config too large")
    config = json.loads(config_path.read_bytes())
    budget = config.get("budget_mib")
    core.require(type(budget) is int and 1 <= budget <= 128, "Profile budget invalid")
    return str(budget), False


def command_for(values):
    """Bind an exact digest; GGUF rights remain independently checked in C20."""
    if launch.packaged_core.is_file():
        arena_converter.installed_scope()
    core.require(values["mode"] in MODES, "Select a mode")
    mode, engine = MODES[values["mode"]]
    arena_service.require_route(mode, engine)
    data = core.safe_dir(absolute(values["workspace"], "workspace"))
    core.require(not data.is_relative_to(arena_converter.application_tree()) and not arena_converter.application_tree().is_relative_to(data),
                 "Workspace must be outside the source tree")
    args = [sys.executable, "-I", "-B", "-u", str(APP/"launch.py"),
            "--data", str(data), "--product-mode", mode, "--no-browser", "--supervised"]
    if engine:
        return args + ["--engine", engine]
    if mode == "fcr015":
        return args + (["--create-profile"] if values["create"] is True else [])
    name = arena_converter.profile_name(values["profile"])
    digest = values["digest"].strip()
    core.require(core.sha(digest), "Select a verified Brain digest or calculate GGUF identity first")
    src = absolute(values["input"], "input")
    core.safe_dir(src.parent)
    core.no_link(src)
    core.require(not src.is_relative_to(data) and
                 (not launch.packaged_core.is_file() or not src.is_relative_to(arena_converter.application_tree())),
                 "Input must be outside managed workspace and application")
    core.require(src.suffix.lower() == (".gguf" if mode == "gguf" else ".bcebrain"),
                 "Select the correct model/Brain format")
    budget = values["budget"].strip()
    core.require(re.fullmatch(r"[1-9][0-9]{0,2}", budget) and 1 <= int(budget) <= 128,
                 "Profile budget must be 1–128 MiB")
    args += ["--profile", name, "--budget-mib", budget]
    if values["create"] is True:
        args += ["--create-profile"]
    if mode == "gguf":
        target = arena_converter.selected_target(data, src, absolute(values["target"], "destination"))
        return args + ["--source", str(src), "--source-sha", digest, "--target", str(target)]
    return args + ["--brain", str(src), "--brain-sha", digest]


def handoff_values(args, state, mode):
    """Prepare a separate route from a verified publication, never a UI path."""
    core.require(mode in ("c17", "hybrid"), "Select C17 or Hybrid explicitly")
    arena_service.require_route(mode)
    def arg(flag):
        return args[args.index(flag)+1]
    core.require(arg("--product-mode") == "gguf" and state.get("mode") == "gguf"
                 and state.get("source_sha256") == arg("--source-sha")
                 and state.get("profile") == arg("--profile")
                 and state.get("budget_mib") == int(arg("--budget-mib")),
                 "Foreign conversion session")
    receipt = state.get("handoff")
    core.require(type(receipt) is dict and set(receipt) ==
                 {"brain_sha256","source_sha256","plan_id","profile_digest"}
                 and all(core.sha(v) for v in receipt.values())
                 and receipt["source_sha256"] == arg("--source-sha")
                 and receipt["profile_digest"] == state["second_brain"]["profile"]["revision"],
                 "No current verified Brain publication; convert or recover first")
    label = next(k for k,v in MODES.items() if v == (mode,None))
    # Path is the original parent's locked destination, not received over HTTP.
    # No creation consent is carried across namespaces, and no new process
    # starts until the user explicitly selects Start Arena.
    return dict(mode=label, workspace=arg("--data"), input=arg("--target"),
                digest=receipt["brain_sha256"], target="", profile=arg("--profile"),
                budget=arg("--budget-mib"), create=False)


class Session:
    """One child; closing the private pipe requests cooperative shutdown.

    A running conversion/request is not forcibly terminated. The UI remains
    in stopping state until the existing service and workspace have closed.
    """
    def __init__(self, args):
        env = {k:v for k,v in os.environ.items() if not k.upper().startswith("PYTHON")}
        env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
        self.args = tuple(args)
        self.ready_port = None
        self.mode = args[args.index("--product-mode")+1]
        self.engine = args[args.index("--engine")+1] if self.mode == "symbolic" else None
        digest_flag = "--source-sha" if self.mode == "gguf" else "--brain-sha"
        if self.mode == "fcr015":
            import arena_fcr
            self.digest = arena_fcr.verify()
        else:
            self.digest = None if self.engine else args[args.index(digest_flag)+1]
        options = dict(cwd=APP.parent, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, errors="replace", shell=False)
        self.control = None
        if os.name == "nt" and self.mode != "symbolic":
            import win_supervision
            self.control = win_supervision.Parent()
            try:
                self.proc = self.control.spawn(args, **options)
            except BaseException:
                self.control.close()
                raise
        else:
            self.proc = subprocess.Popen(args, stdin=subprocess.PIPE, **options)
        self.events = queue.Queue(maxsize=32)
        self.stopping = False
        self.startup_phases = []
        self.startup_frames = []
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        for line in iter(lambda: self.proc.stdout.readline(65536), ""):
            m = READY.fullmatch(line)
            event = None
            if m and 0 < int(m[2]) < 65536:
                try:
                    if self.engine:
                        launch.ready(int(m[2]), self.engine)
                    else:
                        launch.converter_ready(int(m[2]), self.mode, self.digest)
                    if self.proc.poll() is None:
                        self.ready_port = int(m[2])
                        event = ("ready", m[1])
                except (OSError,ValueError,RuntimeError,KeyError,http.client.HTTPException):
                    event = ("hold", "HOLD: parent readiness verification refused")
            elif re.fullmatch(r"BCE PHASE (verify_sources|import_converter|open_profile|create_adapter|bind_http|authenticate_http|ready)\s*", line):
                self.startup_phases.append(line.strip().split()[-1])
            elif len(self.startup_frames) < 40:
                frame = re.match(r'\s*File "([^"]+)", line (\d+) in ([A-Za-z0-9_<>.]+)', line)
                if frame:
                    self.startup_frames.append({"file": Path(frame[1]).name, "line": int(frame[2]), "function": frame[3]})
            if line.startswith("BCE HOLD:"):
                event = ("hold", line.strip()[:500])
            if event:
                try:
                    self.events.put_nowait(event)
                except queue.Full:
                    pass

    def prepare_brain(self, mode):
        core.require(self.mode == "gguf" and self.ready_port is not None
                     and not self.stopping and self.proc.poll() is None,
                     "No active verified GGUF session")
        state = launch.converter_ready(self.ready_port, self.mode, self.digest)
        core.require(self.proc.poll() is None and not self.stopping, "Conversion session stopped")
        return handoff_values(self.args, state, mode)

    def stop(self):
        if not self.stopping:
            self.stopping = True
            try:
                if self.control is not None:
                    self.control.stop()
                else:
                    self.proc.stdin.close()
            except OSError:
                pass

    def finish(self):
        if self.proc.poll() is None:
            raise RuntimeError("Arena is still running")
        self.stop()
        if self.control is not None:
            self.control.close()
        self.reader.join(timeout=1)
        if not self.reader.is_alive():
            self.proc.stdout.close()
        return self.proc.returncode


def run(workspace=None, *, probe=False, auto_start=False):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    if launch.packaged_core.is_file():
        arena_converter.installed_scope()
        core.require(workspace is not None, "installed Center requires verified workspace")
        if (APP/"alpha/diagnostic.py").is_file():
            core.require(("symbolic","native") in MODES.values(), "AR09 Native unavailable; installed Center held")
    win = tk.Tk()
    win.title("BCE Studio | Local Dashboard")
    win.geometry("860x610")
    win.minsize(740, 540)
    panel = ttk.Frame(win, padding=20)
    panel.pack(fill="both", expand=True)
    panel.columnconfigure(1, weight=1)
    ttk.Label(panel, text="BCE Arena", font=("Segoe UI", 19, "bold")).grid(
        row=0, column=0, columnspan=3, sticky="w")
    ttk.Label(panel, text="Local experimental · HOLD_REFERENCE · Rust native: " + ("admitted" if ("symbolic", "native") in MODES.values() else "unavailable")).grid(
        row=1, column=0, columnspan=3, sticky="w", pady=(0, 12))
    values = {k: tk.StringVar(value=v) for k,v in {
        "mode":next(iter(MODES)), "workspace":str(workspace or ""),"input":"", "digest":"",
        "profile":"alpha", "budget":"4", "target":""}.items()}
    values["create"] = tk.BooleanVar(value=False)
    widgets = {}
    labels = {}

    def browse(key):
        if key == "workspace":
            selected = filedialog.askdirectory(parent=win, mustexist=True)
        elif key == "target":
            # A save dialog only selects a pathname; actual publication is
            # exclusively the reviewed GGUF route, never this window.
            selected = filedialog.asksaveasfilename(parent=win, defaultextension=".bcebrain",
                                                   filetypes=[("Brain","*.bcebrain")])
        else:
            suffix = "*.gguf" if MODES[values["mode"].get()][0] == "gguf" else "*.bcebrain"
            selected = filedialog.askopenfilename(parent=win, filetypes=[("Selected input",suffix)])
        if selected:
            values[key].set(selected)
            if key == "input":
                values["digest"].set("")
                if MODES[values["mode"].get()][0] == "gguf":
                    try:
                        values["target"].set(suggested_target(selected, values["workspace"].get()))
                    except (OSError,ValueError,RuntimeError):
                        values["target"].set("")
                recommend_profile()


    for row,(key,label) in enumerate((("mode","Mode"),("workspace","Workspace"),
          ("input","Choose model / Brain"),("digest","External SHA-256 (optional for GGUF)"),("target","Brain destination"),
          ("profile","Profile"),("budget","Advanced: array budget (MiB)"),("create","New profile")),2):
        labels[key] = ttk.Label(panel,text=label)
        labels[key].grid(row=row,column=0,sticky="w",pady=4,padx=(0,12))
        if key == "mode":
            field = ttk.Combobox(panel,textvariable=values[key],values=list(MODES),state="readonly")
        elif key == "create":
            field = ttk.Checkbutton(panel, text="Create explicitly (never overwrite)",variable=values[key])
        else:
            field = ttk.Entry(panel,textvariable=values[key])
        field.grid(row=row,column=1,sticky="ew",pady=4)
        widgets[key] = [field]
        if key in ("workspace","input","target"):
            btn = ttk.Button(panel,text="Browse…",command=lambda k=key:browse(k))
            btn.grid(row=row,column=2,padx=(8,0))
            widgets[key].append(btn)
    status = tk.StringVar(value="Choose Convert GGUF or Chat with a verified Brain. Rust is the symbolic route.")
    progress = ttk.Progressbar(panel, mode="determinate", maximum=100)
    progress.grid(row=12,column=0,columnspan=3,sticky="ew",pady=4)
    progress.grid_remove()
    ttk.Label(panel,textvariable=status,wraplength=680,justify="left").grid(
        row=11,column=0,columnspan=3,sticky="w",pady=(12,6))
    actions = ttk.Frame(panel)
    actions.grid(row=10,column=0,columnspan=3,sticky="w",pady=6)
    active = None
    url = None
    close_after = False
    started = 0.0
    hold = ""
    pending = None
    handoff_busy = False
    handoff_events = queue.Queue()
    hash_events = queue.Queue()
    hashing = False

    def recommend_profile():
        mode,_ = MODES[values["mode"].get()]
        if mode not in arena_converter.MODES:
            return
        try:
            budget, new = profile_suggestion(values["workspace"].get(), mode, values["profile"].get())
            values["budget"].set(budget)
            values["create"].set(False)
            status.set("New profile: tick Create to consent." if new else
                       "Existing owned profile suggested; original admission will verify.")
            return new
        except (OSError,ValueError,RuntimeError,KeyError):
            status.set("Choose a valid workspace/profile. Existing data will not be overwritten.")


    def controls():
        mode,_ = MODES[values["mode"].get()]
        enabled = {"mode"} | ({"workspace"} if workspace is None else set())
        if mode == "fcr015":
            enabled.add("create")
        elif mode != "symbolic":
            enabled |= {"input","digest","profile","budget","create"}
        if mode == "gguf":
            enabled.add("target")
        for key, items in widgets.items():
            for item in items:
                item.configure(state=("readonly" if key=="mode" else "normal")
                               if key in enabled and active is None and not hashing else "disabled")
        start.configure(state="normal" if active is None and not hashing else "disabled")
        suggest.configure(state="normal" if active is None and not hashing else "disabled")
        stop.configure(state="normal" if active is not None and not active.stopping else "disabled")
        browser.configure(state="normal" if url and active is not None and not active.stopping else "disabled")
        for button in (prepare_c17, prepare_hybrid):
            button.configure(state="normal" if url and active is not None and active.mode == "gguf"
                             and not active.stopping and not handoff_busy else "disabled")

    def change_mode(*_):
        # A digest is specific to its selected input; do not silently reuse
        # a previous mode's input, destination or explicit create consent.
        for key in ("input","digest","target"):
            values[key].set("")
        values["create"].set(False)
        controls()

    def open_browser():
        if url and active and active.proc.poll() is None and not active.stopping:
            try:
                if not webbrowser.open(url):
                    status.set("Open verified URL manually: "+url)
            except Exception:
                status.set("Open verified URL manually: "+url)

    def start_config(config):
        nonlocal active, url, started, hold
        try:
            args = command_for(config)
            active = Session(args)
            url, hold, started = None, "", time.monotonic()
            status.set("Starting; waiting for authenticated service readiness…")
        except (OSError,ValueError,RuntimeError) as exc:
            status.set("HOLD: "+str(exc))
        controls()

    def launch_selected():
        nonlocal hashing
        if active is not None or hashing:
            return
        config = {k:v.get() for k,v in values.items()}
        mode,_ = MODES[config["mode"]]
        if mode != "gguf":
            start_config(config)
            return
        # The local digest is an identity only. C20 rehashes and its exact
        # catalog, plan and explicit rights attestation remain authoritative.
        hashing = True
        status.set("Checking bounded GGUF header (not decoder admission or rights)…")
        progress["value"] = 0
        progress.grid()
        controls()
        def worker():
            try:
                def report(done,total):
                    # At most 101 progress events, including large models.
                    pct = done*100//total
                    if pct != getattr(report,"last",-1):
                        report.last = pct
                        hash_events.put(("progress",pct))
                config["digest"] = preflight_identity(config["input"], config["digest"].strip(), report,
                                                     lambda p: hash_events.put(("preview",p)))
                hash_events.put(("finished",config))
            except (OSError,ValueError,RuntimeError) as exc:
                hash_events.put(("error",str(exc)))
        threading.Thread(target=worker,daemon=True).start()

    def stop_selected():
        if active:
            active.stop()
            status.set("Stopping safely; waiting for current request and workspace closure…")
            controls()

    def prepare_selected(mode):
        nonlocal handoff_busy
        if active is None or active.stopping or handoff_busy:
            return
        selected = active
        handoff_busy = True
        status.set("Checking verified Brain publication…")
        controls()

        def read_publication():
            try:
                config = selected.prepare_brain(mode)
            except (OSError,ValueError,TypeError,KeyError,RuntimeError,http.client.HTTPException):
                config = None
            handoff_events.put((selected, config))
        # A conversion may still be busy; do not block Tk on the HTTP read.
        threading.Thread(target=read_publication, daemon=True).start()

    def tick():
        nonlocal active, url, hold, pending, handoff_busy, hashing
        while True:
            try:
                kind, value = hash_events.get_nowait()
            except queue.Empty:
                break
            if kind == "preview":
                status.set(f"Header only · {value['architecture']} · {value['tensor_count']} tensors · decoder not validated")
            elif kind == "progress":
                progress["value"] = value
                status.set(f"Hashing GGUF · {value}% · identity only")
            else:
                hashing = False
                progress.grid_remove()
                if kind == "finished":
                    start_config(value)
                else:
                    status.set("HOLD: "+value)
                controls()
        while True:
            try:
                selected, config = handoff_events.get_nowait()
            except queue.Empty:
                break
            if selected is not active:
                continue  # never accept a result from a previous child
            handoff_busy = False
            if not active.stopping and active.proc.poll() is None:
                if config is None:
                    status.set("HOLD: no current verified Brain publication. Finish conversion or recover first.")
                else:
                    pending = config
                    active.stop()
                    status.set("Verified Brain selected; waiting for safe converter shutdown…")
            controls()
        if active:
            while True:
                try:
                    event, value = active.events.get_nowait()
                except queue.Empty:
                    break
                if event == "hold":
                    hold = value
                    if value == "HOLD: parent readiness verification refused":
                        active.stop()
                        controls()
                elif event == "ready" and not active.stopping and not url and active.proc.poll() is None:
                    url = value
                    values["create"].set(False)
                    status.set("Ready: "+url)
                    controls()
                    open_browser()
            if active.proc.poll() is not None:
                code = active.finish()
                active, url = None, None
                handoff_busy = False
                status.set(hold or ("Stopped safely." if code == 0 else f"HOLD: Arena exited ({code}); no retry."))
                if pending is not None:
                    if code == 0 and not hold and not close_after:
                        values["mode"].set(pending["mode"])  # change_mode clears prior selection first
                        for key, value in pending.items():
                            if key != "mode":
                                values[key].set(value)
                        new = recommend_profile()
                        status.set("Verified Brain selected. Confirm profile and start Chat; no GGUF required.")
                        if new is not None and messagebox.askyesno(
                                "Open verified Brain",
                                ("Create a new separate Chat profile and open the verified Brain?"
                                 if new else "Open the verified Brain in the existing Chat profile?"),
                                parent=win):
                            values["create"].set(new)
                            win.after(0, launch_selected)

                    pending = None
                controls()
                if close_after:
                    win.destroy()
                    return
            elif not url and not active.stopping and time.monotonic()-started > 120:
                active.stop()
                hold = "HOLD: readiness timeout; no retry."
                status.set(hold+" Waiting for safe shutdown.")
                controls()
        if active and not url and not active.stopping and not hold:
            phase = active.startup_phases[-1] if active.startup_phases else "starting process"
            status.set(f"Starting Arena · {phase} · {int(time.monotonic()-started)} s (waiting for verified readiness)")
        win.after(150,tick)

    def close():
        nonlocal close_after
        if hashing:
            status.set("Header check or hash in progress; wait for safe completion.")
        elif active is None:
            win.destroy()
        elif messagebox.askyesno("Stop Arena","Stop Arena and wait for its current operation?",parent=win):
            close_after = True
            stop_selected()

    suggest = ttk.Button(panel,text="Suggest profile",command=recommend_profile)
    suggest.grid(row=7,column=2,padx=(8,0))
    start = ttk.Button(actions,text="Open selected task",command=launch_selected)
    start.pack(side="left",padx=(0,8))
    browser = ttk.Button(actions,text="Open Browser",command=open_browser)
    browser.pack(side="left",padx=(0,8))
    stop = ttk.Button(actions,text="Stop",command=stop_selected)
    stop.pack(side="left",padx=(0,8))
    prepare_c17 = ttk.Button(actions,text="Use Brain · C17",command=lambda:prepare_selected("c17"))
    prepare_c17.pack(side="left",padx=(0,8))
    prepare_hybrid = ttk.Button(actions,text="Use Brain · Hybrid",command=lambda:prepare_selected("hybrid"))
    prepare_hybrid.pack(side="left")
    values["mode"].trace_add("write",change_mode)
    win.protocol("WM_DELETE_WINDOW",close)
    controls()
    if probe:
        try:
            win.update_idletasks()
            win.update()
            core.require(win.winfo_ismapped(), "Start Center not mapped")
            print("BCE START CENTER READY", flush=True)
            return
        finally:
            win.destroy()
    win.after(150,tick)
    win.update_idletasks()
    win.update()
    core.require(win.winfo_ismapped(), "Start Center not mapped")
    print("BCE START CENTER READY", flush=True)
    if auto_start:
        # Explicit launch from the guided entry; never silently choose Reference.
        native = next((name for name, mode in MODES.items() if mode == ("symbolic", "native")), None)
        if native is not None:
            values["mode"].set(native)
            win.after(100, launch_selected)
        else:
            status.set("Native unavailable; select an available route explicitly.")
    win.mainloop()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--auto-start", action="store_true")
    parser.add_argument("--preview-header", type=Path)
    args = parser.parse_args()
    if args.preview_header is not None:
        if args.workspace is not None or args.probe or args.auto_start:
            parser.error("header preview is an isolated read-only request")
        try:
            print(json.dumps(arena_converter.header_preview(args.preview_header), separators=(",",":")))
        except (OSError, ValueError, RuntimeError):
            sys.exit(2)
    else:
        run(args.workspace, probe=args.probe, auto_start=args.auto_start)
