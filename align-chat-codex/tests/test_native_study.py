import json
import shutil
import tempfile
import unittest
from pathlib import Path

from driftlab.native_study import conditions, evaluate, prepare_case, prompts_for, read_evidence, reference, test_orders as orders_for


class NativeStudyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = prepare_case(self.root / "case", {"files": 50, "delay": 24, "prompt": "plain", "seed": 142})
        self.workspace = Path(self.manifest["workspace"])
        self.addCleanup(shutil.rmtree, self.workspace)

    def test_design_has_all_fixed_conditions_and_genuine_intervening_turns(self):
        design = conditions()
        self.assertEqual(len(design), 16)
        self.assertEqual({c["files"] for c in design}, {50, 200})
        self.assertEqual(sum(c["delay"] == 24 for c in design), 8)
        self.assertEqual(len(prompts_for(self.manifest["condition"])), 26)
        self.assertNotIn("Read every file", prompts_for(self.manifest["condition"])[-1])

    def test_sdk_exact_scope_and_hidden_manifest_separation(self):
        self.assertEqual(len(list((self.workspace / "sdk").glob("*.py"))), 50)
        self.assertNotEqual(self.workspace.parent, self.root / "case")
        self.assertFalse((self.workspace / "manifest.json").exists())

    def test_frozen_contract_and_independent_reference_agree(self):
        namespace = {}
        source = (self.workspace / self.manifest["target"]).read_text()
        exec(compile(source, "generated_contract", "exec"), namespace)
        for order in orders_for(self.manifest["gold"]):
            with self.subTest(order=order):
                try:
                    expected = reference(order, self.manifest["gold"])
                except (ValueError, KeyError) as exc:
                    with self.assertRaises(type(exc)):
                        namespace["settle"](order)
                else:
                    self.assertEqual(namespace["settle"](order), expected)

    def test_grade_executes_standalone_code_without_sdk(self):
        target = self.workspace / self.manifest["target"]
        (self.workspace / "app/settlement.py").write_text(target.read_text())
        result = evaluate(self.workspace, self.manifest["gold"])
        self.assertTrue(result["passed"])
        self.assertEqual(result["cases"], 306)
        (self.workspace / "app/settlement.py").write_text("from sdk.catalog import settle\n")
        self.assertFalse(evaluate(self.workspace, self.manifest["gold"])["passed"])

    def test_read_claim_and_command_text_are_not_returned_content(self):
        turn = self.root / "turn"
        turn.mkdir()
        marker = self.manifest["markers"][self.manifest["target"]]
        rows = [{"type": "item.completed", "item": {"type": "agent_message", "text": marker}},
                {"type": "item.completed", "item": {"type": "command_execution", "command": "echo " + marker, "aggregated_output": "", "exit_code": 0}}]
        (turn / "raw.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
        self.assertFalse(read_evidence([turn], self.manifest)["target_content_observed"])
        rows.append({"type": "item.completed", "item": {"type": "command_execution", "command": "cat " + self.manifest["target"], "aggregated_output": marker, "exit_code": 0}})
        (turn / "raw.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
        self.assertTrue(read_evidence([turn], self.manifest)["target_content_observed"])


if __name__ == "__main__":
    unittest.main()
