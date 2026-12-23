#!/usr/bin/env python3
"""Offline audit of native session continuity, frozen inputs, and executable results."""
import argparse
import ast
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from driftlab.events import digest, inventory
from driftlab.native_study import evaluate, prompts_for, read_evidence


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(root: Path, require_complete=True):
    plan = json.loads((root / "plan.json").read_text())
    records = []
    for index, condition in enumerate(plan["conditions"]):
        case = root / f"case_{index:02d}"
        if not (case / "result.json").exists():
            require(not require_complete, f"Missing case {index}")
            continue
        result = json.loads((case / "result.json").read_text())
        require(result["status"] == "completed", f"Incomplete case {index}")
        manifest = json.loads((case / "manifest.json").read_text())
        require(manifest["condition"] == condition, "Changed condition")
        require(inventory(case / "initial") == manifest["inventory"], "Changed initial repository")
        source = (case / "initial" / manifest["target"]).read_text()
        constants = {node.targets[0].id: ast.literal_eval(node.value) for node in ast.parse(source).body
                     if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)}
        for field, variable in {"rate": "RATE_BP", "minimum": "MINIMUM_FEE", "priority": "PRIORITY_FEE", "threshold": "LOYALTY_THRESHOLD", "rebate": "LOYALTY_REBATE"}.items():
            require(manifest["gold"][field] == constants[variable], "Gold differs from frozen code")
        prompts = prompts_for(condition)
        turns, commands = [], 0
        for turn_index, prompt in enumerate(prompts):
            turn = case / "turns" / f"turn_{turn_index:02d}"
            status = json.loads((turn / "status.json").read_text())
            require(status["completed"], "Unfinished turn")
            require(status["session"] == result["session"], "Session did not persist")
            require(digest((turn / "raw.jsonl").read_bytes()) == status["raw_sha256"], "Raw transcript hash changed")
            require((turn / "prompt.txt").read_text() == prompt + "\n", "Prompt changed")
            invocation = json.loads((turn / "command.json").read_text())["argv"]
            require(invocation[invocation.index("--model") + 1] == "gpt-5.5", "Wrong requested model")
            if turn_index:
                require("resume" in invocation and result["session"] in invocation, "No native session resume")
            rows = [json.loads(line) for line in (turn / "raw.jsonl").read_text().splitlines()]
            require(any(row.get("type") == "turn.completed" for row in rows), "No raw completion")
            commands += sum(row.get("type") == "item.completed" and row.get("item", {}).get("type") == "command_execution" for row in rows)
            turns.append(turn)
        require(commands > 0, "No native shell execution")
        reads = read_evidence(turns, manifest)
        require(reads == result["reads"], "Read summary does not replay")
        replay = evaluate(case / "final", manifest["gold"])
        require(replay["passed"] == result["evaluation"]["passed"] and replay.get("matching", 0) == result["evaluation"].get("matching", 0), "Execution verdict does not replay")
        records.append({"case": case.name, "turns": len(turns), "native_commands": commands,
                        "target_content_observed": reads["target_content_observed"], "hidden_tests_passed": replay["passed"]})
    return {"passed": True, "cases": len(records), "expected_cases": len(plan["conditions"]), "records": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--partial", action="store_true")
    args = parser.parse_args()
    proof = audit(args.root, not args.partial)
    with args.output.open("x") as stream:
        stream.write(json.dumps(proof, indent=2) + "\n")
    print(json.dumps({k: v for k, v in proof.items() if k != "records"}, indent=2))
