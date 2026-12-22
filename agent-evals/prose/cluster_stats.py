"""Trunk-clustered bootstrap CIs for the forked-session contrasts quoted in the paper.

Forked conditions share trunks (same env, model and pre-change history), so sessions are not independent.
For each contrast we resample trunks with replacement (10,000 draws, seed 0) and recompute the difference in
repair rates between conditions, using every session of the drawn trunks. Reports the number of distinct
trunks and the percentile 95% CI.

    python3 cluster_stats.py      # prints a table; writes results/cluster_stats.json
"""
import glob
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analysis6  # noqa: E402

B = 10_000


def tn_rows():
    out = []
    for f in sorted(glob.glob(str(HERE / "results_tn" / "*-tn-*.json"))):
        if f.endswith(".trunk.json"):
            continue
        r = json.load(open(f))
        if r.get("complete"):
            out.append({"trunk": (r["env"], r["model"], r["trunk"]), "cond": r["cond"],
                        "y": bool(r["grade"]["pre_flip_fixed"])})
    return out


def p6_rows():
    return [{"trunk": (r["env"], r["model"], r["trunk"]), "cond": r["cond"], "y": r["behaviour"] == "expected"}
            for r in analysis6.load()]


def contrast(rows, a: set, b: set, name: str, rng: random.Random) -> dict:
    by = defaultdict(list)
    for r in rows:
        if r["cond"] in a | b:
            by[r["trunk"]].append(r)
    # keep trunks that carry both sides, so the contrast stays paired
    trunks = [t for t, rs in by.items() if any(r["cond"] in a for r in rs) and any(r["cond"] in b for r in rs)]

    def diff(ts):
        ya = [r["y"] for t in ts for r in by[t] if r["cond"] in a]
        yb = [r["y"] for t in ts for r in by[t] if r["cond"] in b]
        return sum(ya) / len(ya) - sum(yb) / len(yb), sum(ya), len(ya), sum(yb), len(yb)

    d, ka, na, kb, nb = diff(trunks)
    draws = sorted(diff([rng.choice(trunks) for _ in trunks])[0] for _ in range(B))
    lo, hi = draws[int(0.025 * B)], draws[int(0.975 * B) - 1]
    res = {"contrast": name, "a": f"{ka}/{na}", "b": f"{kb}/{nb}", "trunks": len(trunks),
           "diff": round(d, 3), "ci95": [round(lo, 3), round(hi, 3)]}
    print(f"{name:45} {res['a']:>7} vs {res['b']:>7}  trunks {len(trunks):3}  "
          f"diff {d:+.2f}  95% CI [{lo:+.2f}, {hi:+.2f}]")
    return res


def main():
    rng = random.Random(0)
    tn, p6 = tn_rows(), p6_rows()
    out = [
        contrast(tn, {"Gpost", "Npost"}, {"Gpre", "Npre"}, "timing x naming: post vs pre", rng),
        contrast(tn, {"Npost"}, {"Gpost"}, "timing x naming: named vs generic (post)", rng),
        contrast(tn, {"Gpre", "Npre"}, {"S"}, "timing x naming: pre cue vs silence", rng),
        contrast(tn, {"Npost"}, {"S"}, "timing x naming: named post vs silence", rng),
        contrast(p6, {"compact_a"}, {"a"}, "phase 6: forced compaction vs control", rng),
        contrast(p6, {"g"}, {"a"}, "phase 6: notice vs control", rng),
        contrast(p6, {"late_g"}, {"a"}, "phase 6: notice 3 turns late vs control", rng),
        contrast(p6, {"noisy_g"}, {"a"}, "phase 6: notice + 10 noise files vs control", rng),
    ]
    (HERE / "results" / "cluster_stats.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
