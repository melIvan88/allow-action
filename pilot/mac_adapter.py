"""Mac pilot. Disabled unless a signed foreground app exposes a native sheet."""
import os
import subprocess
from policy import APP_ID, APP_PATH, BUTTONS, PROMPT, Snapshot

class NativeSheet:
    def __init__(self):
        from AppKit import NSWorkspace
        import ApplicationServices as ax
        from CoreFoundation import CFEqual
        self.ax, self.workspace, self.equal = ax, NSWorkspace.sharedWorkspace(), CFEqual
        self.verified = None

    def get(self, obj, key):
        err, value = self.ax.AXUIElementCopyAttributeValue(obj, key, None)
        if err != 0:
            raise RuntimeError("Required accessibility field unavailable.")
        return value

    def inspect(self):
        app = self.workspace.frontmostApplication()
        if not app or app.bundleIdentifier() != APP_ID:
            return "inactive", None
        pid = int(app.processIdentifier())
        path = str(app.bundleURL().path())
        if (path != APP_PATH or os.path.realpath(path) != APP_PATH or
                not self.ax.AXIsProcessTrusted()):
            return "untrusted", None
        token = (pid, str(app.launchDate()))
        if self.verified != token:
            req = ('anchor apple generic and identifier "' + APP_ID +
                   '" and certificate leaf[subject.O] = "Anthropic PBC"')
            check = subprocess.run(
                ["/usr/bin/codesign", "--verify", "--strict", "-R", req, APP_PATH],
                capture_output=True, timeout=8, check=False,
            )
            if check.returncode != 0:
                raise RuntimeError("App signature did not match the pilot.")
            self.verified = token
        a = self.ax.AXUIElementCreateApplication(pid)
        win = self.get(a, "AXMainWindow")
        title = str(self.get(win, "AXTitle"))
        # A web document or chat message cannot supply the button.
        if self.get(win, "AXRole") != "AXWindow":
            return "unknown", None
        sheets = [c for c in self.get(win, "AXChildren") if self.get(c, "AXRole") == "AXSheet"]
        if not sheets:
            return "clear", (pid, title, win)
        if len(sheets) != 1:
            return "ambiguous", None
        sheet = sheets[0]
        if not self.get(sheet, "AXModal") or not self.equal(self.get(sheet, "AXParent"), win):
            return "unknown", None
        if not any(self.equal(self.get(a, "AXFocusedWindow"), x) for x in (win, sheet)):
            return "unfocused", None
        children = self.get(sheet, "AXChildren")
        if len(children) != 3:
            return "unsupported", None
        labels, controls = [], {}
        for child in children:
            if not self.equal(self.get(child, "AXParent"), sheet):
                return "unknown", None
            role = self.get(child, "AXRole")
            if role == "AXStaticText":
                labels.append(str(self.get(child, "AXValue")))
            elif role == "AXButton" and self.get(child, "AXEnabled"):
                controls[str(self.get(child, "AXTitle"))] = child
            else:
                return "unsupported", None
        if labels != [PROMPT] or tuple(sorted(controls)) != BUTTONS:
            return "unsupported", None
        card = Snapshot(pid, title, PROMPT, BUTTONS, "new-tab", True, True, APP_ID)
        return card, (win, sheet, controls["Allow once"])

    def same(self, old, new):
        return (new is not None and len(new) == 3 and
                all(self.equal(x, y) for x, y in zip(old, new)))

    def press_once(self, handle):
        return self.ax.AXUIElementPerformAction(handle[2], "AXPress") == 0

class BoundWindow:
    def __init__(self, reader, pid, title, win):
        self.reader, self.pid, self.title, self.win = reader, pid, title, win

    def inspect(self):
        card, handle = self.reader.inspect()
        if card == "clear":
            if (handle[:2] == (self.pid, self.title) and self.reader.equal(handle[2], self.win)):
                return None, None
            return "scope lost", None
        if isinstance(card, Snapshot) and (card.pid != self.pid or card.title != self.title or
                                           not self.reader.equal(handle[0], self.win)):
            return "scope lost", None
        return card, handle

    def same(self, old, new):
        return self.reader.same(old, new)

    def press_once(self, handle):
        return self.reader.press_once(handle)
