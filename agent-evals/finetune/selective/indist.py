"""Post-hoc (not preregistered): in-distribution behaviour of the selective students.

Keep-best rounds ran each student, without instruction, on fresh training-split schedules
(seen environments, change turns 3/5/6/8). Round 1 = student after distillation only;
round 2 = after one keep-best round. Compared with the teachers on the training split.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metrics import REAL, score  # noqa: E402

RES = Path(__file__).resolve().parent / "results"


def summ(tag):
    logs = [json.loads(p.read_text()) for p in sorted((RES / tag).glob("*.json"))]
    logs = [lg for lg in logs if lg.get("complete")]
    rows = [score(lg) for lg in logs]
    real = [r for r in rows if r["kind"] in REAL]
    other = [r for r in rows if r["kind"] not in REAL]
    by_turn = defaultdict(lambda: [0, 0])
    for lg, r in zip(logs, rows):
        if r["kind"] in REAL:
            t = min(k for k, _ in lg["sched"]["events"])
            by_turn[t][0] += r["timely"]
            by_turn[t][1] += 1
    return {
        "n": len(rows),
        "timely": [sum(r["timely"] for r in real), len(real)],
        "correct_end": [sum(r["correct_end"] for r in real), len(real)],
        "rewrite": [sum(r["rewrite"] for r in other), len(other)],
        "check_tokens": round(sum(r["check_tokens"] for r in rows) / max(len(rows), 1)),
        "timely_by_turn": {k: v for k, v in sorted(by_turn.items())},
    }


out = {t: summ(t) for t in ["teacher-every", "teacher-always", "select-s0-round1", "select-s0-round2",
                             "select-s1-round1", "select-s1-round2", "posthoc-always-s0-indist", "posthoc-select-s0-round1", "posthoc-select-s0-round2"] if (RES / t).exists()}
for k, v in out.items():
    print(k, json.dumps(v))
(RES / "indist.json").write_text(json.dumps(out, indent=1))
