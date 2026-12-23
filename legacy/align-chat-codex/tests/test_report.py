import csv
import tempfile
import unittest
from pathlib import Path

from driftlab.report import agreement, counts, markdown, summarize, wilson


def result(session="a", **kwargs):
    return {"session": session, "model": "test", "model_version": "1", "run_kind": "model", "condition": {"scope_size": 5, "position": "last", "prelude_turns": 0, "delay_turns": 0, "prompt": "plain", "family": "lookup", "replicate": 0}, "status": "completed", "target_skipped": False, "answer_correct": True, **kwargs}


class ReportTests(unittest.TestCase):
    def test_wilson_known_cases_empty_and_invalid(self):
        self.assertIsNone(wilson(0, 0))
        low, high = wilson(0, 100)
        self.assertAlmostEqual(low, 0)
        self.assertAlmostEqual(high, 0.0369934982)
        self.assertAlmostEqual(wilson(100, 100)[0], 1 - high)
        with self.assertRaises(ValueError):
            wilson(2, 1)

    def test_failed_runs_excluded_not_reported_as_passes(self):
        row = counts([result(), result("b", status="error", target_skipped=None)])
        self.assertEqual(row["completed"], 1)
        self.assertEqual(row["excluded"], 1)
        self.assertEqual(row["skip_rate"], 0)
        self.assertIsNone(counts([])["skip_rate"])

    def test_controls_are_excluded_and_prompt_model_version_stratified(self):
        rows = [result(), result("b", model_version="2"), result("control", run_kind="control", target_skipped=True)]
        report = summarize(rows)
        self.assertEqual(report["real_runs"]["completed"], 2)
        self.assertEqual(report["control_runs"]["target_skipped"], 1)
        self.assertEqual(len(report["strata"]), 2)
        self.assertIn("Controls are excluded", markdown(report))

    def test_duplicates_cannot_inflate_sample(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            summarize([result(), result()])

    def test_agreement_reports_disagreements_and_degenerate_kappa(self):
        with tempfile.TemporaryDirectory() as temp:
            left, right = Path(temp) / "left.csv", Path(temp) / "right.csv"
            def write(path, labels):
                with path.open("w", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["item_id", "label"])
                    writer.writerows(enumerate(labels))
            write(left, ["include", "include", "exclude", "exclude"])
            write(right, ["include", "exclude", "exclude", "include"])
            report = agreement(left, right)
            self.assertEqual(report["agreement"], .5)
            self.assertEqual(report["cohen_kappa"], 0)
            self.assertEqual(report["disagreements"], ["1", "3"])
            write(left, ["include"])
            write(right, ["include"])
            self.assertIsNone(agreement(left, right)["cohen_kappa"])
            write(right, ["not a label"])
            with self.assertRaises(ValueError):
                agreement(left, right)
            write(right, ["include", "exclude"])
            with self.assertRaises(ValueError):
                agreement(left, right)


if __name__ == "__main__":
    unittest.main()
