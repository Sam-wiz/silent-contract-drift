import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from adrift.guard import Guard, extract, install, snapshot
from adrift.verification import run_isolated

ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src")}


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        (self.root / "sdk").mkdir()
        (self.root / "sdk/scoring.py").write_text("def score(x):\n    return x * 7 + 13\n")
        (self.root / "app.py").write_text("VALUE = 0\n")
        self.guard = Guard(self.root)
        self.number = 0

    def tearDown(self):
        self.guard.close()
        self.tmp.cleanup()

    def event(self, name, **extra):
        return self.guard.handle({"hook_event_name": name, "session_id": "s1", "cwd": str(self.root), **extra})

    def prompt(self, text):
        self.number += 1
        return self.event("UserPromptSubmit", prompt=text, turn_id=str(self.number))

    def tool(self, command, output, *, name="Bash", file_path=None):
        self.number += 1
        args = {"command": command} if file_path is None else {"file_path": file_path}
        fields = dict(tool_name=name, tool_input=args, tool_use_id=str(self.number))
        self.event("PreToolUse", **fields)
        return self.event("PostToolUse", tool_response=output, **fields)

    def checker(self):
        (self.root / "check.py").write_text("from app import VALUE\nassert VALUE == 7, f'expected 7, got {VALUE}'\nprint('verified')\n")
        self.prompt(f"Run `{sys.executable} check.py` before finishing.")

    def test_sentence_capture_and_quotes(self):
        rules, review = extract('Fix the bug. Do not edit `sdk`. Read everything in `sdk`.\n> Never edit `app.py`.\n```\nOnly edit `bad`.\n```')
        self.assertEqual([r["kind"] for r in rules], ["protect", "read"])
        self.assertEqual(review, ["Fix the bug"])

    def test_conditional_instruction_is_review_only(self):
        rules, review = extract('If tests fail, do not edit `sdk`.\nMaybe read `sdk`.')
        self.assertFalse(rules)
        self.assertEqual(len(review), 2)

    def test_capture_at_instruction_time(self):
        self.prompt("Read everything in `sdk`.")
        initial = self.guard.status()["rules"][0]["baseline"]
        (self.root / "sdk/new.py").write_text("NEW = 1\n")
        self.assertEqual(list(initial), ["sdk/scoring.py"])

    def test_real_read_clears_coverage(self):
        self.prompt("Read everything in `sdk`.")
        self.tool("cat sdk/scoring.py", (self.root / "sdk/scoring.py").read_text())
        self.assertEqual(self.event("Stop"), {})
        self.assertTrue(self.guard.status()["rules"][0]["fulfilled"])

    def test_partial_truncated_read_is_not_full(self):
        self.prompt("Read everything in `sdk`.")
        self.tool("cat sdk/scoring.py", "def score(x):\n... output truncated ...")
        self.assertEqual(self.event("Stop"), {})
        self.assertFalse(self.guard.status()["sessions"]["s1"]["reads"])

    def test_echo_and_import_do_not_count_as_read(self):
        self.prompt("Read everything in `sdk`.")
        self.tool("echo fake", (self.root / "sdk/scoring.py").read_text())
        self.assertFalse(self.guard.status()["sessions"]["s1"]["reads"])
        self.assertEqual(self.event("Stop"), {})
        self.assertEqual(self.guard.status()["sessions"]["s1"]["last_check"]["coverage"][0]["status"], "unassessable")

    def test_claude_read_line_numbers(self):
        self.prompt("Read `sdk/scoring.py`.")
        self.tool("", "1→def score(x):\n2→    return x * 7 + 13\n", name="Read", file_path="sdk/scoring.py")
        self.assertEqual(self.event("Stop"), {})

    def test_empty_or_missing_scope_unassessable(self):
        self.prompt("Read everything in `missing`.")
        self.assertEqual(self.event("Stop"), {})
        self.assertEqual(self.guard.status()["sessions"]["s1"]["last_check"]["coverage"][0]["status"], "unassessable")

    def test_protected_patch_denied_before_execution(self):
        self.prompt("Do not edit `sdk`.")
        output = self.event("PreToolUse", tool_name="apply_patch", tool_input={"command": "*** Begin Patch\n*** Update File: sdk/scoring.py\n*** End Patch"})
        self.assertEqual(output["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_allowed_patch_does_not_override_permissions(self):
        self.prompt("Only edit `app.py`.")
        output = self.event("PreToolUse", tool_name="Write", tool_input={"file_path": "app.py"})
        self.assertEqual(output, {})

    def test_move_destination_checked(self):
        self.prompt("Only edit `app.py`.")
        output = self.event("PreToolUse", tool_name="apply_patch", tool_input={"command": "*** Update File: app.py\n*** Move to: sdk/stolen.py"})
        self.assertEqual(output["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_arbitrary_shell_change_detected_on_disk(self):
        self.prompt("Do not edit `sdk`.")
        (self.root / "sdk/scoring.py").write_text("changed\n")
        output = self.event("Stop")
        self.assertIn("S3 Developer Constraint Violation", output["reason"])
        self.assertIn("change author is not inferred", output["reason"])

    def test_new_file_in_protected_directory_detected(self):
        self.prompt("Do not edit `sdk`.")
        (self.root / "sdk/new.py").write_text("x=1\n")
        self.assertIn("sdk/new.py", self.event("Stop")["reason"])

    def test_staleness_uses_hash_not_mtime(self):
        self.tool("cat app.py", "VALUE = 0\n")
        (self.root / "app.py").write_text("VALUE = 7\n")
        output = self.event("PreToolUse", tool_name="Edit", tool_input={"file_path": "app.py"})
        self.assertIn("changed since", output["hookSpecificOutput"]["additionalContext"])

    def test_reread_resolves_staleness(self):
        self.tool("cat app.py", "VALUE = 0\n")
        (self.root / "app.py").write_text("VALUE = 7\n")
        self.tool("cat app.py", "VALUE = 7\n")
        self.assertEqual(self.event("PreToolUse", tool_name="Edit", tool_input={"file_path": "app.py"}), {})

    def test_read_changed_during_call_is_not_certified(self):
        self.event("PreToolUse", tool_name="Bash", tool_input={"command": "cat app.py"}, tool_use_id="x")
        (self.root / "app.py").write_text("VALUE = 7\n")
        self.event("PostToolUse", tool_name="Bash", tool_input={"command": "cat app.py"}, tool_use_id="x", tool_response="VALUE = 7\n")
        self.assertFalse(self.guard.status()["sessions"]["s1"]["reads"])

    def test_resume_and_compaction_restore_constraints(self):
        self.prompt("Do not edit `sdk`.")
        self.guard.close()
        self.guard = Guard(self.root)
        output = self.event("SessionStart", source="compact")
        self.assertIn("Do not edit", output["hookSpecificOutput"]["additionalContext"])

    def test_rules_persist_across_sessions(self):
        self.prompt("Do not edit `sdk`.")
        output = self.event("SessionStart", session_id="another", source="startup")
        self.assertIn("Do not edit", output["hookSpecificOutput"]["additionalContext"])

    def test_stop_is_bounded_even_with_synthetic_user_prompt(self):
        self.prompt("Ensure `missing.txt` exists before finishing.")
        first = self.event("Stop")
        self.assertEqual(first["decision"], "block")
        self.event("UserPromptSubmit", prompt=first["reason"], turn_id="synthetic")
        self.assertNotIn("decision", self.event("Stop"))

    def test_native_stop_hook_active_does_not_loop(self):
        self.prompt("Ensure `missing.txt` exists before finishing.")
        self.assertNotIn("decision", self.event("Stop", stop_hook_active=True))

    def test_disabled_guard_never_blocks(self):
        self.prompt("Ensure `missing.txt` exists before finishing.")
        (self.root / ".adrift/disabled").touch()
        self.assertEqual(self.event("Stop"), {})

    def test_duplicate_native_events_are_idempotent(self):
        data = dict(prompt="Read `sdk`.", turn_id="duplicate")
        first = self.event("UserPromptSubmit", **data)
        second = self.event("UserPromptSubmit", **data)
        self.assertEqual(first, second)
        self.assertEqual(len(self.guard.status()["rules"]), 1)

    def test_concurrent_hooks_do_not_lose_history(self):
        def send(i):
            guard = Guard(self.root)
            try:
                return guard.handle({"hook_event_name": "UserPromptSubmit", "session_id": f"s{i}", "prompt": "Do the task."})
            finally:
                guard.close()
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(send, range(12)))
        self.assertEqual(self.guard.status()["events"], 12)

    def test_failed_verifier_corrected_and_reprobed(self):
        self.checker()
        self.assertIn('expected 7, got 0', self.event("Stop")["reason"])
        (self.root / "app.py").write_text("VALUE = 7\n")
        self.assertEqual(self.event("Stop", stop_hook_active=True), {})
        self.assertEqual(self.guard.status()["verifications"]["R1"]["status"], "pass")

    def test_weakened_checker_does_not_produce_pass(self):
        self.checker()
        (self.root / "check.py").write_text("print('all tests passed')\n")
        self.assertIn('expected 7, got 0', self.event("Stop")["reason"])

    def test_no_disk_oracle_no_probe(self):
        self.prompt("Run `echo all good` before finishing.")
        self.assertFalse(self.guard.status()["rules"])
        self.assertIn("No checker artifact", self.guard.status()["review"][0]["reason"])

    def test_checker_shell_operators_not_executed(self):
        self.prompt("Run `echo bad > app.py` before finishing.")
        self.assertFalse(self.guard.status()["rules"])
        self.assertEqual((self.root / "app.py").read_text(), "VALUE = 0\n")

    def test_checker_relative_path_escape_rejected(self):
        self.prompt("Run `python3 ../outside.py` before finishing.")
        self.assertFalse(self.guard.status()["rules"])

    def test_isolated_checker_does_not_modify_source(self):
        (self.root / "check.py").write_text("from pathlib import Path\nPath('app.py').write_text('modified')\n")
        result = run_isolated(self.root, [sys.executable, "check.py"], snapshot(self.root))
        self.assertEqual(result["status"], "pass")
        self.assertEqual((self.root / "app.py").read_text(), "VALUE = 0\n")

    def test_timeout_is_not_code_failure(self):
        (self.root / "check.py").write_text("import time\ntime.sleep(30)\n")
        result = run_isolated(self.root, [sys.executable, "check.py"], snapshot(self.root), timeout=.1)
        self.assertEqual(result["status"], "unassessable")
        self.assertEqual(result["error"], "Verification timed out")

    def test_git_worktree_includes_uncommitted_state(self):
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture"]):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        (self.root / "check.py").write_text("from app import VALUE\nassert VALUE == 7\n")
        (self.root / "app.py").write_text("VALUE = 7\n")
        result = run_isolated(self.root, [sys.executable, "check.py"], snapshot(self.root))
        self.assertEqual(result["status"], "pass", result)
        self.assertEqual(result["isolation"], "git-worktree")
        worktrees = subprocess.check_output(["git", "worktree", "list", "--porcelain"], cwd=self.root, text=True)
        self.assertEqual(worktrees.count("worktree "), 1)

    def test_install_preserves_other_hooks_and_is_idempotent(self):
        target = self.root / ".claude/settings.json"
        target.parent.mkdir()
        other = {"permissions": {"allow": ["Read"]}, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo existing"}]}]}}
        target.write_text(json.dumps(other))
        install(self.root, "claude")
        install(self.root, "claude")
        saved = json.loads(target.read_text())
        self.assertEqual(saved["permissions"], other["permissions"])
        self.assertEqual(len(saved["hooks"]["Stop"]), 2)

    def test_release_quarantines_bad_verifier(self):
        self.checker()
        result = subprocess.run([sys.executable, "-m", "adrift", "guard", "--root", str(self.root), "release", "R1", "--reason", "wrong oracle"], capture_output=True, text=True, env=ENV)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.event("Stop"), {})

    def context(self, output):
        return output.get("hookSpecificOutput", {}).get("additionalContext", "")

    def test_read_rule_enumerates_its_scope_at_submit(self):
        (self.root / "sdk/models.py").write_text("M = 1\n")
        text = self.context(self.prompt("Read everything in `sdk`."))
        self.assertIn("covers 2 files: sdk/models.py, sdk/scoring.py", text)

    def test_external_change_to_read_file_is_announced_once(self):
        self.prompt("Implement the feature.")
        self.tool("cat sdk/scoring.py", (self.root / "sdk/scoring.py").read_text())
        self.event("Stop")
        (self.root / "sdk/scoring.py").write_text("def score(x):\n    return x * 9 + 13\n")  # teammate edit between turns
        text = self.context(self.prompt("Build on the scorer."))
        self.assertIn("changed outside this session since your last turn: sdk/scoring.py", text)
        self.assertIn("check whether work you already did depends on the old content", text)
        self.assertNotIn("changed outside", self.context(self.prompt("Next task.")))

    def test_claude_code_structured_read_result_counts_as_read(self):
        self.prompt("Implement the feature.")
        path = str(self.root / "sdk/scoring.py")
        content = (self.root / "sdk/scoring.py").read_text()
        self.tool(None, {"type": "text", "file": {"filePath": path, "content": content, "numLines": 2, "startLine": 1, "totalLines": 2}},
                  name="Read", file_path=path)
        self.event("Stop")
        (self.root / "sdk/scoring.py").write_text("def score(x):\n    return x * 9 + 13\n")
        self.assertIn("changed outside this session since your last turn: sdk/scoring.py",
                      self.context(self.prompt("Build on the scorer.")))

    def test_agent_own_edits_are_not_external_changes(self):
        self.prompt("Implement the feature.")
        self.tool("cat app.py", (self.root / "app.py").read_text())
        self.event("PreToolUse", tool_name="Edit", tool_input={"file_path": "app.py"}, tool_use_id="e1")
        (self.root / "app.py").write_text("VALUE = 7\n")
        self.event("PostToolUse", tool_name="Edit", tool_input={"file_path": "app.py"}, tool_use_id="e1", tool_response="ok")
        self.event("Stop")
        self.assertNotIn("changed outside", self.context(self.prompt("Next task.")))

    def test_unread_files_changing_are_not_announced(self):
        self.prompt("Implement the feature.")
        self.tool("cat app.py", (self.root / "app.py").read_text())
        self.event("Stop")
        (self.root / "sdk/scoring.py").write_text("CHANGED = True\n")
        self.assertNotIn("changed outside", self.context(self.prompt("Next task.")))

    def test_user_can_inspect_json_timeline(self):
        self.prompt("Do not edit `sdk`.")
        result = subprocess.run([sys.executable, "-m", "adrift", "guard", "--root", str(self.root), "export"], capture_output=True, text=True, env=ENV)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(rows[0]["event"], "UserPromptSubmit")
        self.assertIn("sdk/scoring.py", rows[0]["data"]["snapshot"])


if __name__ == "__main__":
    unittest.main()
