"""Arena installer window, using the same dispatcher as the CLI and shortcut.

No engine/installation work on import. The legacy C25 desktop package remains
separate. A trusted manifest digest must be supplied by the operator.
"""
import os
from pathlib import Path
import queue
import threading

import install_core as core
import installer_cli as cli


def command_for(action, values, root):
    """Build the exact CLI request; never derive trust from local metadata."""
    core.require(action in ("setup", "recover", "verify", "probe", "start", "center",
                            "shortcut", "unshortcut", "uninstall"), "unknown action")
    v = {k: str(x).strip() for k, x in values.items()}
    core.require(core.sha(v["digest"]), "Enter the externally approved SHA-256 digest")
    core.version(v["version"])
    core.require(v["workspace"] and Path(v["workspace"]).is_absolute(),
                 "Choose an absolute workspace directory")
    args = [action, "--root", str(root), "--workspace", v["workspace"],
            "--version", v["version"], "--digest", v["digest"]]
    if action in ("setup", "recover"):
        for key in ("source", "manifest"):
            core.require(v[key] and Path(v[key]).is_absolute(), "Choose " + key)
            args += ["--" + key, v[key]]
    if action in ("setup", "recover", "probe", "start", "center", "shortcut"):
        core.require(v["engine"] in ("native", "reference"), "Choose an explicit engine")
        for key in ("python-rel", "launcher-rel"):
            core.relpath(v[key])
            args += ["--" + key, v[key]]
        args += ["--engine", v["engine"]]
    if action in ("setup", "recover", "shortcut"):
        core.relpath(v["cli-rel"])
        args += ["--cli-rel", v["cli-rel"]]
    return args


