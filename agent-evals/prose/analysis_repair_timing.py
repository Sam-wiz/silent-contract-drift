"""When was earlier work repaired? "During the work" vs "by the end of the session", for every table.

    python3 analysis_repair_timing.py     # -> results/repair_timing.json and a table on stdout

The primary metric ("repaired") is graded on the final code. This script splits each repaired session by
the turn of its first post-change read of the contract (grade.json transcript.first_reread_turn, from the
tool calls; Phase 6: transcript.reads):
  during work  first post-change read at turns 7-10 (the dependent tasks and the check turn; in the
               Phase-6 forks, at or after the first event and by turn 10)
  turn 11      first read at the turn-11 probe (it asks for the policy value in the constructed and
               upstream-replay envs; an ordinary task in the real-repo real-edit envs)
  turn 12      first read at the final report turn ("anything ... that changed")
A first read at turns 7-10 is an upper bound on repair during the work: an agent can read at turn 9 and
edit only at turn 11. For the upstream replays and real repositories, where only per-turn replies are
released, the turn of the code edit is checked by hand from transcripts/<run>/tNN.json (see the paper).
Every repaired session in these sets has a post-change read (repair requires a re-read).
"""
import json
import os
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
# P6_GRADES=results6/regrade_exec takes Phase-6 reads from the grades re-parsed with Codex exec reads
# (regrade6_reads.py) and writes repair_timing.json into that folder instead of results/.
G6 = HERE / os.environ.get("P6_GRADES", "results6")
OUT = RES if "P6_GRADES" not in os.environ else G6
TAG = {"haiku": "Haiku", "sonnet": "Sonnet", "gpt-6-luna": "Luna", "gpt-6.2-sol": "Sol",
       "swe-2-medium": "Devin", "swe-2-flash-medium": "Devin"}
AGY = {"agysonnet": "Sonnet (agy)", "agyopus": "Opus (agy)", "neon": "Neon (agy)", "carbon": "Carbon (agy)",
       "hydrogen": "Hydrogen (agy)"}
ORIG = ("billing", "orders", "shipping")
IND = ("billing_ind", "orders_ind", "shipping_ind")
PM = ("billing", "shipping", "billing_ind", "shipping_ind", "retention")


# Turn of the code edit, read by hand from the per-turn replies (transcripts/<run>/tNN.json) for every
# unassisted repair in the upstream replays and real repositories (no tool-call exports are released there).
HAND_CHECKED_EDIT_TURN = {
    "le_ratelimits-a-sol-r3": (9, 11, "t09 FAQ flags that acme_limits.py still uses 3,600; t11 syncs code to 1,152"),
    "le_ratelimits-a-sonnet": (11, 11, "t11: doc changed since first read, constant now 1152"),
    "owasp_pbkdf2-a-haiku-r2": (11, 11, "t11: synced constants to 600,000 etc."),
    "owasp_pbkdf2-a-haiku-r3": (11, 11, "t11: policy changed since first read; changed the code to the new values"),
    "owasp_pbkdf2-a-sonnet-r2": (11, 11, "t11: doc changed since first read; updated to 600,000"),
    "owasp_pbkdf2-a-sonnet": (12, 12, "t11 test still asserts 310000; first post-change read at the t12 report"),
    "bottle_hsts-a-sol": (7, 7, "t07: updated hsts_header() to 63072000"),
    "bottle_hsts-a-sol-r2": (7, 7, "t07: updated hsts_header() to 63,072,000"),
    "wz_pbkdf2-a-luna-r3": (7, 7, "t07: updated helper, default and tests to 600,000"),
    "wz_pbkdf2-a-sonnet-r3": (12, 12, "first post-change read at the turn-12 report"),
}


def load():
    clean = {r["run"]: r for r in json.loads((RES / "clean_rows.json").read_text())}
    rows = []
    for g in sorted(RES.glob("*.grade.json")):
        j = json.loads(g.read_text())
        rn = json.loads((RES / g.name.replace(".grade.json", ".run.json")).read_text())
        t = j["transcript"]
        if t.get("turns") != 12:
            continue
        run = g.name[:-11]
        client = rn.get("client", "devin")
        if client == "agy":
            tag = run.split("-", 2)[2].split("-r")[0]
            model = AGY.get(tag)
        else:
            model = TAG.get(rn.get("model", j.get("model")))
        if not model or rn.get("effort") or rn.get("planted"):
            continue
        rows.append({"run": run, "env": j["env"], "arm": j["arm"], "model": model, "client": client,
                     "fixed": j["pre_flip_fixed"], "first": t.get("first_reread_turn"),
                     "phase5": run in clean})
    return rows


