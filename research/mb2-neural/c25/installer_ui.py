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
