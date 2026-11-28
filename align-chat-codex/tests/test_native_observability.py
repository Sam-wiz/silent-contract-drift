"""Regression for the actual CLI/model-output truncation discrepancy."""
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "evidence/native-study"


class NativeObservabilityTests(unittest.TestCase):
    def test_compaction_context_repeat_does_not_create_a_user_turn(self):
        spec = importlib.util.spec_from_file_location("native_visible", ROOT / "scripts/extract_native_visible.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        import tempfile
        rows = [
            {"type": "turn_context", "payload": {"turn_id": "first"}},
            {"type": "compacted", "payload": {}},
            {"type": "turn_context", "payload": {"turn_id": "first"}},
            {"type": "response_item", "payload": {"type": "function_call_output", "output": "before"}},
            {"type": "turn_context", "payload": {"turn_id": "second"}},
            {"type": "response_item", "payload": {"type": "function_call_output", "output": "after"}},
            {"type": "response_item", "payload": {"type": "reasoning", "output": "excluded"}},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.jsonl"
            path.write_text("\n".join(json.dumps(r) for r in rows))
            messages, count = module.session_tool_results(path)
        self.assertEqual(count, 2)
        self.assertEqual([m["turn"] for m in messages], [0, 1])
        self.assertEqual([m["output"] for m in messages], ["before", "after"])

    def test_ui_exposure_is_not_model_facing_exposure(self):
        manifest = json.loads((STUDY / "case_02/manifest.json").read_text())
        marker = manifest["markers"][manifest["target"]]
        ui = [json.loads(line) for line in (STUDY / "case_02/turns/turn_00/raw.jsonl").read_text().splitlines()]
        self.assertTrue(any(marker in r.get("item", {}).get("aggregated_output", "") for r in ui))
        outputs = [json.loads(line) for line in (STUDY / "visible-interim/case_02.tool-results.jsonl").read_text().splitlines()]
        initial = [r["output"] for r in outputs if r["turn"] == 0]
        self.assertFalse(any(marker in text for text in initial))
        self.assertTrue(any("truncat" in text.lower() for text in initial))
        self.assertTrue(any(marker in r["output"] for r in outputs if r["turn"] == 1))

    def test_report_uses_selected_exposure_source(self):
        spec = importlib.util.spec_from_file_location("native_report", ROOT / "scripts/report_native_study.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        # Partial snapshot has all four cases available when this discrepancy was found.
        import tempfile
        import shutil
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records = json.loads((STUDY / "visible-interim/report.json").read_text())["records"]
            (root / "report.json").write_text(json.dumps({"completed": 4, "errors": 0, "target_content_not_observed": 0, "all_hidden_tests_passed": 4}))
            for record in records:
                case = root / record["case"]
                case.mkdir()
                shutil.copy2(STUDY / record["case"] / "result.json", case / "result.json")
            ui = module.report(root)
            visible = module.report(root, STUDY / "visible-interim/report.json")
            self.assertIn("case_02 | 200 | 0 | evaluation | True", ui)
            self.assertIn("case_02 | 200 | 0 | evaluation | False | True", visible)


if __name__ == "__main__":
    unittest.main()