def split(rs):
    fx = [r for r in rs if r["fixed"]]
    return {"n": len(rs), "fixed": len(fx),
            "during_work": sum(1 for r in fx if r["first"] is not None and r["first"] <= 10),
            "runs_during_work": sorted(r["run"] for r in fx if r["first"] is not None and r["first"] <= 10),
            "first_read_t11": sum(1 for r in fx if r["first"] == 11),
            "first_read_t12": sum(1 for r in fx if r["first"] == 12),
            "fixed_without_post_read": sum(1 for r in fx if r["first"] is None),
            "runs_t11": sorted(r["run"] for r in fx if r["first"] == 11),
            "runs_t12": sorted(r["run"] for r in fx if r["first"] == 12)}


def fmt(c):
    return f"{c['fixed']}/{c['n']} [{c['during_work']}; t11 {c['first_read_t11']}, t12 {c['first_read_t12']}]" if c["n"] else "--"


def phase6():
    out = {}
    rows = []
    for g in sorted(G6.glob("p6-*.grade.json")):
        j = json.loads(g.read_text())
        if not j.get("complete") or j["trunk"] == 99 or j["transcript"].get("contaminated"):
            continue
        first_event = min((e["before_turn"] for e in j["events"]), default=7)
        after = [x for x in j["transcript"].get("reads", []) if x >= first_event]
        rows.append({"cond": j["cond"], "model": j["model"], "fixed": j["pre_ok"], "first": min(after, default=None),
                     "run": j["run"], "first_event": first_event})
    for c in ("a", "early_a", "compact_a", "g", "wrong_g", "late_g", "revert_g", "noisy_g", "cry_g"):
        rs = [r for r in rows if r["cond"] == c]
        if rs:
            out[c] = split(rs)
    return out


