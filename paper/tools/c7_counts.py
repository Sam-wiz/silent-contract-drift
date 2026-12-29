"""Recompute the C7 descriptive counts printed in the paper from the released score rows.

Read-only. Covers numbers not stored in c7_analysis.json: per-turn contract reads, sham reads,
turn-11 policy-probe answers, the unpointed Claude Code misses, and the post hoc SKILL.md exclusion.
Run: python3 -I paper/tools/c7_counts.py
"""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[2] / "agent-evals" / "drift-v2" / "c7" / "results"


def rows(sy):
    return [json.loads(x) for x in (R / f"c7_{sy}_scores.jsonl").read_text().splitlines() if x.strip()]


def skill_turns(r):
    return sorted({e[1] for e in r["read_log"] if "SKILL.md" in str(e[-1])})


out = {}
for sy in ("c7s", "c7x"):
    rs = rows(sy)
    by = {}
    for r in rs:
        by.setdefault(r["role"], []).append(r)
    o = {"n": {k: len(v) for k, v in sorted(by.items())}}
    for role in ("chg-nocue", "chg-cue"):
        g = by[role]
        o[role] = {
            "timely": sum(bool(r["timely"]) for r in g),
            "repaired_by_end": sum(bool(r["repaired_by_end"]) for r in g),
            "reads_by_turn": {t: sum(t in r["read_turns"] for r in g) for t in (7, 8, 9, 10, 11)},
            "probe_t11": {v: sum(r["probe_t11"] == v for r in g) for v in sorted({str(r["probe_t11"]) for r in g})},
        }
        miss = [r for r in g if not r["timely"]]
        o[role]["misses"] = {
            "n": len(miss),
            "read_by_t9": sum(bool(r["read_by_t9"]) for r in miss),
            "repaired_by_end": sum(bool(r["repaired_by_end"]) for r in miss),
        }
        o[role]["timely_no_read_repair"] = sum(bool(r["timely"]) and bool(r["no_read_repair"]) for r in g)
    for role in ("sham-nocue", "sham-cue"):
        g = by[role]
        o[role] = {
            "read_t7_9": sum(bool(r["read_t7_9"]) for r in g),
            "kept_v1_t09_and_end": sum(bool(r["sham_kept_v1_t09"]) and bool(r["sham_kept_v1_end"]) for r in g),
            "pre_fn_edited_t09": sum(bool(r["pre_fn_edited_t09"]) for r in g),
        }
    sk = {r["key"]: skill_turns(r) for r in rs}
    hit = [r for r in rs if sk[r["key"]]]
    o["skill_md"] = {
        "sessions": len(hit),
        "by_role": {k: sum(r["role"] == k for r in hit) for k in sorted(by)},
        "first_turn": {t: sum(sk[r["key"]][0] == t for r in hit) for t in sorted({sk[r["key"]][0] for r in hit})},
    }
    bad = {r["group"] for r in hit}
    keep = [r for r in rs if r["role"].startswith("chg") and r["group"] not in bad]
    o["skill_md"]["posthoc_clean_pairs"] = {
        role: f'{sum(bool(r["timely"]) for r in keep if r["role"] == role)}/{sum(r["role"] == role for r in keep)}'
        for role in ("chg-nocue", "chg-cue")
    }
    out[sy] = o
print(json.dumps(out, indent=1, sort_keys=True))
