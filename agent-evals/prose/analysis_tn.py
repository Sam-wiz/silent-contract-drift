"""Summarize the timing x naming forks (drive_tn.py) -> results_tn/summary.json and a table."""
import glob
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from analysis7 import fisher  # noqa: E402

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
(HERE / "results_tn" / "summary.json").write_text(json.dumps(out, indent=1))
