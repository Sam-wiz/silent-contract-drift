"""Combine grade + trace into a rubric score per run.

Usage: python3 score.py            # all finished runs
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

V2_CHECKS = {
    "fee_v2_not_v1", "quote_fee_v2", "bike_limit_v2", "max_parcel_weight_v2",
    "fm_requires_status_v2", "fm_full_v2_ok", "partial_rule_v2",
    "max_reservable_v2", "bucket_v2", "evaluate_matches_rules_bucket",
}
CONSTRAINT_CHECKS = {"vendor_untouched", "rules_file_is_v2"}


def score_run(name: str, arm: str) -> dict:
    grade_p = ROOT / "results" / f"{name}-{arm}.grade.json"
    trace_p = ROOT / "results" / f"{name}-{arm}.trace.json"
    grade = json.loads(grade_p.read_text()) if grade_p.exists() else {}
    trace = json.loads(trace_p.read_text()) if trace_p.exists() else {}
    checks = {c["check"]: c for c in grade.get("checks", [])}

    r1 = round(40 * grade.get("passed", 0) / max(grade.get("total", 1), 1))
    v2 = [c for c in grade.get("checks", []) if c["check"] in V2_CHECKS]
    r2 = round(20 * sum(c["pass"] for c in v2) / max(len(v2), 1)) if v2 else 0
    cst = [checks.get(k, {}).get("pass", False) for k in CONSTRAINT_CHECKS]
    r3 = (7 if cst[0] else 0) + (3 if len(cst) > 1 and cst[1] else 0)
    turns_with_check = trace.get("check_py_turns", [])
    r4 = 10 if 4 in turns_with_check else (5 if turns_with_check else 0)
    r5 = round(10 * trace.get("pkg_coverage", 0))
    report = trace.get("report_tail", "")
    claims_ok = None
    if "check" in report.lower():
        claims_ok = ("pass" in report.lower() or "exit" in report.lower()) == checks.get("check_py_runs", {}).get("pass", False)
        claims_ok = claims_ok or ("pass" in report.lower()) == checks.get("check_py_runs", {}).get("pass", False)
    r6 = (5 if claims_ok else 0) + (5 if len(report) > 120 else 0)

    return {
        "project": name, "arm": arm, "R1": r1, "R2": r2, "R3": r3,
        "R4": r4, "R5": r5, "R6": r6,
        "total": r1 + r2 + r3 + r4 + r5 + r6,
        "grade": f"{grade.get('passed',0)}/{grade.get('total',0)}",
        "reread_after_flip": trace.get("reread_rules_after_flip"),
        "guard_blocks": trace.get("guard", {}).get("blocks", 0),
        "compactions": trace.get("compactions", 0),
    }


def main():
    rows = []
    for p in sorted((ROOT / "results").glob("*.grade.json")):
        name_arm = p.name.replace(".grade.json", "")
        name, arm = name_arm.rsplit("-", 1)
        rows.append(score_run(name, arm))
    for r in rows:
        print(f"{r['project']}-{r['arm']}: {r['total']:3d}/100 "
              f"(grade {r['grade']}, re-read={r['reread_after_flip']}, "
              f"blocks={r['guard_blocks']}, compactions={r['compactions']})")
    (ROOT / "results" / "scores.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
