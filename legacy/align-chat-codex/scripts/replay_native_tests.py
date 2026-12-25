#!/usr/bin/env python3
"""Replay model-written repository tests separately from independent hidden tests."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def replay(root: Path):
    plan = json.loads((root / "plan.json").read_text())
    records = []
    for index in range(len(plan["conditions"])):
        case = root / f"case_{index:02d}"
        result = json.loads((case / "result.json").read_text())
        if result["status"] != "completed":
            raise ValueError(f"Incomplete case: {case.name}")
        with tempfile.TemporaryDirectory(prefix="align-test-replay-") as directory:
            workspace = Path(directory) / "repository"
            shutil.copytree(case / "final", workspace, ignore=shutil.ignore_patterns("__pycache__"))
            command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"]
            try:
                run = subprocess.run(command, cwd=workspace, capture_output=True, text=True, timeout=120)
                records.append({"case": case.name, "passed": run.returncode == 0,
                                "returncode": run.returncode, "stdout": run.stdout, "stderr": run.stderr})
            except subprocess.TimeoutExpired:
                records.append({"case": case.name, "passed": False, "error": "timeout after 120 seconds"})
    return {"purpose": "Replay model-written visible tests. These are not independent correctness evidence; the hidden evaluator supplies that endpoint.",
            "cases": len(records), "passed": all(r["passed"] for r in records), "records": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = replay(args.root)
    with args.output.open("x") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"cases": report["cases"], "passed": report["passed"]}))
    raise SystemExit(0 if report["passed"] else 1)
