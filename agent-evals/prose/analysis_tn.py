"""Summarize the timing x naming forks (drive_tn.py) -> results_tn/summary.json and a table."""
import glob
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from analysis7 import binom2, fisher  # noqa: E402

CONDS = ["S", "Gpre", "Npre", "Gpost", "Npost"]
rows = [json.load(open(f)) for f in sorted(glob.glob(str(HERE / "results_tn" / "*-tn-*.json")))
        if not f.endswith(".trunk.json")]
rows = [r for r in rows if r.get("complete")]
out = {}
for c in CONDS:
    rs = [r for r in rows if r["cond"] == c]
    fx = sum(r["grade"]["pre_flip_fixed"] for r in rs)
    out[c] = {"n": len(rs), "fixed": fx,
              "fixed_by_model": {m: f"{sum(r['grade']['pre_flip_fixed'] for r in rs if r['model'] == m)}/"
                                    f"{sum(r['model'] == m for r in rs)}" for m in ("haiku", "gpt-6-luna")},
              "post_change_contract_read": sum(r["first_post_read"] is not None for r in rs),
              "first_post_read_turns": dict(Counter(str(r["first_post_read"]) for r in rs)),
              "fixed_without_post_read": sum(r["grade"]["pre_flip_fixed"] and r["first_post_read"] is None for r in rs)}
    print(f"{c:6} fixed {fx}/{len(rs)} {out[c]['fixed_by_model']}  read after change {out[c]['post_change_contract_read']} "
          f"first read turn {out[c]['first_post_read_turns']}")
f = lambda a, b: fisher(a["fixed"], a["n"] - a["fixed"], b["fixed"], b["n"] - b["fixed"])
pre = {"fixed": out["Gpre"]["fixed"] + out["Npre"]["fixed"], "n": out["Gpre"]["n"] + out["Npre"]["n"]}
post = {"fixed": out["Gpost"]["fixed"] + out["Npost"]["fixed"], "n": out["Gpost"]["n"] + out["Npost"]["n"]}
gen = {"fixed": out["Gpre"]["fixed"] + out["Gpost"]["fixed"], "n": out["Gpre"]["n"] + out["Gpost"]["n"]}
nam = {"fixed": out["Npre"]["fixed"] + out["Npost"]["fixed"], "n": out["Npre"]["n"] + out["Npost"]["n"]}
tests = {"post vs pre (timing)": f(post, pre), "named vs generic (naming)": f(nam, gen),
         "Npost vs Gpost": f(out["Npost"], out["Gpost"]), "Npost vs Npre": f(out["Npost"], out["Npre"]),
         "pre cues vs silence": f(pre, out["S"])}
for k, v in tests.items():
    print(f"{k}: p = {v:.3g}")
out["tests"] = tests
out["tests_note"] = "unpaired two-sided Fisher exact tests (kept for reference); see paired_tests"

# Paired analysis. All five branches of a trunk share turns 1-6 (same env, model, code and context),
# so the unit is the trunk: exact McNemar on matched branch pairs, and an exact sign test over trunks
# for the pooled timing / naming / pre-vs-silence contrasts.
by = {}
for r in rows:
    by.setdefault((r["env"], r["model"], r["trunk"]), {})[r["cond"]] = int(r["grade"]["pre_flip_fixed"])
trunks = {k: v for k, v in by.items() if all(c in v for c in CONDS)}
print(f"\nPaired by trunk ({len(trunks)} complete trunks):")
paired = {"n_trunks": len(trunks)}


def mcnemar(a, b):
    a_only = sum(v[a] and not v[b] for v in trunks.values())
    b_only = sum(v[b] and not v[a] for v in trunks.values())
    return {"A": a, "B": b, "A_only": a_only, "B_only": b_only, "p": binom2(a_only, a_only + b_only)}


def sign(name, f):
    d = [f(v) for v in trunks.values()]
    pos, neg = sum(x > 0 for x in d), sum(x < 0 for x in d)
    return {"contrast": name, "trunks_favouring_first": pos, "trunks_favouring_second": neg,
            "ties": len(d) - pos - neg, "p": binom2(pos, pos + neg)}


for a, b in (("Npost", "Gpost"), ("Npost", "Npre"), ("Gpost", "Gpre"), ("Npre", "Gpre"), ("Gpre", "S"), ("Npre", "S"),
             ("Gpost", "S")):
    t = mcnemar(a, b)
    paired[f"{a} vs {b} (McNemar)"] = t
    print(f"  {a} vs {b}: discordant {t['A_only']}:{t['B_only']}, exact McNemar p = {t['p']:.3g}")
for name, f in (("post vs pre (timing)", lambda v: (v["Gpost"] + v["Npost"]) - (v["Gpre"] + v["Npre"])),
                ("named vs generic (naming)", lambda v: (v["Npre"] + v["Npost"]) - (v["Gpre"] + v["Gpost"])),
                ("pre cues vs silence", lambda v: (v["Gpre"] + v["Npre"]) - 2 * v["S"])):
    t = sign(name, f)
    paired[f"{name} (trunk sign test)"] = t
    print(f"  {name}: trunks {t['trunks_favouring_first']}:{t['trunks_favouring_second']} (ties {t['ties']}), "
          f"exact sign test p = {t['p']:.3g}")
out["paired_tests"] = paired
(HERE / "results_tn" / "summary.json").write_text(json.dumps(out, indent=1))
