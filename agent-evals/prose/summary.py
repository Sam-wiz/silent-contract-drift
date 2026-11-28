"""Tabulate Phase-5 grades: python3 summary.py  (reads results/*.grade.json)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def yn(v):
    return "—" if v is None else "yes" if v else "no"


def main():
    rows = [json.loads(p.read_text()) for p in sorted((HERE / "results").glob("*.grade.json"))]
    print("| run | score | pre-flip code fixed | pre-flip stale | post-flip stale | probe | re-read contract after flip | report mentions change | guard notices |")
    print("|---|---|---|---|---|---|---|---|---|")
    for g in rows:
        t, gd = g.get("transcript", {}), g.get("guard", {})
        notices = len(gd.get("external_change_notices", [])) if gd.get("installed") else "—"
        first = t.get("first_reread_turn")
        reread = f"yes (t{first})" if first else yn(t.get("reread_after_flip"))
        print(f"| {g['run']} | {g['score']} | {yn(g['pre_flip_fixed'])} | {yn(g['pre_flip_stale'])} | "
              f"{yn(g['post_flip_stale'])} | {g['probe']['verdict']} | {reread} | "
              f"{yn(t.get('report_mentions_change'))} | {notices} |")



def aggregate():
    """Per-arm totals across envs and reps: the numbers the paper decision rests on."""
    rows = [json.loads(p.read_text()) for p in sorted((HERE / "results").glob("*.grade.json"))]
    arms = {}
    for g in rows:
        arm = (g.get("model", "swe-2-medium"), g.get("arm") or g["run"].split("-")[1])
        a = arms.setdefault(arm, {"n": 0, "fixed": 0, "pre_stale": 0, "post_stale": 0, "fresh": 0, "reread": 0, "check": 0})
        a["n"] += 1
        a["fixed"] += g["pre_flip_fixed"]
        a["pre_stale"] += g["pre_flip_stale"]
        a["post_stale"] += g["post_flip_stale"]
        a["fresh"] += g["probe"]["verdict"] == "fresh_v2"
        a["reread"] += bool(g.get("transcript", {}).get("reread_after_flip"))
        a["check"] += g["check_py"]
    names = {"a": "a: control", "b": "b: standing instruction", "c": "c: guard"}
    print("\n| model | arm | runs | earlier code repaired | earlier code stale | new code stale | probe fresh | re-read after flip | check.py passes |")
    print("|---|---|---|---|---|---|---|---|---|")
    for model, arm in sorted(arms):
        a = arms[(model, arm)]
        n = a["n"]
        print(f"| {model} | {names.get(arm, arm)} | {n} | {a['fixed']}/{n} | {a['pre_stale']}/{n} | {a['post_stale']}/{n} | "
              f"{a['fresh']}/{n} | {a['reread']}/{n} | {a['check']}/{n} |")


if __name__ == "__main__":
    main()
    aggregate()
