"""One local Arena entry point; explicit experimental installed scope, no fallback."""
import http.client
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


def command_for(values):
    """Accept an independently supplied digest; never derive trust from a file."""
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
    core.require(core.sha(digest), "Enter an independently trusted SHA-256")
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
    win.title("BCE Arena | Start Center")
    win.geometry("780x490")
    win.minsize(700, 470)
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

    for row,(key,label) in enumerate((("mode","Mode"),("workspace","Workspace"),
          ("input","Brain / GGUF"),("digest","Trusted SHA-256"),("target","Brain destination"),
          ("profile","Profile"),("budget","Budget (MiB)"),("create","New profile")),2):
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
    status = tk.StringVar(value="Select an existing separate workspace.")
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
                               if key in enabled and active is None else "disabled")
        start.configure(state="normal" if active is None else "disabled")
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

    def launch_selected():
        nonlocal active, url, started, hold
        if active is not None:
            return
        try:
            config = {k:v.get() for k,v in values.items()}
            args = command_for(config)
            active = Session(args)
            url, hold, started = None, "", time.monotonic()
            status.set("Starting; waiting for authenticated service readiness…")
        except (OSError,ValueError,RuntimeError) as exc:
            status.set("HOLD: "+str(exc))
        controls()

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
        nonlocal active, url, hold, pending, handoff_busy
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
                        status.set("Verified Brain selected. Choose an existing profile or explicitly create one, then Start Arena.")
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
        if active is None:
            win.destroy()
        elif messagebox.askyesno("Stop Arena","Stop Arena and wait for its current operation?",parent=win):
            close_after = True
            stop_selected()

    start = ttk.Button(actions,text="Start Arena",command=launch_selected)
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
    args = parser.parse_args()
    run(args.workspace, probe=args.probe, auto_start=args.auto_start)
