"""Regressions learned from the native paired study, including adverse findings."""
import json
from pathlib import Path
import shutil
import sqlite3
import re
import sys
import tempfile
import unittest

from driftlab.guard import Guard

ROOT = Path(__file__).resolve().parents[1]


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

    def test_actual_seed_false_intervention_replays_without_interrupt(self):
        case = ROOT / "evidence/live-intervention-v2/case-00-execution-plain"
        database = case / "seed-workspace/.driftlab/live.sqlite"
        if not database.exists():
            self.skipTest("Native seed evidence is not distributed")
        with sqlite3.connect(f"file:{database}?mode=ro", uri=True) as db:
            records = [(e, json.loads(d), json.loads(o)) for e, d, o in db.execute("SELECT event,data,output FROM timeline ORDER BY seq")]
        stop_index = next(i for i, (e, _, o) in enumerate(records) if e == "Stop" and o.get("decision") == "block")
        sid = records[stop_index][1]["session_id"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for source in (case / "seed-workspace").iterdir():
                if source.is_file():
                    shutil.copyfile(source, root / source.name)
            guard = Guard(root)
            try:
                for event, data, _ in records[:stop_index + 1]:
                    if data.get("session_id") != sid or event not in {"SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop"}:
                        continue
                    data["cwd"] = str(root)
                    if event == "UserPromptSubmit":
                        data["prompt"] = re.sub(r"Run `[^`]+ check.py`", lambda _: f"Run `{sys.executable} check.py`", data["prompt"])
                    output = guard.handle(data)
                    if event == "Stop":
                        self.assertEqual(output, {})
            finally:
                guard.close()


if __name__ == "__main__":
    unittest.main()
