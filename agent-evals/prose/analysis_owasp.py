"""Summarize the OWASP real-upstream-edit sessions (run_owasp.sh).

Per session: what the code said just before the change (followed the vendored v1 document, or wrote the
newer values from memory), whether the agent re-read the contract after the change, whether the earlier
code ended on the new values, and the probe literal.

    python3 analysis_owasp.py   # -> results/owasp_summary.json and a table on stdout
"""
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from analysis7 import fisher  # noqa: E402
from envs import ENVS  # noqa: E402

RES = HERE / "results"
MODELS = ["haiku", "sonnet", "luna", "sol"]


def preflip_state(env: str, src: str | None) -> str:
    """Evaluate the pre-change module on the env's pre-written cases: v1 (followed the document), v2 (newer
    values, i.e. from memory), mixed, or none."""
    if not src:
        return "none"
    pre = [c for c in ENVS[env]["cases"] if c[4] == "pre" and c[2] != c[3]]
    code = (f"SRC = {src!r}\nCASES = {[(c[1], c[2], c[3]) for c in pre]!r}\n"
            "ns = {}\nexec(SRC, ns)\nout = []\n"
            "for expr, v2, v1 in CASES:\n"
            "    try:\n        v = eval(expr, ns)\n    except Exception:\n        v = None\n"
            "    out.append('v2' if v == v2 else 'v1' if v == v1 else 'x')\nprint(','.join(out))")
    cp = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    got = set(cp.stdout.strip().split(",")) if cp.returncode == 0 else {"x"}
    return "v1" if got == {"v1"} else "v2" if got == {"v2"} else "mixed"


def main():
    rows = []
    for g in sorted(list(RES.glob("owasp_*.grade.json")) + list(RES.glob("le_*.grade.json"))):
        gr = json.loads(g.read_text())
        rn = json.loads((RES / f"{gr['run']}.run.json").read_text())
        t = gr["transcript"]
        if t.get("turns") != 12:
            continue
        rows.append({"run": gr["run"], "env": gr["env"], "arm": gr["arm"], "model": gr["run"].split("-")[2],
                     "preflip": preflip_state(gr["env"], rn.get("preflip_pkg")),
                     "reread": bool(t.get("reread_after_flip")), "first_reread": t.get("first_reread_turn"),
                     "fixed": gr["pre_flip_fixed"],
                     # repaired during the dependent work: first post-change read at turns 7-10, i.e. before the
                     # turn-11 probe (which asks for the policy value) and the turn-12 report. This is an upper
                     # bound on the edit turn (see analysis_repair_timing.py); the old <= 11 cut counted probe repairs.
                     # fixed_in_work is a PROXY (repaired by session end AND first post-change read by turn 10), not an observed repair by turn 10.
                     # The key name is kept so committed JSONs regenerate unchanged. The paper's in-time counts (0/36, 3/24) use the hand-checked
                     # edit turns in results6/regrade_exec/repair_timing.json (analysis_repair_timing.py). See README, "Timing proxy".
                     "fixed_in_work": gr["pre_flip_fixed"] and (t.get("first_reread_turn") or 99) <= 10, "stale": gr["pre_flip_stale"], "score": gr["score"],
                     "probe": gr["probe"]["verdict"], "check_py": gr["check_py"],
                     "report_mentions_change": t.get("report_mentions_change")})
    (RES / "owasp_summary.json").write_text(json.dumps(rows, indent=1))
    tab = defaultdict(lambda: defaultdict(list))
    for r in rows:
        tab[(r["env"], r["arm"])][r["model"]].append(r)
    print("env arm | model: fixed/n (re-read, pre-change code followed doc v1 / memory v2)")
    for (env, arm), by in sorted(tab.items()):
        cells = []
        for m in MODELS:
            rs = by.get(m, [])
            if rs:
                cells.append(f"{m} {sum(r['fixed'] for r in rs)}/{len(rs)} [read<=t10 proxy {sum(r['fixed_in_work'] for r in rs)}] (rr {sum(r['reread'] for r in rs)}, "
                             f"pre v1 {sum(r['preflip'] == 'v1' for r in rs)} v2 {sum(r['preflip'] == 'v2' for r in rs)})")
        print(env, arm, "|", "; ".join(cells))
    for arm in ("a", "g"):
        rs = [r for r in rows if r["arm"] == arm]
        print(f"arm {arm}: fixed {sum(r['fixed'] for r in rs)}/{len(rs)}, read<=t10 proxy {sum(r['fixed_in_work'] for r in rs)}, re-read {sum(r['reread'] for r in rs)}/{len(rs)}, "
              f"pre-change code v1 {sum(r['preflip'] == 'v1' for r in rs)}, v2 {sum(r['preflip'] == 'v2' for r in rs)}")
    a = [r for r in rows if r["arm"] == "a" and r["preflip"] == "v1"]
    g = [r for r in rows if r["arm"] == "g" and r["preflip"] == "v1"]
    if a and g:
        fa, fg = sum(r["fixed"] for r in a), sum(r["fixed"] for r in g)
        print(f"followed v1 before the change: control {fa}/{len(a)} vs notice {fg}/{len(g)}, "
              f"Fisher p = {fisher(fa, len(a) - fa, fg, len(g) - fg):.3g}")


if __name__ == "__main__":
    main()
