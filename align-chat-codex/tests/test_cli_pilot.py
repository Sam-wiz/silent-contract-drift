import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from driftlab.cli import main
from driftlab.codex_runner import CodexAgent
from driftlab.controls import read_all
from driftlab.pilot import run_pilot


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(list(map(str, args)))

    def test_offline_end_to_end_cli_generate_run_analyze_report(self):
        matrix = self.root / "matrix"
        with patch("socket.socket", side_effect=AssertionError("network forbidden")):
            self.assertEqual(self.cli("generate", matrix, "--sizes", 5, "--positions", "last", "--preludes", 0, "--delays", 0, "--prompts", "plain", "--families", "lookup"), 0)
            task = matrix / "task_0000"
            self.assertEqual(self.cli("run", task, self.root / "runs/read", "--control", "read-all"), 0)
            self.assertEqual(self.cli("run", task, self.root / "runs/skip", "--control", "skip-all"), 0)
            self.assertEqual(self.cli("snapshot", task / "workspace", self.root / "snapshot.json"), 0)
            self.assertEqual(self.cli("analyze", self.root / "runs/skip/events.jsonl", self.root / "snapshot.json", "--output", self.root / "coverage.json", "--annotations", self.root / "annotations.csv"), 0)
            self.assertEqual(self.cli("report", self.root / "runs", self.root / "report"), 0)
        coverage = json.loads((self.root / "coverage.json").read_text())
        self.assertEqual(coverage["gap_scopes"], 1)
        report = json.loads((self.root / "report.json").read_text())
        self.assertEqual(report["real_runs"]["runs"], 0)
        self.assertEqual(report["control_runs"]["runs"], 2)

    def test_cli_refuses_overwrite_and_reports_missing_input(self):
        self.assertEqual(self.cli("snapshot", self.root, self.root / "snapshot.json"), 0)
        self.assertEqual(self.cli("snapshot", self.root, self.root / "snapshot.json"), 2)
        self.assertEqual(self.cli("analyze", self.root / "missing", self.root / "snapshot.json"), 2)

    def test_module_entrypoint(self):
        result = subprocess.run([sys.executable, "-m", "driftlab", "--version"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "0.2.1")


class PilotTests(unittest.TestCase):
    def test_checkpoint_resume_skips_completed_model_calls_and_rejects_tamper(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "pilot"
            calls = []
            def agent(path, model, timeout):
                calls.append(path)
                path.mkdir(parents=True)
                return read_all
            with patch("driftlab.pilot.CodexAgent", side_effect=agent), contextlib.redirect_stdout(io.StringIO()):
                report = run_pilot(root, model="fake-test-model")
            self.assertEqual(report["real_runs"]["completed"], 16)
            self.assertEqual(report["control_runs"]["completed"], 32)
            self.assertEqual(len(calls), 16)
            with patch("driftlab.pilot.CodexAgent", side_effect=AssertionError("must not rerun")):
                resumed = run_pilot(root, model="fake-test-model", resume=True)
                self.assertEqual(report, resumed)
            with self.assertRaises(ValueError):
                run_pilot(root, model="different", resume=True)
            path = next((root / "runs").glob("*/attempt_*/events.jsonl"))
            path.write_text("tamper")
            with self.assertRaisesRegex(ValueError, "integrity"):
                run_pilot(root, model="fake-test-model", resume=True)

    def test_codex_transport_rejects_native_tools(self):
        with tempfile.TemporaryDirectory() as temp:
            def fake_run(argv, **kwargs):
                if "--version" in argv:
                    return subprocess.CompletedProcess(argv, 0, stdout="codex-cli-test")
                Path(argv[argv.index("--output-last-message") + 1]).write_text('{"action":"answer","text":"x"}')
                kwargs["stdout"].write(json.dumps({"type": "item.completed", "item": {"type": "command_execution"}}) + "\n")
                return subprocess.CompletedProcess(argv, 0)
            with patch("driftlab.codex_runner.subprocess.run", side_effect=fake_run):
                agent = CodexAgent(Path(temp) / "logs")
                with self.assertRaisesRegex(RuntimeError, "Native tool use"):
                    agent({"messages": []})


if __name__ == "__main__":
    unittest.main()
