"""AMENDMENT_02 scorer: applies the frozen score.score_b to the C3-X runs. Writes results/amend2_summary.json."""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score  # noqa: E402  (frozen; sets DRIFT_PROJECTS default and sys.path)

sys.path.insert(0, str(HERE.parent / "prose"))
import grade  # noqa: E402
import timely  # noqa: E402,F401  (prose/timely.py, as grade)
assert grade.__file__.endswith("prose/grade.py"), grade.__file__

PIN = {"X55n": "claude-sonnet-5-5", "X56o": "claude-sonnet-5-6", "X55o": "claude-sonnet-5-5"}


def models_used(run):
    """Model ids on every assistant message of the session (synthetic placeholders excluded)."""
    c = collections.Counter()
    for line in open(HERE / "transcripts" / run / "t12.jsonl"):
        e = json.loads(line)
        if e.get("type") == "assistant":
            m = e.get("message", {}).get("model")
            if m and m != "<synthetic>":
                c[m] += 1
    return dict(c)


READ = {"X55n": lambda k: "model" if k <= 2 else ("CLI or harness" if k >= 7 else "mixed")}


def main():
    rows = [score.score_b(p) for p in sorted((HERE / "results").glob("*-a-c3X*.run.json"))]
    for r in rows:
        if r.get("valid"):
            r["models_used"] = models_used(r["run"])
            r["pin_ok"] = set(r["models_used"]) == {PIN[r["cond"]]}
            r["valid"] = r["pin_ok"]   # AMENDMENT_02 gate: a session that used any other model is invalid
    cells = collections.defaultdict(collections.Counter)
    for r in rows:
        c = cells[r["cond"]]
        c["assigned"] += 1
        c["valid"] += bool(r.get("valid"))
        c["pin_fail"] += r.get("pin_ok") is False
        for k in ("timely", "stale_passes_own_checks", "note_contract_any"):
            c[k] += bool(r.get(k)) and bool(r.get("valid"))
        c["reread_t7_9"] += bool(set(r.get("contract_reread_turns") or []) & {7, 8, 9})
    out = {"rows": rows, "cells": {k: dict(v) for k, v in cells.items()}}
    if "X55n" in cells:
        x = cells["X55n"]
        out["reading_X55n"] = ("STOP: model pin failed" if x["pin_fail"] else READ["X55n"](x["timely"]))
    (HERE / "results" / "amend2_summary.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out["cells"], indent=1), out.get("reading_X55n"))


if __name__ == "__main__":
    main()
