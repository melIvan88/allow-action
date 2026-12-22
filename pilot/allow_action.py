"""Opt-in Claude desktop pilot and an offline queue demonstration."""
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import json
import os
import sys
import time
from policy import Gate, Mode, Session, run_example

def write_event(folder, session_id, mode, event, card):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.is_symlink() or folder.stat().st_uid != os.getuid() or folder.stat().st_mode & 0o077:
        raise PermissionError("Private log folder required.")
    device = folder / "device"
    if not device.exists():
        with device.open("x", encoding="utf-8") as f:
            f.write(uuid4().hex)
    entry = dict(time=datetime.now(timezone.utc).isoformat(), device=device.read_text().strip(),
                 session=session_id, policy=mode.value, event=event)
    if card:
        entry.update(window=card.title, pid=card.pid, prompt=card.prompt,
                     buttons=card.buttons, target="Allow once")
    fd = os.open(folder / "events.jsonl", os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())

def main():
    import tkinter as tk
    from tkinter import ttk
    root = tk.Tk()
    root.title("Allow Action")
    root.resizable(False, False)
    panel = ttk.Frame(root, padding=22)
    panel.grid()
    session = Session()
    mode = tk.StringVar(value=Mode.ASK.value)
    title = tk.StringVar()
    confirmed = tk.BooleanVar(value=False)
    continuous = tk.BooleanVar(value=False)
    status = tk.StringVar(value="Paused. No app access.")
    logs = Path.home() / ".allow-action-pilot"
    runtime = {"countdown": None, "id": None, "gate": None, "adapter": None}
    def log(event, card=None):
        write_event(logs, runtime["id"], session.mode, event, card)
    def pause(message="Paused. Start a new session to continue."):
        session.pause()
        if runtime["countdown"] is not None:
            root.after_cancel(runtime["countdown"])
        runtime["countdown"] = None
        if runtime["id"]:
            try:
                log("paused")
            except Exception:
                message = "Paused. Check local audit storage."
        runtime["id"] = None
        runtime["gate"] = runtime["adapter"] = None
        status.set(message)
    def close():
        pause()
        root.destroy()
    def run_tick():
        if session.armed:
            try:
                event = runtime["gate"].tick(runtime["adapter"])
                if not session.armed:
                    pause("Stopped. Check the session limit or audit log.")
                else:
                    if session.limit is None:
                        status.set(f"{event}    |    {session.used} requests    |    Continuous")
                    else:
                        left = max(0, int(session.deadline - time.monotonic()))
                        status.set(f"{event}    |    {session.used}/{session.limit} requests    |    {left}s left")
            except Exception:
                pause("Paused. Native check or logging failed. No retry.")
        root.after(700, run_tick)
    def bind():
        runtime["countdown"] = None
        try:
            from mac_adapter import NativeSheet, BoundWindow
            raw = NativeSheet()
            state, handle = raw.inspect()
            if state != "clear" or handle[1] != title.get():
                return pause("Not armed. Check the title, signature, permissions and open sheets.")
            pid, window_title, win = handle
            session.start(window_title, pid, Mode(mode.get()), 900, 10, confirmed.get(), continuous=continuous.get())
            runtime["id"] = uuid4().hex
            runtime["adapter"] = BoundWindow(raw, pid, window_title, win)
            runtime["gate"] = Gate(session, log)
            log("started continuous" if continuous.get() else "started limited")
            status.set("Bound to one window. Only exact native sheets are eligible.")
        except Exception:
            pause("Not armed. Check the Mac requirements and log folder.")
    def prepare():
        pause()
        if mode.get() != Mode.AUTO.value or not confirmed.get() or not title.get():
            status.set("Choose Unattended and confirm a dedicated window first.")
            return
        status.set("Switch to your reviewed Claude window now. Binding in 6 seconds.")
        runtime["countdown"] = root.after(6000, bind)
    def changed(*args):
        if session.armed or runtime["countdown"] is not None:
            pause("Settings changed. Session stopped.")
        summary()
    def summary():
        for item in table.get_children():
            table.delete(item)
        for key, (task, outcome) in run_example(Mode(mode.get())).items():
            table.insert("", "end", values=(key, task, outcome))
    def row(widget, pos, gap=4):
        widget.grid(row=pos, column=0, sticky="ew", pady=gap)
    row(ttk.Label(panel, text="Allow Action", font=("Helvetica", 22, "bold")), 0)
    row(ttk.Label(panel, text="Claude Desktop   /   Open a new Chrome tab only"), 1)
    choices = ttk.Frame(panel)
    row(choices, 2, 9)
    for i, item in enumerate(Mode):
        ttk.Radiobutton(choices, text=item.value, value=item.value, variable=mode).grid(row=0, column=i, padx=7)
    row(ttk.Label(panel, text="Offline preview of six independent or dependent tasks"), 3)
    table = ttk.Treeview(panel, columns=("step", "work", "status"), show="headings", height=6)
    for name, label, width in (("step","ID",45),("work","Task",245),("status","Result",170)):
        table.heading(name, text=label, anchor="w")
        table.column(name, width=width, anchor="w")
    row(table, 4)
    row(ttk.Separator(panel), 5, 10)
    row(ttk.Label(panel, text="Mac pilot   /   Exact title of a dedicated Claude window"), 6)
    row(ttk.Entry(panel, textvariable=title), 7)
    row(ttk.Checkbutton(panel, text="I checked this isolated task. It contains no banking, money or sensitive work.",
                        variable=confirmed), 8)
    row(ttk.Checkbutton(panel, text="Continue until paused or closed (otherwise 15 minutes or 10 presses).",
                        variable=continuous), 9)
    controls = ttk.Frame(panel)
    row(controls, 10, 10)
    start = ttk.Button(controls, text="Start Mac pilot", command=prepare)
    start.pack(side="left", fill="x", expand=True)
    ttk.Button(controls, text="Pause", command=pause).pack(side="left", fill="x", expand=True)
    row(ttk.Label(panel, textvariable=status, wraplength=475), 11)
    if sys.platform != "darwin":
        start.state(["disabled"])
        status.set("Offline preview only. The desktop adapter requires macOS.")
    for field in (title, mode, confirmed, continuous):
        field.trace_add("write", changed)
    root.protocol("WM_DELETE_WINDOW", close)
    root.bind("<Escape>", lambda _: pause())
    summary()
    root.after(700, run_tick)
    root.mainloop()

if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        for name, (task, outcome) in run_example(Mode.AUTO).items():
            print(f"{name}  {task:26}  {outcome}")
    elif sys.argv[1:]:
        raise SystemExit("Usage: python3 allow_action.py [--demo]")
    else:
        main()