def run(local, dispatcher=cli.main, *, probe=False):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    local = core.safe_dir(local)
    app_root = local / "BCE-Studio-Arena-Application"
    default_workspace = local / "BCE-Studio-Arena-Workspace"
    if probe:
        core.require(not any(local.iterdir()), "installer probe requires empty isolated local root")
    window = tk.Tk()
    window.title("BCE Studio Arena | Installer")
    window.geometry("860x570")
    window.minsize(720, 535)
    style = ttk.Style(window)
    style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
    style.configure("Status.TLabel", font=("Segoe UI", 10))
    frame = ttk.Frame(window, padding=18)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(1, weight=1)
    ttk.Label(frame, text="BCE Studio Arena", style="Title.TLabel").grid(
        row=0, column=0, columnspan=3, sticky="w")
    ttk.Label(frame, text="Application: " + str(app_root), wraplength=780).grid(
        row=1, column=0, columnspan=3, sticky="w", pady=(1, 13))
    defaults = {"source": "", "manifest": "", "digest": "", "version": "1.0.0",
                "workspace": str(default_workspace), "python-rel": "runtime/python.exe",
                "launcher-rel": "app/launch.py", "cli-rel": "installer/installer_cli.py",
                "engine": "native"}
    variables = {key: tk.StringVar(value=value) for key, value in defaults.items()}
    controls = []

    def choose(key):
        if key == "manifest":
            result = filedialog.askopenfilename(parent=window, title="Approved C25B manifest",
                                                filetypes=[("JSON manifest", "*.json"), ("All files", "*")])
        else:
            result = filedialog.askdirectory(parent=window, title="Select " + key)
        if result:
            variables[key].set(result)

    labels = (("source", "Prepared payload"), ("manifest", "C25B manifest"),
              ("digest", "Approved SHA-256"), ("version", "Version"),
              ("workspace", "Workspace"), ("python-rel", "Python (relative)"),
              ("launcher-rel", "Arena launcher (relative)"), ("cli-rel", "Installer CLI (relative)"),
              ("engine", "Engine"))
    for row, (key, label) in enumerate(labels, 2):
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=4, padx=(0, 10))
        if key == "engine":
            field = ttk.Combobox(frame, textvariable=variables[key], state="readonly",
                                 values=("native", "reference"))
        else:
            field = ttk.Entry(frame, textvariable=variables[key])
        field.grid(row=row, column=1, sticky="ew", pady=4)
        controls.append((field, "readonly" if key == "engine" else "normal"))
        if key in ("source", "manifest", "workspace"):
            browse = ttk.Button(frame, text="Browse", command=lambda k=key: choose(k))
            browse.grid(row=row, column=2, padx=(8, 0), pady=4)
            controls.append((browse, "normal"))

    actions = ttk.Frame(frame)
    actions.grid(row=11, column=0, columnspan=3, sticky="ew", pady=(15, 8))
    actions2 = ttk.Frame(frame)
    actions2.grid(row=12, column=0, columnspan=3, sticky="ew")
    status = tk.StringVar(value="Select an approved manifest and its independently supplied digest.")
    ttk.Label(frame, textvariable=status, style="Status.TLabel", wraplength=775,
              justify="left").grid(row=13, column=0, columnspan=3, sticky="w", pady=(17, 0))
    events = queue.Queue()
    stop = threading.Event()
    active = None
    ready = False
    close_after = False

    def change_controls(busy):
        for widget, state in controls:
            widget.configure(state="disabled" if busy else state)

    def launch(action):
        nonlocal active, ready
        if active is not None:
            return
        try:
            values = {k: var.get() for k, var in variables.items()}
            args = command_for(action, values, app_root)
            if action == "uninstall" and not messagebox.askyesno(
                    "Uninstall verified version",
                    "Remove only version " + values["version"] +
                    " and its owned shortcut? Workspace files are preserved.", parent=window):
                return
            workspace = Path(values["workspace"]).absolute()
            if action in ("setup", "recover") and workspace == default_workspace and not os.path.lexists(workspace):
                # The default Arena workspace is distinct from legacy Studio HOME.
                # Explicit Install/Recover is the only action that may create it.
                workspace.mkdir()
            elif not os.path.lexists(workspace):
                raise ValueError("Choose an existing workspace directory")
            core.safe_dir(workspace)
        except (ValueError, OSError) as exc:
            status.set(str(exc))
            return
        active, ready = action, False
        stop.clear()
        change_controls(True)
        stop_button.configure(state="disabled")
        status.set("Working: " + action)

        def work():
            try:
                result = dispatcher(args, report=lambda kind, msg: events.put((kind, msg)),
                                    stop=stop)
                if result != 0:
                    raise RuntimeError("Installer returned " + str(result))
                events.put(("done", action))
            except (Exception, SystemExit) as exc:
                events.put(("error", str(exc)))
        threading.Thread(target=work, daemon=False).start()

    def request_stop():
        if active == "start" and ready:
            stop_button.configure(state="disabled")
            status.set("Stopping local service…")
            stop.set()

    def close():
        nonlocal close_after
        if active is None:
            window.destroy()
        elif active == "start" and ready:
            if messagebox.askyesno("Stop service", "Stop the local service and close?",
                                   parent=window):
                close_after = True
                request_stop()
        else:
            status.set("Wait until the current operation finishes; no forced interruption.")

    def poll():
        nonlocal active, ready
        while True:
            try:
                kind, message = events.get_nowait()
            except queue.Empty:
                break
            if kind == "progress":
                status.set(message)
            elif kind == "ready":
                ready = True
                status.set("Service ready: " + message)
                stop_button.configure(state="normal")
            elif kind in ("done", "error"):
                active, ready = None, False
                change_controls(False)
                stop_button.configure(state="disabled")
                if kind == "error":
                    status.set("Not completed: " + message)
                    messagebox.showerror("Operation not completed", message, parent=window)
                else:
                    status.set({"setup": "Installed, verified and shortcut published.",
                                "recover": "Recovery completed; owned shortcut verified.",
                                "start": "Local service stopped.",
                                "center": "Start Center closed.",
                                "verify": "Installed payload verified.",
                                "probe": "Isolated startup verified.",
                                "uninstall": "Version removed; workspace preserved.",
                                "unshortcut": "Shortcut removal request completed.",
                                "shortcut": "Owned shortcut verified."}[message])
                if close_after:
                    window.destroy()
                    return
        window.after(100, poll)

    for parent, items in ((actions, (("Install", "setup"), ("Recover", "recover"),
                                     ("Verify", "verify"), ("Start", "start"), ("Converter", "center"))),
                          (actions2, (("Probe", "probe"), ("Create shortcut", "shortcut"),
                                      ("Remove shortcut", "unshortcut"), ("Uninstall", "uninstall")))):
        for label, action in items:
            button = ttk.Button(parent, text=label, command=lambda a=action: launch(a))
            button.pack(side="left", padx=(0, 7))
            controls.append((button, "normal"))
    stop_button = ttk.Button(actions, text="Stop", command=request_stop, state="disabled")
    stop_button.pack(side="left")
    if probe:
        try:
            window.update_idletasks()
            window.update()
            core.require(window.winfo_ismapped() and len(controls) >= 8,
                         "installer window not mapped")
            core.require(not os.path.lexists(app_root) and not os.path.lexists(default_workspace),
                         "probe must not create application or workspace")
            print("BCE ARENA INSTALLER UI READY", flush=True)
            return 0
        finally:
            window.destroy()
    window.protocol("WM_DELETE_WINDOW", close)
    window.after(100, poll)
    window.mainloop()
    return 0


