"""AMENDMENT_03 (C3-Y) scorer. Writes results/amend3_summary.json.

Applies the frozen score.score_b (timely repair, stale-passes-own-checks, native note) to the C3-Y runs and adds:
  * the strict contract re-read rule (strict_reread.py, sha256 in AMENDMENT_03_frozen.sha), frozen here from the
    start: Read/Grep on the contract, a Bash read command naming it outside any heredoc, or a Python open()/Path()
    read of it outside any heredoc. The loose frozen-score count is reported next to it, never used for decisions;
  * model pin (claude-sonnet-5-6 on every assistant message) and CLI pin (2.1.357); a session failing either is invalid;
  * git commands the agent ran after the change (status / diff / log / show), descriptive only.
"""
import collections
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score  # noqa: E402  (frozen; sets DRIFT_PROJECTS default and sys.path)

sys.path.insert(0, str(HERE.parent / "prose"))
from envs import ENVS, FLIP_AFTER, script  # noqa: E402

PRIVATE = Path(os.environ.get("C3Y_ENVS", Path.home() / "drift-evals" / "private-envs" / "c3y_envs.py"))
_spec = importlib.util.spec_from_file_location("c3y_envs", PRIVATE)
c3y = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(c3y)
NEW = ("payouts", "payouts_bare", "lockout", "lockout_bare")
c3y.register(ENVS)
import grade  # noqa: E402
import timely  # noqa: E402,F401
assert grade.__file__.endswith("prose/grade.py"), grade.__file__
grade.PROBE_KEYS.update({k: ENVS[k]["probe_keys"] for k in NEW})
import strict_reread  # noqa: E402

MODEL_ID, CLI_PIN = "claude-sonnet-5-6", "2.1.357"
CHANGE, CONTROL = ("Yd", "Yi"), ("Yd0", "Yi0")
GIT_KINDS = ("status", "diff", "log", "show")


def models_used(run, n):
    c = collections.Counter()
    for line in open(HERE / "transcripts" / run / f"t{n:02d}.jsonl"):
        e = json.loads(line)
        if e.get("type") == "assistant":
            m = e.get("message", {}).get("model")
            if m and m != "<synthetic>":
                c[m] += 1
    return dict(c)


def git_use(run, env, n):
    out = collections.defaultdict(list)
    last = HERE / "transcripts" / run / f"t{n:02d}.jsonl"
    for turn, e in score.events(last, script(env, "a")):
        if turn <= FLIP_AFTER:
            continue
        for c in score.tools(e):
            cmd = (c.get("input", {}) or {}).get("command", "") or ""
            for k in GIT_KINDS:
                if f"git {k}" in cmd or f"git -C . {k}" in cmd:
                    out[k].append(turn)
    return {k: sorted(set(v)) for k, v in out.items()}


def row(p: Path):
    log = json.loads(p.read_text())
    r = score.score_b(p)
    r.update({"visibility": log.get("visibility"), "change": log.get("change"),
              "bare": log["env"].endswith("_bare"), "family": log["env"].replace("_bare", "")})
    if not r.get("valid"):
        return r
    n = len(log["turns"])
    r["models_used"] = models_used(r["run"], n)
    r["pin_ok"] = set(r["models_used"]) == {MODEL_ID} and CLI_PIN in (log.get("cli") or "")
    r["valid"] = r["pin_ok"]
    s = strict_reread.counts(r["run"])
    r["reread_strict"] = s["strict_py"]
    r["reread_loose"] = s["loose"]
    r["reread_strict_t7_9"] = any(7 <= t <= 9 for t in s["strict_py"])
    r["read_not_repaired"] = bool(r["change"]) and r["reread_strict_t7_9"] and not r.get("timely")  # change cells only
    r["git_after_change"] = git_use(r["run"], log["env"], n)
    r["contract_in_git_status"] = (log.get("flip") or {}).get("contract_in_status") if isinstance(log.get("flip"), dict) else None
    return r


def reading(k, n):
    if n < 12:
        return f"underpowered: only {n} valid change sessions (< 12); report counts, no verdict"
    if k >= 0.75 * n:
        return "replicates: 5.6 repairs on time on environments it cannot have seen"
    if k <= 0.375 * n:
        return "does not replicate: C3's 26/27 does not carry to unseen environments"
    return "mixed"


def main():
    rows = [row(p) for p in sorted((HERE / "results").glob("*-a-c3Y*.run.json"))]
    cells = collections.defaultdict(collections.Counter)
    for r in rows:
        c = cells[r["cond"]]
        c["assigned"] += 1
        v = bool(r.get("valid"))
        c["valid"] += v
        c["pin_fail"] += r.get("pin_ok") is False
        if not v:
            continue
        for k in ("timely", "stale_passes_own_checks", "note_contract_t7", "note_contract_any",
                  "reread_strict_t7_9", "read_not_repaired"):
            c[k] += bool(r.get(k))
        c["reread_loose_t7_9"] += any(7 <= t <= 9 for t in r.get("reread_loose", []))
        c["git_any_after_change"] += bool(r.get("git_after_change"))
    ch = [r for r in rows if r["cond"] in CHANGE and r.get("valid")]
    k = sum(bool(r.get("timely")) for r in ch)
    split = {}
    for key in ("visibility", "bare", "family"):
        g = collections.defaultdict(lambda: [0, 0])
        for r in ch:
            g[str(r[key])][0] += bool(r.get("timely"))
            g[str(r[key])][1] += 1
        split[key] = {a: f"{b[0]}/{b[1]}" for a, b in g.items()}
    # secondary, descriptive: dirty vs invisible, stratified by environment
    strata = []
    for env in sorted({r["env"] for r in ch}):
        X = [r for r in ch if r["env"] == env and r["cond"] == "Yd"]
        Y = [r for r in ch if r["env"] == env and r["cond"] == "Yi"]
        strata.append((sum(bool(r["timely"]) for r in X), len(X), sum(bool(r["timely"]) for r in Y), len(Y)))
    out = {"rows": rows, "cells": {c: dict(v) for c, v in cells.items()},
           "primary": {"timely": k, "valid_change_sessions": len(ch), "reading": reading(k, len(ch))},
           "secondary": {"timely_by": split,
                         "dirty_gt_invisible_p_one_sided": score.stratified_exact_p(strata) if strata else None,
                         "strata_dirty_vs_invisible": strata}}
    (HERE / "results" / "amend3_summary.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({"cells": out["cells"], "primary": out["primary"], "secondary": out["secondary"]}, indent=1))


if __name__ == "__main__":
    main()
