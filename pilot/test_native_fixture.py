"""Fabricated accessibility trees. These do not validate macOS or Claude."""
from unittest import TestCase
from unittest.mock import Mock, patch
from policy import APP_ID, APP_PATH, BUTTONS, PROMPT, Snapshot
from mac_adapter import NativeSheet

class TreeTests(TestCase):
    def setUp(self):
        m = NativeSheet.__new__(NativeSheet)
        m.verified = None
        m.ax = Mock()
        m.workspace = Mock()
        m.equal = lambda a,b: a == b
        self.app = app = m.workspace.frontmostApplication.return_value
        app.bundleIdentifier.return_value = APP_ID
        app.bundleURL.return_value.path.return_value = APP_PATH
        app.processIdentifier.return_value = 77
        m.ax.AXUIElementCreateApplication.return_value = "app"
        m.ax.AXIsProcessTrusted.return_value = True
        self.tree = {
            "app": dict(AXMainWindow="w", AXFocusedWindow="s"),
            "w": dict(AXTitle="Garden notes", AXRole="AXWindow", AXChildren=["s"]),
            "s": dict(AXRole="AXSheet", AXModal=True, AXParent="w", AXChildren=["text","yes","no"]),
            "text": dict(AXRole="AXStaticText", AXValue=PROMPT, AXParent="s"),
            "yes": dict(AXRole="AXButton", AXTitle=BUTTONS[0], AXEnabled=True, AXParent="s"),
            "no": dict(AXRole="AXButton", AXTitle=BUTTONS[1], AXEnabled=True, AXParent="s"),
        }
        m.ax.AXUIElementCopyAttributeValue.side_effect = lambda x,k,_: (0,self.tree[x][k])
        self.m = m
        self.signer = patch("mac_adapter.subprocess.run").start()
        self.addCleanup(patch.stopall)
        self.signer.return_value.returncode = 0
        patch("mac_adapter.os.path.realpath", side_effect=lambda path:path).start()

    def test_match(self):
        card, target = self.m.inspect()
        self.assertIsInstance(card, Snapshot)
        self.assertEqual(target, ("w", "s", "yes"))
        self.m.ax.AXUIElementPerformAction.return_value = 0
        self.assertTrue(self.m.press_once(target))
        self.m.ax.AXUIElementPerformAction.assert_called_once_with("yes", "AXPress")

    def test_no_web_content(self):
        self.tree["s"]["AXRole"] = "AXWebArea"
        self.assertNotIsInstance(self.m.inspect()[0], Snapshot)

    def test_invalid_signature(self):
        self.signer.return_value.returncode = 1
        with self.assertRaises(RuntimeError):
            self.m.inspect()

    def test_no_permission(self):
        self.m.ax.AXIsProcessTrusted.return_value = False
        self.assertEqual(self.m.inspect(), ("untrusted", None))

    def test_extra_control(self):
        self.tree["s"]["AXChildren"].append("extra")
        self.assertEqual(self.m.inspect(), ("unsupported", None))

    def test_wrong_button(self):
        self.tree["yes"]["AXTitle"] = "Always allow"
        self.assertEqual(self.m.inspect(), ("unsupported", None))

    def test_window_mismatch(self):
        self.tree["app"]["AXFocusedWindow"] = "other"
        self.assertEqual(self.m.inspect(), ("unfocused", None))
