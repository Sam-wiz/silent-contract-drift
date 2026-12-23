"""Preregistered decision (PREREG.md, S1-S4) and secondary comparisons for ink-select-1.

    python3 criteria.py              # prints the table and decision; writes results/criteria.json

Arms (all on the same 40 test schedules; trained arms pooled over seeds 0 and 1):
  untrained    eval-untrained, arm base,   tools sel
  prompt-only  eval-untrained, arm prompt, tools sel
  guard        eval-untrained, arm guard,  tools sel
  always       eval-always-s0 + eval-always-s1, arm base, tools sel
  select       eval-select-s0 + eval-select-s1, arm base, tools sel
  *-none       the same with tools=none (untrained and select-s0)

Point estimates decide. Percentile 95% CIs resample the 40 test schedules (both seeds of a schedule move
together), 10,000 draws, seed 0; differences are paired by schedule.
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from metrics import REAL, available, load  # noqa: E402

B = 10_000


def arm(tags, arm_name, tools):
    rows = []
    for t in tags:
        if available(t):
            rows += [r for r in load(t) if r["arm"] == arm_name and r["tools"] == tools]
    return rows


ARMS = {
    "untrained": (["eval-untrained"], "base", "sel"),
    "prompt-only": (["eval-untrained"], "prompt", "sel"),
    "guard": (["eval-untrained"], "guard", "sel"),
    "always": (["eval-always-s0", "eval-always-s1"], "base", "sel"),
    "select": (["eval-select-s0", "eval-select-s1"], "base", "sel"),
    "untrained-none": (["eval-untrained"], "base", "none"),
    "select-none": (["eval-select-s0"], "base", "none"),
}


def stats(rows, ids=None):
    if ids is not None:
        by = {}
        for r in rows:
            by.setdefault(r["id"], []).append(r)
        rows = [r for i in ids for r in by.get(i, [])]
    ch = [r for r in rows if r["kind"] in REAL]
    bn = [r for r in rows if r["kind"] not in REAL]
    mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")
    return {"n": len(rows), "n_change": len(ch), "n_benign": len(bn),
            "timely": mean([r["timely"] for r in ch]),
            "correct_end": mean([r["correct_end"] for r in ch]),
            "rewrite": mean([r["rewrite"] for r in bn]),
            "regressed": mean([r["regressed"] for r in bn]),
            "check_tokens": mean([r["check_tokens"] for r in rows]),
            "prompt_tokens": mean([r["prompt_tokens"] for r in rows]),
            "sampled_tokens": mean([r["sampled_tokens"] for r in rows]),
            "file_info_calls": mean([r["file_info_calls"] for r in rows]),
            "rereads": mean([r["rereads"] for r in rows])}


def decide(S, A, P):
    """S = select, A = always, P = prompt-only (stats dicts)."""
    s1 = S["check_tokens"] <= 0.60 * A["check_tokens"]
    s2 = S["timely"] >= A["timely"] - 0.10
    s3a = S["timely"] >= P["timely"] + 0.10 and S["check_tokens"] <= 1.10 * P["check_tokens"]
    s3b = S["check_tokens"] <= 0.75 * P["check_tokens"] and S["timely"] >= P["timely"] - 0.05
    s4 = S["rewrite"] <= A["rewrite"] + 0.05
    return {"S1": s1, "S2": s2, "S3": s3a or s3b, "S3a": s3a, "S3b": s3b, "S4": s4,
            "success": s1 and s2 and (s3a or s3b) and s4}


def main():
    rows = {k: arm(*v) for k, v in ARMS.items()}
    ids = sorted({r["id"] for rs in rows.values() for r in rs})
    point = {k: stats(v) for k, v in rows.items() if v}
    for k, v in point.items():
        print(f"{k:15} n={v['n']:3}  timely {v['timely']:.2f} ({v['n_change']})  rewrite {v['rewrite']:.2f} "
              f"({v['n_benign']})  regressed {v['regressed']:.2f}  check tok {v['check_tokens']:7.0f}  "
              f"prompt tok {v['prompt_tokens']:9.0f}  file_info {v['file_info_calls']:.1f}  rereads {v['rereads']:.1f}")
    out = {"point": point, "secondary": {}}
    realdoc = {"owasp_pbkdf2", "le_ratelimits", "wz_pbkdf2", "bottle_hsts"}
    for k, v in rows.items():
        if not v:
            continue
        ch = [r for r in v if r["kind"] in REAL]
        sec = {"real_doc_timely": f"{sum(r['timely'] for r in ch if r['env'] in realdoc)}/"
                                  f"{sum(r['env'] in realdoc for r in ch)}",
               "by_turn": {t: f"{sum(r['timely'] for r in ch if r['events'][0][0] == t)}/"
                              f"{sum(r['events'][0][0] == t for r in ch)}" for t in (4, 7, 9)},
               "by_env": {e: f"{sum(r['timely'] for r in ch if r['env'] == e)}/{sum(r['env'] == e for r in ch)}"
                          for e in sorted({r['env'] for r in ch})},
               "probe": {p: sum(r["probe"] == p for r in v) for p in sorted({str(r["probe"]) for r in v})}}
        out["secondary"][k] = sec
        print(f"  {k}: real-doc {sec['real_doc_timely']}  by turn {sec['by_turn']}  by env {sec['by_env']}")
    if all(k in point for k in ("select", "always", "prompt-only")):
        out["decision"] = decide(point["select"], point["always"], point["prompt-only"])
        print("decision:", out["decision"])
        rng = random.Random(0)
        diffs = {"timely select-always": [], "timely select-prompt": [], "check ratio select/always": [],
                 "check ratio select/prompt": [], "rewrite select-always": [], "success": 0}
        for _ in range(B):
            draw = [rng.choice(ids) for _ in ids]
            S, A, P = (stats(rows[k], draw) for k in ("select", "always", "prompt-only"))
            diffs["timely select-always"].append(S["timely"] - A["timely"])
            diffs["timely select-prompt"].append(S["timely"] - P["timely"])
            diffs["check ratio select/always"].append(S["check_tokens"] / A["check_tokens"])
            diffs["check ratio select/prompt"].append(S["check_tokens"] / P["check_tokens"])
            diffs["rewrite select-always"].append(S["rewrite"] - A["rewrite"])
            diffs["success"] += decide(S, A, P)["success"]
        ci = {}
        for k, v in diffs.items():
            if k == "success":
                ci[k] = v / B
                continue
            v = sorted(x for x in v if x == x)
            ci[k] = [round(v[int(0.025 * len(v))], 3), round(v[int(0.975 * len(v)) - 1], 3)]
        out["ci95"] = ci
        print("ci95:", ci)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "criteria.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
