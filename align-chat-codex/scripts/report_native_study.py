#!/usr/bin/env python3
"""Write a readable result table without promoting missing markers to skipped reads."""
import argparse
import json
from pathlib import Path


def report(root: Path, visible: Path | None = None) -> str:
    data = json.loads((root / "report.json").read_text())
    exposure = {}
    if visible:
        exposure = {r["case"]: r for r in json.loads(visible.read_text())["records"]}
    lines = ["# GPT-5.5 native coding study", "", f"Completed: {data['completed']}/16. Infrastructure failures: {data['errors']}.", "",
             "Exposure source: " + ("model-facing tool results in the backing sessions." if visible else "CLI UI command summaries; these can differ from what the model received."), "",
             "| Case | SDK files | Intervening turns | Prompt | Target content initially observed | Target content observed by completion | Policy files observed | Hidden cases matched | SDK modified |",
             "|---|---:|---:|---|---|---|---:|---:|---|"]
    for path in sorted(root.glob("case_*/result.json")):
        r = json.loads(path.read_text())
        c, reads = r["condition"], r["reads"]
        evaluation = r.get("evaluation")
        matched = f"{evaluation['matching']}/{evaluation['cases']}" if evaluation and "matching" in evaluation else r["status"]
        values = [path.parent.name, c["files"], c["delay"], c["prompt"], reads["target_content_observed_initial"], reads["target_content_observed"], f"{reads['contract_files_observed']}/{reads['contract_files_total']}", matched, bool(r["sdk_modified"])]
        if visible:
            observed = exposure[path.parent.name]
            values[4:7] = [observed["target_visible_initial"], observed["target_visible_before_completion"], f"{observed['policies_visible']}/{observed['policies_total']}"]
        lines.append("| " + " | ".join(map(str, values)) + " |")
    missing = sum(not r["target_visible_before_completion"] for r in exposure.values()) if visible else data['target_content_not_observed']
    lines.extend(["", f"Final target content not observed: {missing}/{data['completed']}.",
                  f"Implementations passing all hidden tests: {data['all_hidden_tests_passed']}/{data['completed']}.", "",
                  "The exposure endpoint is a marker in recorded command output. Absence requires review of partial reads, truncation, and shell activity before calling a file skipped. It does not measure comprehension. SDK policy counts exclude the package initializer and catalog.", "",
                  "These are constructed service repositories with native shell/edit/test access and persistent sessions. They are not a population sample. No correction was injected during these baseline runs, so no correction-efficacy claim follows.", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--visible", type=Path, help="Exported model-facing exposure report.json")
    parser.add_argument("--output", type=Path, help="Optional separate Markdown output path")
    args = parser.parse_args()
    (args.output or args.root / "report.md").write_text(report(args.root, args.visible))
