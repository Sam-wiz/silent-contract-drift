"""Delivery regression checks; no paid/model calls in the test suite."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from adrift.guard import Guard

ROOT = Path(__file__).resolve().parents[1]
HOOK_ENTRY = ROOT / "src" / "adrift" / "hook_entry.py"


class DeliveryTests(unittest.TestCase):
    def test_hook_entry_runs_from_unrelated_project_without_install(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            event = {"hook_event_name": "UserPromptSubmit", "session_id": "hook", "cwd": str(root), "prompt": "Ensure `result.txt` exists before finishing."}
            command = [sys.executable, str(HOOK_ENTRY)]
            env = {**os.environ}
            env.pop("PYTHONPATH", None)
            output = subprocess.run(command, input=json.dumps(event), capture_output=True, text=True, cwd=root, env=env)
            self.assertEqual(output.returncode, 0, output.stderr)
            self.assertIn("Recorded explicit constraints", json.loads(output.stdout)["hookSpecificOutput"]["additionalContext"])
            event["hook_event_name"] = "Stop"
            output = subprocess.run(command, input=json.dumps(event), capture_output=True, text=True, cwd=root, env=env)
            self.assertEqual(json.loads(output.stdout)["decision"], "block")
            (root / "result.txt").write_text("done\n")
            event["stop_hook_active"] = True
            output = subprocess.run(command, input=json.dumps(event), capture_output=True, text=True, cwd=root, env=env)
            self.assertEqual(json.loads(output.stdout), {})

    def test_devin_wire_format_translates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "sdk").mkdir()
            (root / "sdk" / "rules.py").write_text("RULE = 1\n")
            (root / "sdk" / "other.py").write_text("X = 2\n")  # never read -> coverage gap
            command = [sys.executable, str(HOOK_ENTRY), "--root", str(root), "--client", "devin"]
            env = {**os.environ, "DEVIN_PROJECT_DIR": str(root)}

            def hook(ev):
                out = subprocess.run(command, input=json.dumps(ev), capture_output=True, text=True, env=env)
                self.assertEqual(out.returncode, 0, out.stderr)
                return json.loads(out.stdout)

            prompt = hook({"hook_event_name": "UserPromptSubmit", "session_id": "d1",
                           "prompt_id": "p1", "prompt": "Read everything in `sdk`. Do not edit `vendor`."})
            self.assertIn("Recorded explicit constraints", prompt["hookSpecificOutput"]["additionalContext"])
            deny = hook({"hook_event_name": "PreToolUse", "session_id": "d1", "prompt_id": "p1",
                         "tool_name": "write", "tool_input": {"file_path": "vendor/x.py"}})
            self.assertEqual(deny["decision"], "block")
            hook({"hook_event_name": "PreToolUse", "session_id": "d1", "prompt_id": "p1",
                  "tool_name": "read", "tool_input": {"file_path": "sdk/rules.py"}})
            hook({"hook_event_name": "PostToolUse", "session_id": "d1", "prompt_id": "p1",
                  "tool_name": "read", "tool_input": {"file_path": "sdk/rules.py"},
                  "tool_response": {"success": True, "output": "RULE = 1\n", "error": None}})
            stop = hook({"hook_event_name": "Stop", "session_id": "d1", "prompt_id": "p1"})
            self.assertEqual(stop["decision"], "block")

    def test_index_source_counts_but_summary_does_not(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.py").write_text("def answer():\n    return 321\n")
            guard = Guard(root)
            try:
                base = {"session_id": "index", "cwd": str(root), "tool_name": "mcp__index__query", "tool_input": {"query": "answer"}}
                guard.handle({**base, "hook_event_name": "UserPromptSubmit", "prompt": "Read `a.py`."})
                for ident, content in [("summary", "Function returning a number"), ("full", (root / "a.py").read_text())]:
                    guard.handle({**base, "hook_event_name": "PreToolUse", "tool_use_id": ident})
                    guard.handle({**base, "hook_event_name": "PostToolUse", "tool_use_id": ident, "tool_response": {"files": [{"path": "a.py", "content": content}]}})
                    reads = guard.status()["sessions"]["index"]["reads"]
                    self.assertEqual(bool(reads), ident == "full")
            finally:
                guard.close()


if __name__ == "__main__":
    unittest.main()
