"""AMENDMENT_03b scorer. Runs the frozen AMENDMENT_03 scorer unchanged, then adds:
(A) the claude-sonnet-5-5 anchor (cell Z55i) on the private environments, and
(B) the per-environment rule. Writes results/amend3b_summary.json.
"""
import json
from pathlib import Path

import score_amend3 as s3

HERE = Path(__file__).resolve().parent
ANCHOR_MODEL = "claude-sonnet-5-5"


def anchor_reading(k, n):
    if n < 4:
        return f"anchor incomplete: {n}/4 valid; report counts, flag the primary reading"
    if k >= 3:
        return "envs too easy: primary reading downgraded to uninformative"
    if k <= 1:
        return "anchor passes: primary reading stands as frozen"
    return "anchor 2/4: report and flag the primary reading"


def decide(anchor_reading_text, fam, prim):
    """(B) per-env rule and (A) anchor downgrade. fam: {family: [timely, valid]}."""
    counts = sorted(fam.values())
    env_dependent = (len(counts) == 2 and all(n == 8 for _, n in counts)
                     and any(a >= 7 for a, _ in counts) and any(a <= 3 for a, _ in counts))
    if anchor_reading_text.startswith("envs too easy"):
        final = "uninformative (anchor >= 3/4)"
    elif env_dependent:
        final = f"env-dependent (pooled: {prim})"
    else:
        final = prim
    if anchor_reading_text.startswith(("anchor 2/4", "anchor incomplete")):
        final += " [flagged: " + anchor_reading_text + "]"
    return env_dependent, final


def main():
    s3.main()  # frozen AMENDMENT_03 summary, untouched
    a3 = json.loads((HERE / "results" / "amend3_summary.json").read_text())
    s3.MODEL_ID = ANCHOR_MODEL
    rows = [s3.row(p) for p in sorted((HERE / "results").glob("*-a-c3Z55i-r*.run.json"))]
    valid = [r for r in rows if r.get("valid")]
    k = sum(bool(r.get("timely")) for r in valid)
    anchor = {"assigned": len(rows), "valid": len(valid), "pin_fail": sum(r.get("pin_ok") is False for r in rows),
              "timely": k, "stale_passes_own_checks": sum(bool(r.get("stale_passes_own_checks")) for r in valid),
              "reread_strict_t7_9": sum(bool(r.get("reread_strict_t7_9")) for r in valid),
              "reading": anchor_reading(k, len(valid))}
    fam = {}
    for r in a3["rows"]:
        if r.get("cond") in s3.CHANGE and r.get("valid"):
            f = fam.setdefault(r["family"], [0, 0])
            f[0] += bool(r.get("timely"))
            f[1] += 1
    env_dependent, final = decide(anchor["reading"], fam, a3["primary"]["reading"])
    out = {"anchor_rows": rows, "anchor": anchor,
           "primary_per_env": {f: f"{a}/{n}" for f, (a, n) in fam.items()},
           "env_dependent": env_dependent, "primary_pooled": a3["primary"], "final_reading": final}
    (HERE / "results" / "amend3b_summary.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: v for k, v in out.items() if k != "anchor_rows"}, indent=1))


if __name__ == "__main__":
    main()
