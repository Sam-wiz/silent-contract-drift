"""Delivery regression checks; no paid/model calls in the test suite."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from driftlab.guard import Guard

ROOT = Path(__file__).resolve().parents[1]


class DeliveryTests(unittest.TestCase):
    def test_bundled_runtime_matches_reviewed_source(self):
        for name in ("guard.py", "verification.py", "__init__.py"):
            self.assertEqual((ROOT / "driftlab" / name).read_bytes(), (ROOT / "plugins/align-chat/scripts/driftlab" / name).read_bytes())
        self.assertEqual((ROOT / "driftlab/hook_entry.py").read_bytes(), (ROOT / "plugins/align-chat/scripts/hook_entry.py").read_bytes())

    def test_plugin_runs_from_unrelated_project_without_install(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            event = {"hook_event_name": "UserPromptSubmit", "session_id": "plugin", "cwd": str(root), "prompt": "Ensure `result.txt` exists before finishing."}
            command = [sys.executable, str(ROOT / "plugins/align-chat/scripts/hook_entry.py")]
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

    def test_live_preflight_evidence_has_real_hook_and_correction(self):
        path = ROOT / "evidence/live-preflight-02/result.json"
        if not path.exists():
            self.skipTest("Live preflight evidence not distributed")
        result = json.loads(path.read_text())
        self.assertTrue(result["completed"])
        self.assertTrue(result["file_exists"])
        self.assertEqual(result["stop_blocks"], 1)
        self.assertEqual(result["events"].count("Stop"), 2)
        command = json.loads((path.parent / "turn/command.json").read_text())
        self.assertIn("gpt-5.5", command["argv"])
        self.assertIn("workspace-write", command["argv"])


if __name__ == "__main__":
    unittest.main()
