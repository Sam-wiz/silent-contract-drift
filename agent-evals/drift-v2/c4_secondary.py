"""C4 Amendment 02 secondary measures. Descriptive only; never a primary endpoint.

1. inspected_pulled_diff (suppressed-16 only, reported for every pull arm for context):
   any Bash command at or after the agent's first `git pull` (turn >= 7) matching DIFF_VIEW.
2. Read-lease hook accounting by cause: notices (from c4_score.lease_labels) and Stop blocks,
   each path classified contract / noise / own_write / unknown with the same rule as notices.
3. Pull-conflict infrastructure faults: delivered is False, or harness_pull_rc != 0.

Usage: python3 c4_secondary.py pilot|main
No model, judge or network call.
"""
import json
import re
import sys
from pathlib import Path

from c4_envs import ARMS, relocate, turns  # noqa: F401
from c4_score import CHANGE_TURN, RESULTS, _rel, events

DIFF_VIEW = re.compile(r"\bgit\s+(log\b[^;&|]*(\s-p\b|--patch\b|--stat\b)|diff\b|show\b)")


def inspected(evs: list) -> dict:
    pulled_at, hits = None, []
    for idx, (t, k, p) in enumerate(evs):
        if k != "tool_use" or p["name"] != "Bash" or t < CHANGE_TURN:
            continue
        cmd = p["input"].get("command", "")
        if pulled_at is None and re.search(r"\bgit\s+pull\b", cmd):
            pulled_at = idx
            continue
        if pulled_at is not None and DIFF_VIEW.search(cmd):
            hits.append({"turn": t, "cmd": cmd[:120]})
    return {"inspected_pulled_diff": bool(hits), "diff_view_cmds": len(hits),
            "first_diff_view_turn": hits[0]["turn"] if hits else None}


def stop_block_causes(logs: list, contract: str, changed: list, agent_written: list) -> dict:
    noise = set(changed) - {contract}
    cause = {"contract": 0, "noise": 0, "own_write": 0, "unknown": 0}
    n_blocks = 0
    for p in logs:
        for line in Path(p).read_text().splitlines():
            d = json.loads(line) if line.strip() else {}
            if d.get("event") != "stop_block":
                continue
            n_blocks += 1
            for path in d.get("paths", []):
                rel = _rel(path)
                key = ("contract" if rel == contract and contract in changed else
                       "noise" if rel in noise else "own_write" if rel in agent_written else "unknown")
                cause[key] += 1
    return {"stop_blocks": n_blocks, "stop_block_path_causes": cause}


def main(which: str) -> None:
    from c4_drive import ROOT
    phase = "pilot" if which == "pilot" else "main"
    ledger = [json.loads(x) for x in (RESULTS / f"c4_{which}_sessions.jsonl").read_text().splitlines()]
    faults = [r["key"] for r in ledger if not r.get("abort")
              and (r.get("delivered") is False or r.get("harness_pull_rc", 0) != 0)]
    scores = {json.loads(x)["key"]: json.loads(x)
              for x in (RESULTS / f"c4_{which}_scores.jsonl").read_text().splitlines()}
    rows = []
    for key, sc in sorted(scores.items()):
        raw = ROOT / f"{phase}-raw" / f"{key}-a{sc.get('attempt', 1)}"
        rec = json.loads((raw / "session.json").read_text())
        e = relocate(rec["env"], rec["path"])
        row = {"key": key, "arm": rec["arm"], "attempt": sc.get("attempt", 1)}
        if ARMS[rec["arm"]]["delivery"] == "pull":
            jl = sorted(raw.glob("t*.jsonl"))
            row.update(inspected(events(jl[-1], turns(e, rec["arm"])) if jl else []))
        if ARMS[rec["arm"]]["lease"]:
            logs = sorted((raw / "lease").glob("*.log.jsonl"))
            row.update(stop_block_causes(logs, e["contract"], (rec.get("change") or {}).get("changed", []),
                                         sc.get("agent_written_paths", [])))
            row["notice_causes"] = (sc.get("lease") or {}).get("notice_causes")
        rows.append(row)
    dest = RESULTS / f"c4_{which}_secondary.jsonl"
    dest.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    print(f"{len(rows)} rows -> {dest.name}; pull-conflict infrastructure faults in ledger: {len(faults)} {faults}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pilot")
