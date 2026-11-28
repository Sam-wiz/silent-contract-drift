"""Regressions learned from the native paired study, including adverse findings."""
import tempfile
import unittest
from pathlib import Path

from adrift.guard import Guard


class LiveRegressions(unittest.TestCase):
    def test_native_window_and_numbered_full_read_are_recognized(self):
        for command, content in [("sed -n '1,240p' app.py", "def score(x):\n    return x * 7 + 13\n"), ("nl -ba app.py", "     1\tdef score(x):\n     2\t    return x * 7 + 13\n")]:
            with self.subTest(command=command), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "app.py").write_text("def score(x):\n    return x * 7 + 13\n")
                guard = Guard(root)
                try:
                    base = {"session_id": "s", "cwd": str(root)}
                    guard.handle({**base, "hook_event_name": "UserPromptSubmit", "prompt": "Read `app.py`."})
                    tool = {**base, "tool_name": "Bash", "tool_input": {"command": command}, "tool_use_id": "read"}
                    guard.handle({**tool, "hook_event_name": "PreToolUse"})
                    guard.handle({**tool, "hook_event_name": "PostToolUse", "tool_response": content})
                    self.assertEqual(guard.handle({**base, "hook_event_name": "Stop"}), {})
                    self.assertTrue(guard.status()["rules"][0].get("fulfilled"))
                finally:
                    guard.close()

    def test_unknown_access_is_reported_without_forced_continuation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text("def score(x):\n    return x * 7 + 13\n")
            guard = Guard(root)
            try:
                base = {"session_id": "s", "cwd": str(root)}
                guard.handle({**base, "hook_event_name": "UserPromptSubmit", "prompt": "Read `app.py`."})
                tool = {**base, "tool_name": "mcp__custom__inspect", "tool_input": {}, "tool_use_id": "opaque"}
                guard.handle({**tool, "hook_event_name": "PreToolUse"})
                guard.handle({**tool, "hook_event_name": "PostToolUse", "tool_response": "A semantic summary from an unsupported tool"})
                self.assertEqual(guard.handle({**base, "hook_event_name": "Stop"}), {})
                self.assertEqual(guard.status()["sessions"]["s"]["last_check"]["coverage"][0]["status"], "unassessable")
            finally:
                guard.close()


if __name__ == "__main__":
    unittest.main()
