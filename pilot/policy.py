"""Closed, local policy. Only exact unbundled new-tab requests are eligible."""
from dataclasses import dataclass
from enum import Enum
import re
import time
import unicodedata

PROMPT = "Claude wants to open a new tab in Chrome on your computer"
BUTTONS = ("Allow once", "Decline")
APP_ID = "com.anthropic.claudefordesktop"
APP_PATH = "/Applications/Claude.app"
FINANCE = re.compile(
    r"bank|money|billing|payment|price|pricing|cost|wallet|credit|checkout|cash|"
    r"balance|currency|purchase|budget|invoice|transaction|financial|finance|"
    r"crypto|tax|refund|loan|trade|trading|card|debit|subscription|fund|stock|"
    r"transfer|fee|spend|quote|revenue|profit|salary|paypal|stripe|"
    r"银行|钱|付款|账|余额|支付|订阅|费|价|交易|额度|工资|币|税|收款|卡|贷款|财|转款|报价|元|澳元|美元|[$€£¥₹]",
    re.I,
)
SENSITIVE = re.compile(
    r"password|sign.?in|log.?in|oauth|verification|credential|secret|"
    r"permission|delete|trash|upload|send|screenshot|share|control|"
    r"登录|密码|验证|授权|删除|上传|发送|截屏|截图|共享|控制", re.I
)

class Mode(str, Enum):
    ASK = "Ask me"
    AUTO = "Unattended"
    NEVER = "Never"

def acceptable_title(value):
    if not isinstance(value, str) or value != value.strip() or not 4 <= len(value) <= 120:
        return False
    if value.casefold() in ("claude", "new chat", "claude desktop", "untitled", "chat"):
        return False
    if any(unicodedata.category(ch).startswith("C") for ch in value):
        return False
    text = unicodedata.normalize("NFKC", value)
    return not (FINANCE.search(text) or SENSITIVE.search(text))

@dataclass(frozen=True)
class Snapshot:
    pid: int
    title: str
    prompt: str
    buttons: tuple
    kind: str
    trusted: bool
    modal: bool
    source: str

@dataclass
class Session:
    mode: Mode = Mode.ASK
    title: str = ""
    pid: int = 0
    deadline: float = 0
    armed: bool = False
    limit: int | None = 0
    used: int = 0

    def pause(self):
        self.armed = False

    def start(self, title, pid, mode, seconds, budget, confirmed, *, continuous=False):
        self.pause()
        if not confirmed or not acceptable_title(title) or pid < 1:
            raise ValueError("Use a dedicated, reviewed, non-financial window.")
        if not isinstance(mode, Mode) or not 1 <= seconds <= 3600 or not 1 <= budget <= 50:
            raise ValueError("Invalid mode, duration or action budget.")
        self.title, self.pid, self.mode = title, pid, mode
        if type(continuous) is not bool:
            raise ValueError("Continuous mode must be an explicit choice.")
        self.deadline = float("inf") if continuous else time.monotonic() + seconds
        self.used, self.limit, self.armed = 0, (None if continuous else budget), True

    def decide(self, card):
        if not self.armed:
            return "paused"
        if time.monotonic() >= self.deadline or (self.limit is not None and self.used >= self.limit):
            self.pause()
            return "expired"
        if card is None:
            return "idle"
        if not isinstance(card, Snapshot):
            return "hold"
        if (not card.trusted or not card.modal or card.source != APP_ID or
                self.pid != card.pid or self.title != card.title or not acceptable_title(card.title)):
            return "hold"
        if card.kind != "new-tab" or card.prompt != PROMPT or card.buttons != BUTTONS:
            return "hold"
        if self.mode is Mode.NEVER:
            return "blocked"
        if self.mode is not Mode.AUTO:
            return "ask"
        return "eligible"

class Gate:
    """The adapter must re-read the same native objects before pressing."""
    def __init__(self, session, log):
        self.session, self.log = session, log
        self.latch = False
        self.last = None

    def tick(self, adapter):
        s = self.session
        if not s.armed:
            return "paused"
        try:
            card, handle = adapter.inspect()
            if card == "scope lost":
                s.pause()
                self.log("scope lost", None)
                return "paused"
            decision = s.decide(card)
            if decision == "idle":
                # Only clear after the verified window has no modal.
                self.latch = False
            if decision != "eligible":
                if decision != self.last:
                    self.log(decision, None)
                self.last = decision
                return decision
            if self.latch:
                return "awaiting dismissal"
            self.latch = True
            if handle is None:
                self.log("missing target", None)
                return "hold"
            self.log("intent", card)
            fresh, target = adapter.inspect()
            if (fresh != card or not adapter.same(handle, target) or
                    s.decide(fresh) != "eligible"):
                self.log("changed", None)
                return "hold"
            s.used += 1
            result = adapter.press_once(target)
            if result is not True:
                s.pause()
                self.log("unconfirmed", card)
                return "paused"
            self.log("press submitted", card)
            self.last = "press submitted"
            return self.last
        except Exception:
            s.pause()
            raise

def run_example(mode):
    """Deterministic queue simulation, with no application or network access."""
    s = Session()
    s.start("Public garden notes", 10, mode, 60, 5, True)
    jobs = [
        ("A", "Check a balance", "financial", ()),
        ("B", "Wait for A", "dependent", ("A",)),
        ("C", "Request a new tab", "new-tab", ()),
        ("D", "Classify a local sample", "local", ()),
        ("E", "Check costs", "financial", ()),
        ("F", "Unknown prompt", "unknown", ()),
    ]
    results = {}
    for key, label, kind, deps in jobs:
        if any(results[d][1] != "done" for d in deps):
            outcome = "waiting"
        elif kind == "financial":
            outcome = "excluded"
        elif kind == "local":
            outcome = "done" if sorted(["pear", "apple"]) == ["apple", "pear"] else "failed"
        else:
            card = Snapshot(10, s.title, PROMPT, BUTTONS, kind, True, True, APP_ID)
            if card == "scope lost":
                s.pause()
                self.log("scope lost", None)
                return "paused"
            decision = s.decide(card)
            outcome = "would allow once" if decision == "eligible" else decision
        results[key] = (label, outcome)
    return results
