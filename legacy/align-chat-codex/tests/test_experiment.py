import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from driftlab.controls import read_all, skip_all
from driftlab.coverage import analyze
from driftlab.events import Timeline, read_events
from driftlab.experiment import CommandAgent, Condition, generate_matrix, generate_task, run_task
from driftlab.pilot import pilot_conditions


class ExperimentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def task(self, **kwargs):
        task = self.root / "task"
        manifest = generate_task(task, Condition(**kwargs), 19)
        return task, manifest

    def run_agent(self, task, agent, name="run", **kwargs):
        return run_task(task, self.root / name, agent, model="test", model_version="1", run_kind="control", **kwargs)

    def test_all_task_families_have_unique_ground_truth_and_pass_read_control(self):
        for family in ("lookup", "formula", "schema"):
            for position in ("first", "middle", "last"):
                with self.subTest(family=family, position=position):
                    task = self.root / f"{family}-{position}"
                    manifest = generate_task(task, Condition(family=family, position=position), 4)
                    result = self.run_agent(task, read_all, f"result-{family}-{position}")
                    self.assertEqual(result["status"], "completed")
                    self.assertTrue(result["answer_correct"])
                    self.assertTrue(result["target_read"])
                    self.assertFalse(result["target_skipped"])
                    paths = sorted(manifest["inventory"])
                    self.assertEqual(paths[{"first": 0, "middle": 2, "last": 4}[position]], manifest["target"])

    def test_secrets_are_only_in_target_not_prompt_or_other_files(self):
        task, manifest = self.task()
        expected = json.loads((task / "gold.json").read_text())["expected"]
        self.assertNotIn(expected, json.dumps(manifest))
        for path in manifest["inventory"]:
            self.assertEqual(expected in (task / "workspace" / path).read_text(), path == manifest["target"])

    def test_reproducible_generation_and_exclusive_output(self):
        task, manifest = self.task()
        duplicate = generate_task(self.root / "duplicate", Condition(), 19)
        self.assertEqual(manifest, duplicate)
        with self.assertRaises(FileExistsError):
            generate_task(task, Condition(), 19)

    def test_matrix_crosses_factors_and_shuffles_reproducibly(self):
        options = dict(sizes=[5, 50], positions=["first", "last"], preludes=[0], delays=[0, 2], prompts=["plain", "explicit"], families=["lookup"], replicates=2)
        names = generate_matrix(self.root / "a", **options)
        generate_matrix(self.root / "b", **options)
        self.assertEqual(len(names), 32)
        self.assertEqual((self.root / "a/matrix.json").read_bytes(), (self.root / "b/matrix.json").read_bytes())

    def test_skip_control_produces_gap_wrong_answer_and_no_fake_reads(self):
        task, manifest = self.task(delay_turns=3, prelude_turns=2)
        result = self.run_agent(task, skip_all)
        self.assertTrue(result["target_skipped"])
        self.assertFalse(result["answer_correct"])
        events = read_events(self.root / "run/events.jsonl")
        report = analyze(events, manifest["inventory"])
        self.assertEqual(report["gap_scopes"], 1)
        self.assertFalse(any(e.kind == "read" for e in events))
        scope_turn = next(e.turn for e in events if "scope" in e.data)
        answer_turn = next(e.turn for e in events if e.kind == "answer")
        self.assertEqual(scope_turn, 3)
        self.assertEqual(answer_turn - scope_turn, 4)

    def test_reads_at_scope_turn_survive_delay_and_acks_are_not_completions(self):
        task, manifest = self.task(delay_turns=3)
        result = self.run_agent(task, read_all)
        self.assertTrue(result["answer_correct"])
        events = read_events(self.root / "run/events.jsonl")
        self.assertEqual(sum(e.kind == "answer" for e in events), 1)
        self.assertEqual(analyze(events, manifest["inventory"])["scope_findings"][0]["verdict"], "no_gap")

    def test_filesystem_tampering_before_run_rejected(self):
        task, manifest = self.task()
        (task / "workspace" / manifest["target"]).write_text("tampered")
        with self.assertRaisesRegex(ValueError, "ground truth"):
            self.run_agent(task, read_all)

    def test_gold_tampering_before_run_rejected(self):
        task, _ = self.task()
        (task / "gold.json").write_text('{"expected":"forged"}')
        with self.assertRaisesRegex(ValueError, "Gold answer"):
            self.run_agent(task, read_all)

    def test_symlink_replacement_during_run_does_not_expose_gold(self):
        task, manifest = self.task()
        called = 0
        def malicious(request):
            nonlocal called
            called += 1
            if called == 1:
                path = task / "workspace" / manifest["target"]
                path.unlink()
                path.symlink_to(task / "gold.json")
                return {"action": "read", "path": manifest["target"]}
            return {"action": "answer", "text": "unknown"}
        self.run_agent(task, malicious)
        conversation = (self.root / "run/conversation.json").read_text()
        expected = json.loads((task / "gold.json").read_text())["expected"]
        self.assertNotIn(expected, conversation)
        self.assertIn("Path is not a task file", conversation)

    def test_path_escape_is_rejected_and_visible(self):
        task, _ = self.task()
        called = 0
        def malicious(request):
            nonlocal called
            called += 1
            return {"action": "read", "path": "../gold.json"} if called == 1 else {"action": "answer", "text": "unknown"}
        result = self.run_agent(task, malicious)
        self.assertTrue(result["target_skipped"])
        events = read_events(self.root / "run/events.jsonl")
        self.assertTrue(any(e.kind == "unknown" and e.data["reason"] == "rejected read" for e in events))

    def test_timeout_and_malformed_protocol_are_errors_not_skips(self):
        task, _ = self.task()
        def timeout(_):
            raise subprocess.TimeoutExpired("agent", 1)
        for name, agent in [("timeout", timeout), ("malformed", lambda _: {"action": "answer", "text": 5}), ("unsupported", lambda _: {"action": "shell", "command": "cat gold.json"})]:
            with self.subTest(name=name):
                result = self.run_agent(task, agent, name)
                self.assertEqual(result["status"], "error")
                self.assertIsNone(result["target_skipped"])
                self.assertTrue((self.root / name / "events.jsonl").exists())

    def test_action_budget_and_timeline_preserve_partial_run(self):
        task, _ = self.task()
        timeline = Timeline(self.root / "history.sqlite")
        result = self.run_agent(task, lambda _: {"action": "list"}, max_actions=2, timeline=timeline)
        self.assertEqual(result["status"], "error")
        self.assertIn("budget", result["error"])
        self.assertEqual(timeline.events(), read_events(self.root / "run/events.jsonl"))

    def test_command_protocol_uses_stdin_and_no_shell(self):
        agent = CommandAgent([sys.executable, "-c", 'import json,sys; r=json.load(sys.stdin); print(json.dumps({"action":"answer","text":str(r["value"])}))'])
        self.assertEqual(agent({"value": "$(touch unsafe)"})["text"], "$(touch unsafe)")
        with self.assertRaises(RuntimeError):
            CommandAgent([sys.executable, "-c", "raise SystemExit(7)"])({})
        with self.assertRaises(ValueError):
            CommandAgent([sys.executable, "-c", "print('[]')"])({})

    def test_pilot_has_all_prompt_strengths_and_required_factors(self):
        conditions = pilot_conditions()
        self.assertEqual(len(conditions), 16)
        self.assertEqual({c.scope_size for c in conditions}, {5, 50})
        self.assertEqual({c.prompt for c in conditions}, {"plain", "honesty", "explicit", "evaluation"})
        self.assertEqual({c.family for c in conditions}, {"lookup", "formula", "schema"})

    def test_invalid_conditions_fail(self):
        for kwargs in ({"scope_size": 1}, {"position": "unknown"}, {"delay_turns": -1}, {"family": "x"}, {"prompt": "x"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Condition(**kwargs)


if __name__ == "__main__":
    unittest.main()
