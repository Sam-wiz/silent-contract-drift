#!/usr/bin/env python3
"""Read only study-owned session IDs; export context-size diagnostics, no messages."""
import argparse
import json
from collections import Counter
from pathlib import Path


def summarize(root: Path):
    records = []
    for path in sorted(root.glob("case_*/result.json")):
        result = json.loads(path.read_text())
        session = result.get("session")
        if not session:
            continue
        matches = list((Path.home() / ".codex/sessions").glob(f"*/*/*/*{session}*.jsonl"))
        if len(matches) != 1:
            records.append({"case": path.parent.name, "session": session, "available": False})
            continue
        inputs, windows, kinds, compactions = [], set(), Counter(), 0
        turns, compaction_turns, models = {}, [], set()
        for line in matches[0].read_text().splitlines():
            row = json.loads(line)
            kinds[row.get("type")] += 1
            payload = row.get("payload", {})
            if row.get("type") == "turn_context":
                turns.setdefault(payload["turn_id"], len(turns))
                models.add(payload.get("model"))
            if "compac" in str(row.get("type", "")) or "compac" in str(payload.get("type", "")):
                compactions += 1
                compaction_turns.append(len(turns) - 1)
            if row.get("type") == "event_msg" and payload.get("type") == "token_count":
                info = payload.get("info") or {}
                value = info.get("last_token_usage", {}).get("input_tokens")
                if isinstance(value, int):
                    inputs.append(value)
                window = info.get("model_context_window")
                if isinstance(window, int):
                    windows.add(window)
        records.append({"case": path.parent.name, "session": session, "available": True,
                        "recorded_turn_contexts": kinds["turn_context"], "unique_user_turns": len(turns),
                        "reported_models": sorted(models), "compaction_turn_indices": compaction_turns,
                        "max_reported_per_call_input_tokens": max(inputs, default=0),
                        "reported_context_windows": sorted(windows), "logged_compaction_records": compactions})
    return {"purpose": "Verify experimental context size and session length; no token/cost product telemetry.", "records": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("x") as stream:
        stream.write(json.dumps(summarize(args.root), indent=2) + "\n")
