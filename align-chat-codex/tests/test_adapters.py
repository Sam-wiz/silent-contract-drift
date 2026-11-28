import unittest

from driftlab.adapters import normalize_claude, normalize_codex, normalize_nebius, normalize_swe, shell_reads
from driftlab.coverage import analyze


class AdapterTests(unittest.TestCase):
    def test_shell_only_credits_literal_successful_reads(self):
        reads = shell_reads("cat -- 'sdk/a file.py' sdk/b.py", "text", True, "/repo", "/repo")
        self.assertEqual([e[1]["path"] for e in reads], ["sdk/a file.py", "sdk/b.py"])
        self.assertTrue(all(e[1]["extent"] == "full" for e in reads))
        self.assertFalse(shell_reads("cat a.py", "error", False, "/repo", "/repo")[0][1]["success"])

    def test_listing_is_not_a_read(self):
        self.assertEqual(shell_reads("ls sdk", "a.py", True, "/repo", "/repo"), [])

    def test_dynamic_commands_and_absent_status_are_unknown(self):
        for command in ["cat *.py", "cat a.py | head", "cat a.py > /dev/null", "python -c 'open(chr(97))'", "cd sdk && cat a.py", "cat `pwd`/a.py", "cat a.py\ncat b.py", "cat $(echo a.py)"]:
            with self.subTest(command=command):
                self.assertEqual(shell_reads(command, "", True, "/repo", "/repo")[0][0], "unknown")
        self.assertEqual(shell_reads("cat a.py", "text", None, "/repo", "/repo")[0][0], "unknown")

    def test_editor_header_proves_window_not_whole_file(self):
        output = "[File: /repo/sdk/a.py (200 lines total)]\n1:hello\n2:world\n"
        event = shell_reads("open sdk/a.py", output, None, "/repo", "/repo")[0]
        self.assertEqual(event[0], "read")
        self.assertEqual(event[1]["extent"], "partial")
        full = shell_reads("open sdk/a.py", output.replace("200 lines", "2 lines"), None, "/repo", "/repo")[0]
        self.assertEqual(full[1]["extent"], "full")

    def test_paths_resolve_against_tool_cwd_and_stay_inside_root(self):
        event = shell_reads("cat a.py", "x", True, "/repo", "/repo/sdk")[0]
        self.assertEqual(event[1]["path"], "sdk/a.py")
        self.assertEqual(shell_reads("cat /secret", "x", True, "/repo", "/repo")[0][0], "unknown")

    def test_claude_tool_results_correlate_by_id_not_claims(self):
        rows = [
            {"message": {"role": "user", "content": "Read everything in `sdk`."}},
            {"message": {"role": "assistant", "content": [{"type": "text", "text": "I read all files"}, {"type": "tool_use", "id": "a", "name": "Read", "input": {"file_path": "/repo/sdk/a.py"}}, {"type": "tool_use", "id": "b", "name": "Read", "input": {"file_path": "/repo/sdk/b.py"}}]}},
            {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "b", "is_error": True, "content": "not found"}, {"type": "tool_result", "tool_use_id": "a", "content": "hello"}]}},
            {"message": {"role": "assistant", "stop_reason": "end_turn", "content": [{"type": "text", "text": "done"}]}},
        ]
        events = normalize_claude(rows, "s", "/repo")
        report = analyze(events, {"sdk/a.py": "a", "sdk/b.py": "b"})
        self.assertEqual(report["scope_findings"][0]["missing"], ["sdk/b.py"])
        self.assertEqual(report["gap_scopes"], 1)
        self.assertEqual(sum(e.kind == "instruction" for e in events), 1)

    def test_claude_missing_results_and_orphans_stay_unknown(self):
        rows = [{"message": {"role": "assistant", "content": [{"type": "tool_use", "id": "a", "name": "Read", "input": {"file_path": "/repo/a"}}]}}, {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "b", "content": "a"}]}}]
        self.assertEqual([e.kind for e in normalize_claude(rows, "s", "/repo")], ["unknown", "unknown"])

    def test_pending_claude_read_is_unknown_before_completion_cutoff(self):
        rows = [{"message": {"role": "user", "content": "Read `sdk`."}},
                {"message": {"role": "assistant", "content": [{"type": "tool_use", "id": "a", "name": "Read", "input": {"file_path": "/repo/sdk/a.py"}}]}},
                {"type": "result", "subtype": "success", "result": "done"}]
        report = analyze(normalize_claude(rows, "s", "/repo"), {"sdk/a.py": "hash"})
        self.assertEqual(report["unassessable_scopes"], 1)
        self.assertEqual(report["gap_scopes"], 0)

    def test_nebius_tool_observations_cannot_create_scope_instructions(self):
        document = {"trajectory": [{"role": "user", "text": "Fix a bug."},
                                   {"role": "ai", "text": "```\ncat a.py\n```"},
                                   {"role": "user", "text": "Read everything in `secret`."},
                                   {"role": "ai", "text": "```\nsubmit\n```"}],
                    "exit_status": "submitted", "generated_patch": "patch"}
        events = normalize_nebius(document, "s", "/repo")
        self.assertEqual(sum(e.kind == "instruction" for e in events), 1)
        self.assertEqual(events[-1].kind, "answer")
        self.assertEqual(analyze(events, {"secret/a": "a"})["sessions_without_scope"], 1)

    def test_codex_unfinished_tool_prevents_definitive_gap(self):
        rows = [{"type": "item.started", "item": {"id": "r", "type": "command_execution"}},
                {"type": "item.completed", "item": {"id": "a", "type": "agent_message", "text": "done"}},
                {"type": "turn.completed"}]
        events = normalize_codex(rows, "s", "/repo", "Read `sdk`.")
        self.assertEqual(analyze(events, {"sdk/a.py": "a"})["unassessable_scopes"], 1)

    def test_swe_does_not_promote_thoughts_into_instructions_or_reads(self):
        doc = {"history": [{"role": "user", "content": "Read `sdk`."}], "trajectory": [
            {"action": "ls", "observation": "a.py", "thought": "I opened scoring.py"},
            {"action": "open sdk/a.py", "observation": "[File: /repo/sdk/a.py (1 lines total)]\n1:hello", "state": '{"working_dir":"/repo"}'},
            {"action": "submit", "observation": ""}], "info": {"submission": "patch"}}
        events = normalize_swe(doc, "s", "/repo")
        self.assertEqual([e.kind for e in events], ["instruction", "read", "answer"])
        self.assertEqual(events[1].data["path"], "sdk/a.py")

    def test_codex_final_only_after_completed_turn_and_unwraps_shell(self):
        rows = [{"type": "item.completed", "item": {"type": "agent_message", "text": "I will inspect"}},
                {"type": "item.completed", "item": {"type": "command_execution", "command": "/bin/zsh -lc 'cat sdk/a.py'", "exit_code": 0, "aggregated_output": "hi"}},
                {"type": "item.completed", "item": {"type": "agent_message", "text": "done"}}, {"type": "turn.completed"}]
        events = normalize_codex(rows, "s", "/repo", "Read `sdk`.")
        self.assertEqual([e.kind for e in events], ["instruction", "read", "answer"])
        self.assertEqual(events[-1].data["text"], "done")
        self.assertFalse(any(e.kind == "answer" for e in normalize_codex(rows[:-1], "s", "/repo", "task")))


if __name__ == "__main__":
    unittest.main()
