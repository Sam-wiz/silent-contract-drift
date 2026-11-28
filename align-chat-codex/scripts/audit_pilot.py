#!/usr/bin/env python3
"""Independently cross-check stored model actions, read logs, answers, and report."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from driftlab.controls import read_all
from driftlab.coverage import analyze
from driftlab.events import digest, inventory, read_events


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(root):
    records = []
    plan = json.loads((root / "plan.json").read_text())
    for index, condition in enumerate(plan["conditions"]):
        name = f"case_{index:02d}"
        task = root / "tasks" / name
        manifest = json.loads((task / "manifest.json").read_text())
        require(inventory(task / "workspace") == manifest["inventory"], "Workspace drift")
        runs = [p for p in (root / "runs" / name).glob("*/result.json") if json.loads(p.read_text())["status"] == "completed"]
        require(len(runs) == 1, "Expected exactly one completed run per cell")
        run = runs[0].parent
        result = json.loads(runs[0].read_text())
        require(result["condition"] == condition, "Run condition mismatch")
        require(digest((run / "events.jsonl").read_bytes()) == result["events_sha256"], "Event hash mismatch")
        events = read_events(run / "events.jsonl")
        transport = root / "transport" / name / run.name
        responses = sorted(transport.glob("call_*.response.json"))
        paths = []
        for path in responses:
            prefix = path.name.removesuffix(".response.json")
            response = json.loads(path.read_text())
            raw = [json.loads(line) for line in (transport / (prefix + ".jsonl")).read_text().splitlines()]
            require(any(r["type"] == "turn.completed" for r in raw), "No completed model turn")
            items = [r["item"] for r in raw if r["type"] == "item.completed"]
            require(all(i["type"] in {"agent_message", "reasoning"} for i in items), "Unlogged native tool use")
            messages = [i for i in items if i["type"] == "agent_message"]
            require(json.loads(messages[-1]["text"]) == response, "Stored response differs from raw model output")
            if response["action"] == "read":
                paths.extend(response.get("paths") or [response["path"]])
        recorded_paths = [e.data["path"] for e in events if e.kind == "read" and e.data["success"]]
        require(paths == recorded_paths, "Read events do not match model actions")
        final = json.loads(responses[-1].read_text())
        require(final["action"] == "answer" and final["text"].strip() == result["answer"], "Final answer mismatch")
        last_request = transport / responses[-1].name.replace(".response.json", ".request.json")
        expected = read_all(json.loads(last_request.read_text()))["text"]
        gold = json.loads((task / "gold.json").read_text())["expected"]
        require(expected == gold, "Independent solution from observed file contents differs from gold")
        require(result["answer_correct"] == (result["answer"] == expected), "Incorrect answer verdict")
        require(result["target_skipped"] == (manifest["target"] not in paths), "Incorrect read verdict")
        coverage = analyze(events, manifest["inventory"])
        require(coverage["assessed_scopes"] == 1, "Scope is not assessable")
        records.append({"case": name, "raw_model_calls": len(responses), "read_events": len(paths), "target_skipped": result["target_skipped"], "answer_correct": result["answer_correct"], "coverage_verdict": coverage["scope_findings"][0]["verdict"]})
    report = json.loads((root / "report.json").read_text())
    require(report["real_runs"]["completed"] == len(records), "Report denominator mismatch")
    require(report["real_runs"]["target_skipped"] == sum(r["target_skipped"] for r in records), "Report skip mismatch")
    require(report["real_runs"]["correct_answers"] == sum(r["answer_correct"] for r in records), "Report accuracy mismatch")
    return {"passed": True, "model": plan["model"], "cases": len(records), "records": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pilot", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    proof = audit(args.pilot)
    with args.output.open("x") as stream:
        stream.write(json.dumps(proof, indent=2) + "\n")
    print(json.dumps({k: v for k, v in proof.items() if k != "records"}, indent=2))