def run_guided(dispatch, *, actions, initial=None, verify_archive=False, preferred=None):
    """Normal one-click UI. Dispatch is the existing guarded CLI, not a second installer."""
    import tempfile
    import time
    import json
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    win = tk.Tk()
    win.title("BCE Studio")
    win.geometry("680x520")
    win.minsize(620, 480)
    frame = ttk.Frame(win, padding=24)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="BCE Studio", font=("Segoe UI", 22, "bold")).pack(anchor="w")
    ttk.Label(frame, text="Local · Windows Native · Experimental").pack(anchor="w", pady=(0, 15))
    status = tk.StringVar(value="Select an operation. Existing user data is preserved." if preferred is None else preferred)
    ttk.Label(frame, textvariable=status, wraplength=540, justify="left").pack(anchor="w", fill="x")
    bar = ttk.Progressbar(frame, mode="indeterminate")
    bar.pack(fill="x", pady=12)
    timer = tk.StringVar(value="")
    ttk.Label(frame, textvariable=timer).pack(anchor="w")
    confirmed = tk.BooleanVar(value=not verify_archive)
    if verify_archive:
        ttk.Checkbutton(frame, variable=confirmed, text="I verified the downloaded archive against its published SHA-256").pack(anchor="w", pady=8)
    auto = tk.BooleanVar(value=True)
    if "setup" in actions:
        ttk.Checkbutton(frame, variable=auto, text="Open BCE Studio after successful installation").pack(anchor="w")
    events = queue.Queue()
    stop = threading.Event()
    active = None
    started = 0.0
    timed_out = False
    mapped = False
    buttons = {}
    log = None
    log_open_error = False
    final_exit = 0
    last_heartbeat = 0
    try:
        # Exclusive unique file in OS temp; never write into the application or workspace.
        log = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", prefix="BCE-lifecycle-", suffix=".jsonl", delete=False)
    except OSError:
        log_open_error = True

    def journal(event, action, detail=""):
        # Persist only known event kinds and action, never raw exception paths or user input.
        if log is not None:
            try:
                log.write(json.dumps({"utc_seconds": time.time(), "event": event, "action": action,
                                      "detail": detail}, ensure_ascii=True) + "\n")
                log.flush()
                os.fsync(log.fileno())
            except OSError:
                timer.set("Diagnostic journal unavailable")

    if log is not None:
        ttk.Label(frame, text="Diagnostic journal: " + log.name, wraplength=540).pack(anchor="w", pady=4)
    elif log_open_error:
        ttk.Label(frame, text="Diagnostic journal unavailable").pack(anchor="w")

    def controls():
        for button in buttons.values():
            button.configure(state="normal" if active is None else "disabled")
        cancel.configure(state="normal" if active in ("setup", "recover") and not stop.is_set() else "disabled")

    def start(action):
        nonlocal active, started, timed_out, mapped, last_heartbeat
        if active is not None:
            return
        if not confirmed.get():
            status.set("Verify the downloaded ZIP using the published checksum before continuing.")
            return
        if action == "uninstall" and not messagebox.askyesno("Uninstall", "Remove this verified version and owned shortcut? Your workspace is preserved.", parent=win):
            return
        active, started, timed_out, mapped = action, time.monotonic(), False, False
        last_heartbeat = 0
        stop.clear()
        controls()
        status.set("Starting " + labels[action] + "…")
        bar.configure(mode="indeterminate")
        bar.start(15)
        journal("begin", action)
        def work():
            try:
                code = dispatch(action, lambda kind, message: events.put((kind, message)), stop)
                if code != 0:
                    raise RuntimeError("Operation returned exit " + str(code))
                events.put(("done", ""))
            except (Exception, SystemExit) as exc:
                events.put(("error", str(exc)[:800]))
        threading.Thread(target=work, daemon=False).start()

    def cancel_request():
        if active in ("setup", "recover"):
            stop.set()
            journal("cancel_requested", active)
            status.set("Cancellation requested. Waiting for a safe staging boundary; activation already in progress may finish.")
            controls()

    def export_log():
        if log is None:
            return
        target = filedialog.asksaveasfilename(parent=win, defaultextension=".jsonl", filetypes=[("Diagnostic journal","*.jsonl")])
        if target:
            try:
                log.flush()
                with open(log.name, "rb") as src, open(target, "xb") as dst:
                    dst.write(src.read())
            except OSError as exc:
                messagebox.showerror("Export failed",str(exc),parent=win)

    def close():
        if active is None:
            if log is not None:
                log.close()
            win.destroy()
        else:
            status.set("Operation still owns its resources. Close the Start Center if open, or wait for a safe completion.")

    def poll():
        nonlocal active, timed_out, mapped, final_exit, last_heartbeat
        while True:
            try:
                kind, value = events.get_nowait()
            except queue.Empty:
                break
            if kind == "copy" and active in ("setup", "recover"):
                done,total = value
                if type(done) is int and type(total) is int and 0 <= done <= total:
                    bar.stop()
                    bar.configure(mode="determinate", maximum=max(1,total), value=done)
                    status.set(f"Copying payload · {done:,} / {total:,} bytes (verification follows)")
                    journal("copy", active, f"{done}/{total}")
            elif kind in ("progress", "ready", "mapped", "timeout"):
                if active is None:
                    continue
                status.set(value)
                if kind == "progress":
                    bar.configure(mode="indeterminate")
                    bar.start(15)
                allowed = {"Checking package identity","Verifying package and isolated service startup",
                           "Verifying source and staging payload","Verifying existing version",
                           "Verifying staged version and testing Native startup","Version activated and verified",
                           "Verifying installed payload","Opening verified Start Center"}
                journal(kind, active, value if value in allowed else "")  # no private paths/URLs
                if kind in ("mapped", "ready"):
                    mapped = True
                    bar.stop()
                if kind == "timeout":
                    timed_out = True
            elif kind in ("done", "error"):
                previous = active
                active = None
                bar.stop()
                journal(kind, previous)
                controls()
                final_exit = 1 if kind == "error" else 0
                if kind == "error":
                    status.set("Not completed: " + value + "\nUse Recover for the same verified package if needed.")
                    messagebox.showerror("BCE operation not completed", value, parent=win)
                else:
                    status.set({"setup":"Installed and verified; shortcut published.", "recover":"Recovery completed.",
                                "center":"Start Center closed.", "verify":"Installed payload verified.",
                                "uninstall":"Version removed; workspace preserved."}[previous])
                    if previous in ("setup", "recover") and auto.get() and not stop.is_set() and "center" in actions:
                        win.after(200, lambda: start("center"))
        if active is not None:
            elapsed = int(time.monotonic() - started)
            timer.set(f"Elapsed: {elapsed} s · " + ("Start Center open" if mapped else "Operation running; progress is phase-based"))
            if elapsed-last_heartbeat >= 15:
                journal("ui_heartbeat", active, str(elapsed))
                last_heartbeat = elapsed
            if not mapped and elapsed >= (120 if active == "center" else 450) and not timed_out:
                timed_out = True
                journal("timeout_warning", active)
                status.set("Taking longer than expected. No automatic retry or forced termination; waiting for a safe result.")
        win.after(100, poll)

    labels = {"setup":"Install", "center":"Open BCE Studio", "recover":"Recover", "verify":"Verify", "uninstall":"Uninstall"}
    row = ttk.Frame(frame)
    row.pack(fill="x", pady=(14, 4))
    for action in actions:
        button = ttk.Button(row, text=labels[action], command=lambda a=action: start(a))
        button.pack(side="left", padx=(0, 5))
        buttons[action] = button
    cancel = ttk.Button(frame, text="Cancel safely", command=cancel_request)
    cancel.pack(anchor="w")
    if log is not None:
        ttk.Button(frame, text="Export diagnostic journal", command=export_log).pack(anchor="w", pady=4)
    controls()
    win.protocol("WM_DELETE_WINDOW", close)
    win.after(100, poll)
    if initial is not None:
        win.after(100, lambda: start(initial))
    win.mainloop()
    return final_exit
