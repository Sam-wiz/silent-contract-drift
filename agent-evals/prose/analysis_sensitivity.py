"""Offline sensitivity numbers cited by the paper (no model, no network; reads released files only).

    python3 analysis_sensitivity.py      -> results/sensitivity.json (and a printed summary)

1. Stale prose/markdown control sessions of Haiku, Luna and Sonnet (Phase 5): how many pass check.py.
2. Judge agreement (Cohen's kappa) in Phase 7 with and without the Phase-6 pilot trunk 99.
3. Open-weight first actions (decision-q8 / decision-g26) with and without the pilot history.
4. Qwen3 head patching on the billing hold-out (route-q8 / route-q32, top-10 heads) with and without the pilot.
5. Mean session cost by arm for Claude Code Haiku on the original environments (per-turn cost_usd).
"""
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
MECH = HERE.parent / "mech" / "results"
sys.path.insert(0, str(HERE))
import analysis7 as A7  # noqa: E402

PILOT = "-t99"
out = {}

# 1. stale prose/markdown control sessions passing check.py
rows = json.loads((HERE / "results" / "clean_rows.json").read_text())
PM = {"billing", "shipping", "retention", "billing_ind", "shipping_ind"}
sel = [r for r in rows if r["arm"] == "a" and r["model"] in ("Haiku", "Luna", "Sonnet") and r["env"] in PM]
stale = [r for r in sel if not r["fixed"]]
out["prose_md_control"] = {"n": len(sel), "repaired": sum(r["fixed"] for r in sel), "stale": len(stale),
                           "stale_check_pass": sum(bool(r["check"]) for r in stale),
                           "stale_check_fail_runs": [r["run"] for r in stale if not r["check"]]}
cc = [r for r in rows if r["arm"] == "a" and r["model"] != "Devin" and not r["fixed"]]
out["cc_codex_control_stale_check_pass"] = [sum(bool(r["check"]) for r in cc), len(cc)]

# 2. kappa with and without the pilot trunk
R7 = HERE / "results7"
cs = json.loads((R7 / "judge" / "sonnet.json").read_text())
co = json.loads((R7 / "judge" / "sol.json").read_text())
pilot_runs = set()
for f in R7.glob("p7-*.json"):
    r = json.loads(f.read_text())
    if r.get("trunk") in A7.PILOT_TRUNKS or A7.is_pilot(r["src"]):
        pilot_runs.add(r["run"])


def kappa(ids):
    res = {}
    for field in ("changed", "matches", "fix"):
        pairs = [(cs[i][field], co[i][field]) for i in ids]
        n = len(pairs)
        po = sum(a == b for a, b in pairs) / n
        cats = {a for a, _ in pairs} | {b for _, b in pairs}
        pe = sum((sum(a == c for a, _ in pairs) / n) * (sum(b == c for _, b in pairs) / n) for c in cats)
        res[field] = {"n": n, "agree": round(po, 4), "kappa": round((po - pe) / (1 - pe), 4)}
    return res


ids = sorted(set(cs) & set(co))
out["kappa"] = {"all": kappa(ids), "pilot_free": kappa([i for i in ids if i not in pilot_runs]),
                "pilot_replies": len([i for i in ids if i in pilot_runs])}

# 3. open-weight first actions
ow = {}
for name, f in (("qwen3-8b", "decision-q8.jsonl"), ("gemma-4-26b-a4b", "decision-g26.jsonl")):
    d = {}
    for line in (MECH / f).read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            d[r["id"]] = r
    res = {}
    for label, keep in (("all", lambda r: True), ("pilot_free", lambda r: not r["src"].endswith(PILOT))):
        cell = {}
        for v in ("a", "g", "e", "n"):
            s = [r for r in d.values() if r["variant"] == v and keep(r)]
            cell[v] = {"n": len(s), "reads_contract": sum(bool(r["reads_contract"]) for r in s),
                       "reads_readme": sum("README" in str(r.get("path")) for r in s)}
        res[label] = cell
    ow[name] = res
out["open_weight_first_action"] = ow
out["open_weight_note"] = "variants: a none, g notice naming the contract, e generic notice, n notice naming README"

# 4. head patching, billing hold-out (selection histories excluded), top-10 heads
heads = {}
SELECTION = set(json.loads((MECH / "route-q32-selection.json").read_text())["select_on"])  # same 2 histories for both models
out["head_selection_histories"] = sorted(SELECTION)
for name, f in (("qwen3-8b", "route-q8.jsonl"), ("qwen3-32b", "route-q32.jsonl")):
    rr = [json.loads(line) for line in (MECH / f).read_text().splitlines() if line.strip()]
    clean = defaultdict(dict)
    for r in rr:
        if r["kind"] == "clean":
            clean[r["src"]][r["variant"]] = r["ld"]
    res = {}
    for label, drop in (("all", False), ("pilot_free", True)):
        cell = {}
        for kind in ("combo", "knock"):
            xs = [r for r in rr if r["kind"] == kind and r.get("combo") == "top10" and r["src"].split("-")[1] == "billing"
                  and r["src"] not in SELECTION and not (drop and r["src"].endswith(PILOT))]
            fr, flips = [], 0
            for r in xs:
                g, e = clean[r["src"]]["g"], clean[r["src"]]["e"]
                if kind == "combo":
                    fr.append((r["ld"] - e) / (g - e))
                    flips += r["ld"] > 0
                else:
                    fr.append((g - r["ld"]) / (g - e))
                    flips += r["ld"] < 0
            cell["recovered_g_to_e" if kind == "combo" else "lost_e_to_g"] = {
                "n": len(xs), "mean_fraction": round(statistics.mean(fr), 3), "flips": flips}
        res[label] = cell
    heads[name] = res
out["head_patching_billing_holdout_top10"] = heads

# 5. Haiku mean session cost by arm (original environments, 12 turns with a logged cost)
cost = defaultdict(list)
for r in rows:
    if r["model"] != "Haiku" or r["grp"] != "orig":
        continue
    fs = sorted((HERE / "transcripts" / r["run"]).glob("t*.json"))
    cs_ = [json.loads(f.read_text()).get("cost_usd") for f in fs]
    if len(cs_) == 12 and all(c is not None for c in cs_):
        cost[r["arm"]].append(sum(cs_))
out["haiku_mean_session_cost_usd"] = {a: {"n": len(v), "mean": round(statistics.mean(v), 3)} for a, v in sorted(cost.items())}

(HERE / "results" / "sensitivity.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
