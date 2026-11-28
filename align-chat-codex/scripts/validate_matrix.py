#!/usr/bin/env python3
"""Run both controls through every default condition; retain a compact proof."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from driftlab.controls import read_all, skip_all
from driftlab.coverage import analyze
from driftlab.events import digest, read_events
from driftlab.experiment import generate_matrix, run_task


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    records = []
    with tempfile.TemporaryDirectory(prefix="driftlab-matrix-") as temporary:
        root = Path(temporary)
        names = generate_matrix(root / "tasks")
        for name in names:
            task = root / "tasks" / name
            manifest = json.loads((task / "manifest.json").read_text())
            for label, agent, skipped in [("read-all", read_all, False), ("skip-all", skip_all, True)]:
                output = root / "runs" / name / label
                result = run_task(task, output, agent, model=label, model_version="0.1.0", run_kind="control")
                findings = analyze(read_events(output / "events.jsonl"), manifest["inventory"])
                assert result["status"] == "completed", result
                assert result["target_skipped"] is skipped, result
                assert result["answer_correct"] is not skipped, result
                assert findings["gap_scopes"] == int(skipped), findings
                records.append({"task_id": manifest["task_id"], "condition": manifest["condition"], "control": label, "target_skipped": skipped, "answer_correct": result["answer_correct"], "coverage_verdict": findings["scope_findings"][0]["verdict"]})
        proof = {"schema_version": 1, "conditions": len(names), "runs": len(records), "passed": True, "matrix_sha256": digest((root / "tasks/matrix.json").read_bytes()), "records": records}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        stream.write(json.dumps(proof, indent=2) + "\n")
    print(json.dumps({k: v for k, v in proof.items() if k != "records"}, indent=2))


if __name__ == "__main__":
    main()
