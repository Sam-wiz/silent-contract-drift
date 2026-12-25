"""C4 Amendment 02 (a): pull-conflict rerun.

A completed session whose change was not delivered (delivered is False, or harness_pull_rc != 0)
is an infrastructure fault. Rerun it once from scratch as attempt 2 with the frozen c4_drive.session,
append the record to the same ledger with "pull_conflict_rerun": true, and never retry again.
The scorer uses the latest non-aborted attempt. Reported as a count in the results.

Usage: python3 c4_pullrerun.py main [--dry]
"""
import json
import sys

from c4_drive import RESULTS, plan, session


def main(which: str, dry: bool) -> None:
    ledger = RESULTS / f"c4_{which}_sessions.jsonl"
    recs = [json.loads(x) for x in ledger.read_text().splitlines()]
    by = {}
    for r in recs:
        by.setdefault(r["key"], []).append(r)
    todo = [k for k, rs in by.items()
            if not rs[-1].get("abort") and len(rs) == 1
            and (rs[-1].get("delivered") is False or rs[-1].get("harness_pull_rc", 0) != 0)]
    print(f"pull-conflict faults eligible for one rerun: {len(todo)} {todo}")
    if dry:
        return
    specs = {s["key"]: s for s in plan(which)}
    for k in todo:
        rec = session(dict(specs[k], attempt=2))
        rec["pull_conflict_rerun"] = True
        with ledger.open("a") as f:
            f.write(json.dumps({x: v for x, v in rec.items() if x != "noise"}) + "\n")
        print(k, "a2:", "abort=", rec.get("abort"), "delivered=", rec.get("delivered"), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], "--dry" in sys.argv)