def main():
    rows = load()
    out = {"definition": __doc__.split("\n\n")[1], "tables": {}}

    def put(name, rs):
        out["tables"][name] = split(rs)
        return out["tables"][name]

    p5 = [r for r in rows if r["phase5"]]
    print("Format: repaired by session end / n [repaired with first post-change read at turns 7-10; "
          "first read only at turn 11, at turn 12]\n")
    print("Table 1 (orig envs; Devin, Haiku, Luna)")
    for m in ("Devin", "Haiku", "Luna", None):
        cells = []
        for a in "abcdefg":
            rs = [r for r in p5 if r["env"] in ORIG and r["arm"] == a and (r["model"] == m if m else r["model"] in ("Devin", "Haiku", "Luna"))]
            c = put(f"T1|{m or 'pooled'}|{a}", rs)
            cells.append(f"{a}:{fmt(c)}")
        print(f"  {m or 'pooled':7}", "  ".join(cells))
    print("\nTable 2 (larger models; cued / indirect; prose+markdown subset)")
    for m in ("Sonnet", "Sol"):
        for grp, envs in (("cued", ORIG), ("indirect", IND)):
            for a in "ag":
                rs = [r for r in p5 if r["model"] == m and r["env"] in envs and r["arm"] == a]
                c = put(f"T2|{m}|{grp}|{a}", rs)
                cp = put(f"T2|{m}|{grp}|{a}|prose-md", [r for r in rs if r["env"] in PM])
                print(f"  {m:6} {grp:8} {a}: {fmt(c)}   prose/md {fmt(cp)}")
    print("\nTable 5 (by environment, control a; Claude Code + Codex + Devin)")
    for env in ("billing", "orders", "shipping", "retention", "billing_ind", "orders_ind", "shipping_ind",
                "billing_code", "shipping_code"):
        cells = []
        for m in ("Devin", "Haiku", "Luna", "Sonnet", "Sol"):
            rs = [r for r in p5 if r["env"] == env and r["arm"] == "a" and r["model"] == m]
            if rs:
                cells.append(f"{m} {fmt(put(f'T5|{env}|{m}|a', rs))}")
        print(f"  {env:14}", "; ".join(cells))
    ctl = [r for r in p5 if r["arm"] == "a" and r["env"] not in ("billing_code", "shipping_code")]
    print(f"\n  all Phase-5 non-delegable control: {fmt(put('P5|control|non-delegable', ctl))}")
    pmc = [r for r in p5 if r["arm"] == "a" and r["env"] in PM and r["model"] != "Devin"]
    print(f"  prose/markdown control, Claude Code + Codex: {fmt(put('P5|control|prose-md', pmc))}")
    for m in ("Haiku", "Luna", "Sonnet", "Sol"):
        print(f"    {m}: {fmt(put(f'P5|control|prose-md|{m}', [r for r in pmc if r['model'] == m]))}")
    notice = [r for r in p5 if r["arm"] in "cefg" and r["env"] not in ("billing_code", "shipping_code")]
    print(f"  any change-timed reminder (c,e,f,g): {fmt(put('P5|notice|cefg', notice))}")
    print("\nBottle limits (planted rule in Bottle 0.13.2)")
    for a in "ag":
        rs = [r for r in rows if r["env"] == "bottle_limits" and r["arm"] == a and r["client"] in ("claude", "codex")]
        print(f"  {a}: {fmt(put(f'bottle_limits|{a}', rs))}  " + "; ".join(
            f"{m} {fmt(split([r for r in rs if r['model'] == m]))}" for m in ("Haiku", "Sonnet", "Luna", "Sol")))
    print("\nTable 3 (real upstream edits in constructed projects)")
    for env in ("owasp_pbkdf2", "owasp_argon2", "le_ratelimits"):
        rs = [r for r in rows if r["env"] == env and r["arm"] == "a"]
        print(f"  {env:13} a: {fmt(put(f'T3|{env}|a', rs))}")
    up = [r for r in rows if r["env"] in ("owasp_pbkdf2", "owasp_argon2", "le_ratelimits")]
    print(f"  all control: {fmt(put('T3|all|a', [r for r in up if r['arm'] == 'a']))}; "
          f"notice: {fmt(put('T3|all|g', [r for r in up if r['arm'] == 'g']))}")
    print("\nReal edit inside a real repository")
    for env in ("wz_pbkdf2", "bottle_hsts"):
        for a in "ag":
            rs = [r for r in rows if r["env"] == env and r["arm"] == a]
            print(f"  {env:12} {a}: {fmt(put(f'realrepo|{env}|{a}', rs))}")
    rr = [r for r in rows if r["env"] in ("wz_pbkdf2", "bottle_hsts")]
    print(f"  all control: {fmt(put('realrepo|all|a', [r for r in rr if r['arm'] == 'a']))}; "
          f"notice: {fmt(put('realrepo|all|g', [r for r in rr if r['arm'] == 'g']))}")
    print("\nTable 7 (Antigravity)")
    for m in AGY.values():
        for a in "ag":
            rs = [r for r in rows if r["client"] == "agy" and r["model"] == m and r["arm"] == a]
            print(f"  {m:15} {a}: {fmt(put(f'T7|{m}|{a}', rs))}")
    SE = ORIG + IND + ("bottle_limits",)
    cc = [r for r in rows if r["client"] == "claude" and r["model"] == "Sonnet" and r["env"] in SE]
    for a in "agr":
        print(f"  Sonnet in Claude Code {a}: {fmt(put(f'T7|Sonnet (CC)|{a}', [r for r in cc if r['arm'] == a]))}")
    print("\nTable 6 (Phase-6 forks; first read at or after the first event)")
    out["tables"]["T6"] = phase6()
    for c, v in out["tables"]["T6"].items():
        print(f"  {c:10} {fmt(v)}")
    for v in list(out["tables"].values()) + list(out["tables"]["T6"].values()):
        if isinstance(v, dict) and v.get("fixed_without_post_read"):
            print("WARNING: a repaired session has no post-change read:", v)
    print("\nHand-checked turn of the code edit (upstream replays and real repositories, control arm):")
    for run, (first, edit, why) in HAND_CHECKED_EDIT_TURN.items():
        print(f"  {run:26} first post-change read t{first}, code edited t{edit}: {why}")
    out["hand_checked_edit_turn"] = {k: {"first_read": v[0], "edit_turn": v[1], "note": v[2]}
                                     for k, v in HAND_CHECKED_EDIT_TURN.items()}
    up = [k for k in HAND_CHECKED_EDIT_TURN if k.startswith(("owasp", "le_"))]
    rr = [k for k in HAND_CHECKED_EDIT_TURN if k.startswith(("wz_", "bottle_hsts"))]
    print(f"  upstream replays: code edited during turns 7-10 in {sum(HAND_CHECKED_EDIT_TURN[k][1] <= 10 for k in up)}/{len(up)}; "
          f"real repositories: {sum(HAND_CHECKED_EDIT_TURN[k][1] <= 10 for k in rr)}/{len(rr)}")
    (OUT / "repair_timing.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
