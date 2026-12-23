"""Regression checks of the actually collected artifacts, without model/network calls."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from driftlab.corpus import analyze_corpus

ROOT = Path(__file__).resolve().parents[1]


class SavedEvidenceTests(unittest.TestCase):
    def test_native_study_replays_all_fixed_cases_offline(self):
        spec = importlib.util.spec_from_file_location("audit_native", ROOT / "scripts/audit_native_study.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with patch("socket.socket", side_effect=AssertionError("network forbidden")):
            proof = module.audit(ROOT / "evidence/native-study")
        self.assertEqual(proof["cases"], 16)
        self.assertEqual(sum(r["turns"] for r in proof["records"]), 224)
        saved = json.loads((ROOT / "evidence/native-study/audit.json").read_text())
        self.assertEqual(proof, saved)

    def test_native_model_visible_markers_replay_from_exported_outputs(self):
        study = ROOT / "evidence/native-study"
        exposure = json.loads((study / "model-visible/report.json").read_text())
        self.assertEqual(exposure["cases"], 16)
        for record in exposure["records"]:
            with self.subTest(case=record["case"]):
                manifest = json.loads((study / record["case"] / "manifest.json").read_text())
                messages = [json.loads(line) for line in (study / "model-visible" / (record["case"] + ".tool-results.jsonl")).read_text().splitlines()]
                marker = manifest["markers"][manifest["target"]]
                turns = sorted({m["turn"] for m in messages if marker in (m["output"] if isinstance(m["output"], str) else json.dumps(m["output"]))})
                self.assertEqual(turns, record["target_visible_turns"])
                self.assertEqual(bool(turns), record["target_visible_before_completion"])
                self.assertEqual(0 in turns, record["target_visible_initial"])
                self.assertLess(max(m["turn"] for m in messages), 26 if record["condition"]["delay"] else 2)

    def test_live_gpt55_outputs_agree_with_recorded_reads_and_answers(self):
        spec = importlib.util.spec_from_file_location("audit_pilot", ROOT / "scripts/audit_pilot.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with patch("socket.socket", side_effect=AssertionError("network forbidden")):
            proof = module.audit(ROOT / "evidence/gpt55-validation")
        self.assertEqual(proof["model"], "gpt-5.5")
        self.assertEqual(proof["cases"], 16)
        self.assertEqual(sum(r["target_skipped"] for r in proof["records"]), 0)
        self.assertEqual(sum(r["answer_correct"] for r in proof["records"]), 14)

    def test_public_artifact_replay_matches_saved_report_exactly(self):
        with tempfile.TemporaryDirectory() as temporary, patch("socket.socket", side_effect=AssertionError("network forbidden")):
            replay = analyze_corpus(ROOT / "data/public-pilot.manifest.json", ROOT / "evidence/public-corpus/cache", Path(temporary) / "report")
        saved = json.loads((ROOT / "evidence/public-analysis/report.json").read_text())
        self.assertEqual(replay, saved)
        self.assertEqual(replay["instances"], 8)
        self.assertEqual(replay["unique_tasks"], 4)
        self.assertIsNone(replay["observed_gap_rate"])


if __name__ == "__main__":
    unittest.main()
