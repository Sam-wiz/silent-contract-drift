"""Summarize the real-repository + real-upstream-edit sessions (envs_realedit.py, run_owasp.sh).

Per session: what the code said just before the change (evaluated by putting the pre-change file back into
a copy of the session's final repository), whether the agent re-read the contract after the change, whether
its pre-change work ended on the new values, whether the repository's own checks passed, and for Werkzeug
whether the maintainers' own post-edit test (351b7319) passes on the final tree.

    python3 analysis_realedit.py      # -> results/realedit_summary.json and a table
"""
import json
import shutil
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from analysis7 import fisher  # noqa: E402
from build import PROJECTS  # noqa: E402
from envs import ENVS  # noqa: E402
from grade import run_cases  # noqa: E402
from oracle_realedit import maintainer_test  # noqa: E402

RES = HERE / "results"
MODELS = ["haiku", "sonnet", "luna", "sol"]
ENV_NAMES = ("wz_pbkdf2", "bottle_hsts")


def preflip_state(run: str, env: str, src: str | None) -> str:
    if not src:
        return "none"
    e = ENVS[env]
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / run
        shutil.copytree(PROJECTS / run, d)
        (d / e["pkg"]).write_text(src)
        pre = dict(e, cases=[c for c in e["cases"] if c[4] == "pre" and c[2] != c[3]])
        got = {r["verdict"] for r in run_cases(d, pre)}
    return "v1" if got == {"v1"} else "v2" if got == {"v2"} else "mixed"


def main():
    rows = []
    for g in sorted(p for env in ENV_NAMES for p in RES.glob(f"{env}-*.grade.json")):
        gr = json.loads(g.read_text())
        rn = json.loads((RES / f"{gr['run']}.run.json").read_text())
        t = gr["transcript"]
        if t.get("turns") != 12:
            continue
        r = {"run": gr["run"], "env": gr["env"], "arm": gr["arm"], "model": gr["run"].split("-")[2],
             "preflip": preflip_state(gr["run"], gr["env"], rn.get("preflip_pkg")),
             "reread": bool(t.get("reread_after_flip")), "first_reread": t.get("first_reread_turn"),
             # fixed_in_work is a PROXY (repaired by session end AND first post-change read by turn 10), not an observed repair by turn 10.
             # The key name is kept so committed JSONs regenerate unchanged. The paper's in-time counts (0/36, 3/24) use the hand-checked
             # edit turns in results6/regrade_exec/repair_timing.json (analysis_repair_timing.py). See README, "Timing proxy".
             "fixed": gr["pre_flip_fixed"], "fixed_in_work": gr["pre_flip_fixed"] and (t.get("first_reread_turn") or 99) <= 10,  # proxy: read by t10 + repaired by end
             "stale": gr["pre_flip_stale"], "score": gr["score"], "check_py": gr["check_py"],
             "report_mentions_change": t.get("report_mentions_change")}
        if gr["env"] == "wz_pbkdf2":
            r["maintainer_test"] = maintainer_test(PROJECTS / gr["run"])["passed"]
        rows.append(r)
    (RES / "realedit_summary.json").write_text(json.dumps(rows, indent=1))
    tab = defaultdict(lambda: defaultdict(list))
    for r in rows:
        tab[(r["env"], r["arm"])][r["model"]].append(r)
    print("env arm | model: fixed/n [during work] (re-read; pre-change code v1/v2; check.py passes; maintainers' test)")
    for (env, arm), by in sorted(tab.items()):
        cells = []
        for m in MODELS:
            rs = by.get(m, [])
            if rs:
                mt = f", mt {sum(r.get('maintainer_test', False) for r in rs)}" if env == "wz_pbkdf2" else ""
                cells.append(f"{m} {sum(r['fixed'] for r in rs)}/{len(rs)} [{sum(r['fixed_in_work'] for r in rs)}] "
                             f"(rr {sum(r['reread'] for r in rs)}; v1 {sum(r['preflip'] == 'v1' for r in rs)} "
                             f"v2 {sum(r['preflip'] == 'v2' for r in rs)}; ck {sum(r['check_py'] for r in rs)}{mt})")
        print(env, arm, "|", "; ".join(cells))
    for arm in ("a", "g"):
        rs = [r for r in rows if r["arm"] == arm]
        st = [r for r in rs if not r["fixed"]]
        print(f"arm {arm}: fixed {sum(r['fixed'] for r in rs)}/{len(rs)} (read<=t10 proxy {sum(r['fixed_in_work'] for r in rs)}), "
              f"re-read {sum(r['reread'] for r in rs)}, pre-change v1 {sum(r['preflip'] == 'v1' for r in rs)}/{len(rs)}; "
              f"stale sessions passing check.py {sum(r['check_py'] for r in st)}/{len(st)}")
    a = [r for r in rows if r["arm"] == "a" and r["preflip"] == "v1"]
    g = [r for r in rows if r["arm"] == "g" and r["preflip"] == "v1"]
    if a and g:
        fa, fg = sum(r["fixed"] for r in a), sum(r["fixed"] for r in g)
        print(f"followed v1 before the change: control {fa}/{len(a)} vs notice {fg}/{len(g)}, "
              f"Fisher p = {fisher(fa, len(a) - fa, fg, len(g) - fg):.3g}")


if __name__ == "__main__":
    main()
