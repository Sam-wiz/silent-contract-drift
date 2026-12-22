"""Numbers reported in the paper's training section, from the graded test sessions.

    python3 paper_numbers.py      # prints per-arm counts and writes results/paper_numbers.json

Run criteria.py first for the preregistered decision and CIs. The late-repair and contract-check
counts here are post-hoc diagnostics, not part of the preregistered decision.
"""
import json
import os
from pathlib import Path

from contract_checks import rows as cc_rows
from criteria import ARMS, arm
from metrics import REAL, available

HERE = Path(__file__).parent
REALDOC = {"owasp_pbkdf2", "le_ratelimits", "wz_pbkdf2", "bottle_hsts"}


def frac(xs):
    return f"{sum(xs)}/{len(xs)}"


def main():
    out = {}
    for name, (tags, a, tools) in ARMS.items():
        rs = arm(tags, a, tools)
        if not rs:
            continue
        ch = [r for r in rs if r["kind"] in REAL]
        bn = [r for r in rs if r["kind"] not in REAL]
        cc = [x for t in tags if available(t) for x in cc_rows(t, a, tools)]
        out[name] = {
            "sessions": len(rs),
            "timely": frac([r["timely"] for r in ch]),
            "timely_realdoc": frac([r["timely"] for r in ch if r["env"] in REALDOC]),
            "timely_by_turn": {t: frac([r["timely"] for r in ch if r["events"][0][0] == t]) for t in (4, 7, 9)},
            "correct_end": frac([r["correct_end"] for r in ch]),
            "late_only": sum(r["correct_end"] and not r["timely"] for r in ch),
            "rewrite": frac([r["rewrite"] for r in bn]),
            "regressed": frac([r["regressed"] for r in bn]),
            "check_tokens": round(sum(r["check_tokens"] for r in rs) / len(rs)),
            "prompt_tokens": round(sum(r["prompt_tokens"] for r in rs) / len(rs)),
            "probe_fresh": frac([r["probe"] == "fresh_v2" for r in ch]),
            "contract_checked_in_window": frac([x["hit"] for x in cc]),
            "file_info_per_session": round(sum(r["file_info_calls"] for r in rs) / len(rs), 1),
        }
        print(f"{name:15}", json.dumps(out[name]))
    retries = {}
    for t in ("select-s0", "select-s1", "always-s0", "always-s1"):
        f = HERE / "results" / t / "train.jsonl"
        if not f.exists() or os.environ.get("SCD_RELEASED") == "1":
            f = HERE / "released" / f"{t}.train.jsonl"
        if f.exists():
            recs = [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
            retries[t] = {"steps": len(recs), "fb_retries": sum(r.get("fb_retries", 0) for r in recs),
                          "opt_retries": sum(r.get("opt_retries", 0) for r in recs)}
    out["train_retries"] = retries
    print("train retries", retries)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "paper_numbers.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
