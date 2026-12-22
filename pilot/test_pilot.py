import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from policy import APP_ID, BUTTONS, PROMPT, Mode, Session, Snapshot, Gate, run_example
from allow_action import write_event
from mac_adapter import BoundWindow, NativeSheet

TITLE = "Garden planning notes"
REALISTIC = Snapshot(42, TITLE, PROMPT, BUTTONS, "new-tab", True, True, APP_ID)

class Stub:
    def __init__(self):
        self.card = REALISTIC
        self.handle = "native"
        self.calls = []
        self.success = True
    def inspect(self):
        return self.card, self.handle
    def same(self, a, b):
        return a == b
    def press_once(self, handle):
        self.calls.append(handle)
        return self.success

class PilotTests(unittest.TestCase):
    def setUp(self):
        self.s = Session()
        self.s.start(TITLE, 42, Mode.AUTO, 90, 3, True)
        self.events = []
        self.gate = Gate(self.s, lambda kind, card: self.events.append((kind, card)))
        self.stub = Stub()

    def test_off_by_default(self):
        self.assertEqual(Session().decide(REALISTIC), "paused")
        for m in [Mode.ASK, Mode.NEVER]:
            self.s.mode = m
            self.gate.tick(self.stub)
        self.assertEqual(self.stub.calls, [])

    def test_no_financial_window(self):
        for phrase in ["Bank transfer", "Check costs", "Invoices", "Checkout", "Billing", "余额核对",
                       "银行流水", "报价审批", "Change subscription", "ＷＡＬＬＥＴ", "更改额度", "查看账单",
                       "Claude", "New Chat", "Send message", "Delete account", "Site login", "密码验证",
                       "Garden\u200bnotes"]:
            with self.subTest(phrase=phrase), self.assertRaises(ValueError):
                self.s.start(phrase, 42, Mode.AUTO, 90, 3, True)
            self.assertFalse(self.s.armed)

    def test_explicit_confirmation(self):
        with self.assertRaises(ValueError):
            self.s.start(TITLE, 42, Mode.AUTO, 60, 5, False)
        self.assertFalse(self.s.armed)

    def test_other_actors_and_bundled_prompts(self):
        cases = [
            {"source": "browser"}, {"pid": 22}, {"title": "Another window"},
            {"trusted": False}, {"modal": False}, {"kind": "upload"},
            {"buttons": ("Always allow", "Decline")}, {"buttons": BUTTONS + ("Allow all",)},
            {"prompt": PROMPT + " and read page text"}, {"prompt": PROMPT + " at https://example.org"},
            {"prompt": "Allow once"}, {"prompt": "Check costs"}, {"prompt": "Approve login"},
            {"prompt": "Run a command"}, {"prompt": "Take a screenshot"}, {"prompt": "Send email"},
            {"prompt": "Grant account access"}, {"prompt": "Delete a file"},
        ]
        for update in cases:
            with self.subTest(update=update):
                self.stub.card = replace(REALISTIC, **update)
                self.assertEqual(self.gate.tick(self.stub), "hold")
        self.assertEqual(self.stub.calls, [])
        self.assertTrue(all(card is None for _,card in self.events))

    def test_no_repeat_after_switching(self):
        self.gate.tick(self.stub)
        self.stub.card = "inactive"
        self.gate.tick(self.stub)
        self.stub.card = REALISTIC
        self.gate.tick(self.stub)
        self.assertEqual(self.stub.calls, ["native"])
        self.stub.card = None
        self.gate.tick(self.stub)
        self.stub.card = REALISTIC
        self.gate.tick(self.stub)
        self.assertEqual(len(self.stub.calls), 2)

    def test_changed_card_or_handle(self):
        for fresh in [(REALISTIC, "another"), (replace(REALISTIC, prompt="Delete"), "native")]:
            gate = Gate(self.s, lambda *_: None)
            with patch.object(self.stub, "inspect", side_effect=[(REALISTIC, "native"), fresh]):
                self.assertEqual(gate.tick(self.stub), "hold")
        self.assertFalse(self.stub.calls)

    def test_no_retry_on_error(self):
        self.stub.success = False
        self.gate.tick(self.stub)
        self.gate.tick(self.stub)
        self.assertEqual(len(self.stub.calls), 1)
        self.assertFalse(self.s.armed)

    def test_missing_target(self):
        self.stub.handle = None
        self.assertEqual(self.gate.tick(self.stub), "hold")
        self.assertFalse(self.stub.calls)

    def test_pause_before_second_inspection(self):
        self.gate.log = lambda *_: self.s.pause()
        self.gate.tick(self.stub)
        self.assertFalse(self.stub.calls)

    def test_log_failure(self):
        def fail(*args):
            raise OSError()
        self.gate.log = fail
        with self.assertRaises(OSError):
            self.gate.tick(self.stub)
        self.assertFalse(self.stub.calls or self.s.armed)

    def test_log_records_only_reviewed_data(self):
        with tempfile.TemporaryDirectory() as path:
            p = Path(path) / "audit"
            self.gate.log = lambda k,c: write_event(p, "trial", self.s.mode, k, c)
            self.stub.card = replace(REALISTIC, prompt="private invoice")
            self.gate.tick(self.stub)
            self.stub.card = REALISTIC
            self.gate.tick(self.stub)
            raw = (p / "events.jsonl").read_text()
            self.assertNotIn("private invoice", raw)
            data = [json.loads(line) for line in raw.splitlines()]
            self.assertEqual([r["event"] for r in data], ["hold", "intent", "press submitted"])
            self.assertEqual(data[-1]["target"], "Allow once")

    def test_timeout_and_limit(self):
        self.s.deadline = 0
        self.assertEqual(self.gate.tick(self.stub), "expired")
        self.s.start(TITLE, 42, Mode.AUTO, 30, 1, True)
        self.gate.tick(self.stub)
        self.assertEqual(self.gate.tick(self.stub), "expired")
        self.assertEqual(len(self.stub.calls), 1)

    def test_continuous_is_explicit_and_pausable(self):
        self.s.start(TITLE, 42, Mode.AUTO, 60, 1, True, continuous=True)
        with patch("policy.time.monotonic", return_value=10**12):
            for _ in range(25):
                self.stub.card = REALISTIC
                self.gate.tick(self.stub)
                self.stub.card = None
                self.gate.tick(self.stub)
            self.s.pause()
            self.stub.card = REALISTIC
            self.gate.tick(self.stub)
        self.assertEqual(len(self.stub.calls), 25)
        self.s.start(TITLE, 42, Mode.AUTO, 60, 1, True)
        self.assertEqual(self.s.limit, 1)

    def test_bound_scope_loss_pauses(self):
        self.s.start(TITLE, 42, Mode.AUTO, 60, 1, True, continuous=True)
        self.stub.card = "scope lost"
        self.gate.tick(self.stub)
        self.stub.card = REALISTIC
        self.gate.tick(self.stub)
        self.assertFalse(self.s.armed or self.stub.calls)

    def test_independent_queue(self):
        res = run_example(Mode.AUTO)
        self.assertEqual([row[1] for row in res.values()],
                         ["excluded", "waiting", "would allow once", "done", "excluded", "hold"])
        self.assertEqual(run_example(Mode.ASK)["C"][1], "ask")
        self.assertEqual(run_example(Mode.NEVER)["C"][1], "blocked")

    def test_different_window_does_not_clear_latch(self):
        reader = NativeSheet.__new__(NativeSheet)
        reader.equal = lambda a,b: a == b
        reader.inspect = lambda: ("clear", (42, TITLE, 3))
        bound = BoundWindow(reader, 42, TITLE, 2)
        self.assertIsNotNone(bound.inspect()[0])
        reader.inspect = lambda: ("clear", (42, TITLE, 2))
        self.assertIsNone(bound.inspect()[0])

if __name__ == "__main__":
    unittest.main()
