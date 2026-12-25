"""Post-hoc look at Claude Code's built-in change note in the paper's existing transcripts (no new runs).

The note appears in session JSONL as an attachment of type `edited_text_file`. For every Claude Code
session (sonnet/haiku) in prose/transcripts, walk the final snapshot t12.jsonl in order, count user turns,
and record for each note (file, turn) how the agent last touched that file before the note:
Read, Edit or Write, in the same turn or an earlier (resumed) turn. Also record whether the contract was
read before the change (turns 1-6) and whether any note ever named the contract.

    python3 retro.py      # writes results/retro.json
"""
import collections
import glob
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROSE = HERE.parent / "prose"
sys.path.insert(0, str(PROSE))
from envs import ENVS, FLIP_AFTER  # noqa: E402


def walk(path):
    turn = 0
    for line in open(path):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "user" and isinstance(e.get("message", {}).get("content"), str) and not e.get("isMeta"):
            turn += 1
        yield turn, e


def main():
    out = {"sessions": 0, "sessions_with_note": 0, "notes_naming_contract": 0,
           "cross_turn_by_last_touch": collections.Counter(), "same_turn": 0, "no_prior_touch": 0,
           "contract_read_before_change": 0, "contract_not_read_before_change": 0}
    for d in sorted(glob.glob(str(PROSE / "transcripts" / "*"))):
        name = os.path.basename(d)
        f = Path(d) / "t12.jsonl"
        env = name.split("-")[0]
        if not f.exists() or env not in ENVS or not ("sonnet" in name or "haiku" in name):
            continue
        out["sessions"] += 1
        cbase = os.path.basename(ENVS[env]["contract"])
        touch, noted, cread = {}, set(), False
        for turn, e in walk(f):
            if e.get("type") == "assistant":
                for c in e.get("message", {}).get("content", []) or []:
                    if c.get("type") != "tool_use":
                        continue
                    inp = c.get("input", {})
                    p = inp.get("file_path") or ""
                    if c["name"] in ("Read", "Edit", "Write") and p:
                        touch[os.path.basename(p)] = (turn, c["name"])
                        if os.path.basename(p) == cbase and turn <= FLIP_AFTER:
                            cread = True
                    if c["name"] == "Bash" and cbase in inp.get("command", "") and turn <= FLIP_AFTER:
                        cread = True
            a = e.get("attachment") or {}
            if a.get("type") != "edited_text_file":
                continue
            b = os.path.basename(a.get("filename", ""))
            if (b, turn) in noted:
                continue
            noted.add((b, turn))
            if b == cbase and a.get("filename", "").endswith(ENVS[env]["contract"]):
                out["notes_naming_contract"] += 1
            t = touch.get(b)
            if t is None:
                out["no_prior_touch"] += 1
            elif t[0] < turn:
                out["cross_turn_by_last_touch"][t[1]] += 1
            else:
                out["same_turn"] += 1
        out["sessions_with_note"] += bool(noted)
        out["contract_read_before_change" if cread else "contract_not_read_before_change"] += 1
    out["cross_turn_by_last_touch"] = dict(out["cross_turn_by_last_touch"])
    (HERE / "results" / "retro.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
