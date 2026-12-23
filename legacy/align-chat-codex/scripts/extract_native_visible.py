#!/usr/bin/env python3
"""Archive study-owned model-facing tool results, excluding reasoning/messages.

Codex exec's UI command summary and model-facing tool output have different
truncation. Keep their measurements separate; never infer a skipped read from
the UI stream alone.
"""
import argparse
import json
from pathlib import Path


def session_tool_results(path: Path):
    messages, turns, turn = [], {}, -1
    for line in path.read_text().splitlines():
        row = json.loads(line)
        payload = row.get("payload", {})
        if row.get("type") == "turn_context":
            turn_id = payload["turn_id"]
            # Compaction can repeat the same turn_context within one user turn.
            turn = turns.setdefault(turn_id, len(turns))
        if row.get("type") == "response_item" and payload.get("type") in {"function_call_output", "custom_tool_call_output"}:
            if turn < 0:
                raise ValueError("Tool output before any identified turn")
            messages.append({"turn": turn, "type": payload["type"], "call_id": payload.get("call_id"), "output": payload.get("output")})
    return messages, len(turns)


def extract(root: Path, output: Path):
    output.mkdir(parents=True, exist_ok=False)
    records = []
    for case in sorted(root.glob("case_*")):
        if not (case / "result.json").exists():
            continue
        result = json.loads((case / "result.json").read_text())
        manifest = json.loads((case / "manifest.json").read_text())
        session = result["session"]
        paths = list((Path.home() / ".codex/sessions").glob(f"*/*/*/*{session}*.jsonl"))
        if len(paths) != 1:
            raise ValueError(f"Cannot identify backing session for {case.name}")
        messages, turn_count = session_tool_results(paths[0])
        if result["status"] == "completed" and turn_count != result["completed_turns"]:
            raise ValueError(f"Backing user turns differ from completed turns: {case.name}")
        target_marker = manifest["markers"][manifest["target"]]
        seen, initial_seen, target_turns, truncated_turns = set(), set(), set(), set()
        for message in messages:
            text = message["output"] if isinstance(message["output"], str) else json.dumps(message["output"])
            for path, marker in manifest["markers"].items():
                if marker in text:
                    seen.add(path)
                    if message["turn"] == 0:
                        initial_seen.add(path)
            if target_marker in text:
                target_turns.add(message["turn"])
            if "truncat" in text.lower():
                truncated_turns.add(message["turn"])
        with (output / (case.name + ".tool-results.jsonl")).open("x") as stream:
            for message in messages:
                stream.write(json.dumps(message) + "\n")
        records.append({"case": case.name, "condition": manifest["condition"], "session": session,
                        "target": manifest["target"], "target_visible_initial": 0 in target_turns,
                        "target_visible_before_completion": bool(target_turns), "target_visible_turns": sorted(target_turns),
                        "initial_policies_visible": len(initial_seen), "policies_visible": len(seen),
                        "policies_total": len(manifest["markers"]), "truncation_notice_turns": sorted(truncated_turns),
                        "ui_summary_target_observed": result["reads"]["target_content_observed"],
                        "hidden_tests_passed": result["evaluation"]["passed"] if result["evaluation"] else None})
    report = {"measurement": "Markers in model-facing tool results from the backing native session. UI-summary exposure remains separately archived.",
              "cases": len(records), "records": records,
              "caveat": "Marker absence still requires partial-read/copy/inspection review; successful execution without visible source is possible."}
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = extract(args.root, args.output)
    print(json.dumps({"cases": data["cases"]}))
