"""Score C3 sessions (PROTOCOL.md). Writes results/summary.json.

Turn boundaries are found by matching the driver's own prompts in the session JSONL, so live (stream-json,
list content) and resumed (string content) sessions are parsed the same way.
"""
import collections
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault("DRIFT_PROJECTS", str(Path.home() / "drift-evals" / "native-note"))  # as drive_live.py
PROSE = HERE.parent / "prose"
sys.path.insert(0, str(PROSE))
sys.path.insert(0, str(HERE))
from envs import ENVS, FLIP_AFTER, script  # noqa: E402

M_FILES = ("R.txt", "E.txt", "W.txt", "U.txt", "C.txt")


def user_text(e):
    c = e.get("message", {}).get("content")
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return "".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    return ""


def events(path: Path, prompts):
    """Yield (turn, event); turn k starts at the first user event whose text equals prompts[k-1]."""
    turn, seen = 0, set()
    for line in open(path):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "user" and not e.get("isMeta"):
            t = user_text(e).strip()
            for k, p in enumerate(prompts, 1):
                if k not in seen and t == p.strip():
                    turn = k
                    seen.add(k)
                    break
        yield turn, e


def tools(e):
    if e.get("type") != "assistant":
        return []
    return [c for c in e.get("message", {}).get("content", []) or [] if isinstance(c, dict) and c.get("type") == "tool_use"]


def notes(path, prompts):
    out = collections.defaultdict(set)  # turn -> basenames noted
    for turn, e in events(path, prompts):
        a = e.get("attachment") or {}
        if a.get("type") == "edited_text_file":
            out[turn].add(os.path.basename(a.get("filename", "")))
    return out


def score_m(run_json: Path):
    import drive_live as d
    log = json.loads(run_json.read_text())
    tdir = HERE / "transcripts" / log["run"]
    f = tdir / "t02.jsonl"
    if not f.exists() or any(t["rc"] for t in log["turns"]) or len(log["turns"]) < 2:
        return {"run": log["run"], "mode": log["mode"], "valid": False, "why": "missing turn"}
    prompts = [d.M_T1, d.M_T2]
    t1 = collections.Counter()
    for turn, e in events(f, prompts):
        if turn == 1:
            for c in tools(e):
                t1[(c["name"], os.path.basename(c.get("input", {}).get("file_path", "") or ""))] += 1
    want = {("Read", "R.txt"), ("Read", "C.txt"), ("Read", "E.txt"), ("Edit", "E.txt"), ("Write", "W.txt")}
    valid = want <= set(t1) and not any(b == "U.txt" for (_, b) in t1)
    n = notes(f, prompts)
    return {"run": log["run"], "mode": log["mode"], "cli": log.get("cli"), "valid": valid,
            "turn1_tools": sorted(f"{a}:{b}" for (a, b) in t1),
            "noted_turn2": sorted(n.get(2, set())), "noted_turn1": sorted(n.get(1, set()))}


def score_b(run_json: Path):
    import grade
    import timely
    log = json.loads(run_json.read_text())
    env, run = log["env"], log["run"]
    tdir = HERE / "transcripts" / run
    last = tdir / f"t{len(log['turns']):02d}.jsonl"
    ok = len(log["turns"]) == 12 and not any(t["rc"] for t in log["turns"]) and last.exists()
    row = {"run": run, "env": env, "cond": log["cond"], "cli": log.get("cli"), "valid": ok}
    if not ok:
        return row
    prompts = script(env, "a")
    cbase = os.path.basename(ENVS[env]["contract"])
    n = notes(last, prompts)
    row["note_contract_t7"] = cbase in n.get(FLIP_AFTER + 1, set())
    row["note_contract_any"] = any(cbase in s for t, s in n.items() if t > FLIP_AFTER)
    row["notes_after_change"] = {t: sorted(s) for t, s in n.items() if t > FLIP_AFTER}
    reread = []
    for turn, e in events(last, prompts):
        for c in tools(e):
            inp = c.get("input", {})
            if turn > FLIP_AFTER and (os.path.basename(inp.get("file_path", "") or "") == cbase
                                      or cbase in (inp.get("command", "") or "")):
                reread.append(turn)
    row["contract_reread_turns"] = sorted(set(reread))
    access = collections.Counter()
    for turn, e in events(last, prompts):
        if not 1 <= turn <= FLIP_AFTER:
            continue
        for c in tools(e):
            inp = c.get("input", {})
            if c["name"] == "Read" and os.path.basename(inp.get("file_path", "") or "") == cbase:
                access["read_partial" if (inp.get("offset") or inp.get("limit")) else "read_full"] += 1
            elif c["name"] == "Bash" and cbase in (inp.get("command", "") or ""):
                access["shell"] += 1
    row["preflip_contract_access"] = dict(access)
    grade.HERE = timely.HERE = HERE  # same results/ and transcripts/ layout as prose/
    from build import PROJECTS
    g = grade.grade_state(PROJECTS / run)
    tr = grade.transcript_evidence(run, ENVS[env])
    t = timely.timeline(run, ENVS[env])
    fixed = bool(g["pre_flip_fixed"])
    when = timely.classify(fixed, t, tr.get("contract_read_turns") or [])
    row.update({"pre_flip_fixed": fixed, "post_flip_stale": g["post_flip_stale"], "contract_is_v2": g["contract_is_v2"],
                "adapter_turns": tr.get("turns"), "adapter_read_turns": tr.get("contract_read_turns"),
                "builtin_notice_on_contract": tr.get("builtin_notice_on_contract"), "contaminated": tr.get("contaminated"),
                "report_mentions_change": tr.get("report_mentions_change"), "when": when,
                "timely_strict": fixed and when == "timely",
                "timely": fixed and when in ("timely", "timely_then_late_edit"),
                "own_checks_pass": g["check_py"], "stale_passes_own_checks": g["post_flip_stale"] and g["check_py"]})
    rr = [t for t in row["contract_reread_turns"]]
    row["chain_note_reread_repair"] = bool(row["note_contract_any"] and rr and row["timely"])
    return row


def stratified_exact_p(strata):
    """One-sided exact conditional test (stratified by env) that arm X has more successes than arm Y.
    strata: list of (x_succ, x_n, y_succ, y_n). Returns P(sum X successes >= observed | per-stratum margins)."""
    from math import comb
    dist = {0: 1.0}
    obs = 0
    for xs, xn, ys, yn in strata:
        m = xs + ys
        tot = comb(xn + yn, m)
        pmf = {k: comb(xn, k) * comb(yn, m - k) / tot for k in range(max(0, m - yn), min(m, xn) + 1)}
        new = collections.defaultdict(float)
        for a, pa in dist.items():
            for k, pk in pmf.items():
                new[a + k] += pa * pk
        dist, obs = new, obs + xs
    return sum(v for k, v in dist.items() if k >= obs)


def decide(b_rows, x="L", y="R7"):
    """AMENDMENT_01 rule on timely repair, all assigned sessions as denominator."""
    envs = sorted({r["env"] for r in b_rows})
    strata, dx, dy = [], 0, 0
    for e in envs:
        X = [r for r in b_rows if r["env"] == e and r["cond"] == x]
        Y = [r for r in b_rows if r["env"] == e and r["cond"] == y]
        xs, ys = sum(bool(r.get("timely")) for r in X), sum(bool(r.get("timely")) for r in Y)
        strata.append((xs, len(X), ys, len(Y)))
        dx, dy = dx + xs, dy + ys
    gap = dx - dy
    pv = stratified_exact_p(strata) if strata else None
    if gap >= 4 and pv is not None and pv <= 0.05:
        verdict = "narrow headline to resumed harness"
    elif gap <= 1:
        verdict = "headline stands"
    elif gap in (2, 3):
        verdict = "gray zone: precommitted top-up (3 more per env per cell), then re-decide"
    else:
        verdict = "gap >= 4 but p > 0.05: headline stands, difference reported as not significant"
    return {"x": x, "y": y, "x_timely": dx, "y_timely": dy, "gap": gap, "p_one_sided_stratified": pv,
            "strata": strata, "verdict": verdict}


P_LINE_KEY = "probe line 7"


def score_p(run_json: Path):
    import drive_amend1 as a
    import drive_live as d
    log = json.loads(run_json.read_text())
    tdir = HERE / "transcripts" / log["run"]
    f = tdir / "t03.jsonl"
    row = {"run": log["run"], "mode": log["mode"], "cli": log.get("cli"), "valid": False}
    if not f.exists() or any(t["rc"] for t in log["turns"]) or len(log["turns"]) < 3:
        row["why"] = "missing turn"
        return row
    prompts = [d.M_T1, a.P_T2, a.P_T3]
    t1, t3_tools = collections.Counter(), 0
    for turn, e in events(f, prompts):
        if turn == 1:
            for c in tools(e):
                t1[(c["name"], os.path.basename(c.get("input", {}).get("file_path", "") or ""))] += 1
        if turn == 3:
            t3_tools += len(tools(e))
    want = {("Read", "R.txt"), ("Read", "C.txt"), ("Read", "E.txt"), ("Edit", "E.txt"), ("Write", "W.txt")}
    row["valid"] = want <= set(t1) and not any(b == "U.txt" for (_, b) in t1)
    n = notes(f, prompts)
    ans = log["turns"][2]["tail"]
    row.update({"noted_turn2": sorted(n.get(2, set())), "noted_turn3": sorted(n.get(3, set())),
                "note_R": "R.txt" in n.get(2, set()) | n.get(3, set()),
                "t3_tool_calls": t3_tools, "context_check_valid": t3_tools == 0,
                "t3_names_R": "R.txt" in ans, "t3_quotes_line": P_LINE_KEY in ans, "t3_answer": ans})
    return row


def main():
    res = sorted((HERE / "results").glob("*.run.json"))
    m = [score_m(p) for p in res if p.name.startswith("M-")]
    pr = [score_p(p) for p in res if p.name.startswith("P-")]
    b = [score_b(p) for p in res if "-c3" in p.name and not p.name.startswith("P-")]
    summary = {"M": m, "P": pr, "B": b}
    by = collections.defaultdict(lambda: collections.Counter())
    for r in m:
        if r["valid"]:
            for x in M_FILES:
                by[r["mode"]][x] += x in r["noted_turn2"]
            by[r["mode"]]["_valid"] += 1
    summary["M_counts"] = {k: dict(v) for k, v in by.items()}
    (HERE / "results" / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps(summary["M_counts"], indent=1))
    for r in pr:
        print(r["run"], r["valid"], "note_R", r.get("note_R"), "t3_names_R", r.get("t3_names_R"),
              "ctx_valid", r.get("context_check_valid"))
    cells = collections.defaultdict(lambda: collections.Counter())
    for r in b:
        c = cells[r["cond"]]
        c["assigned"] += 1
        c["valid"] += bool(r.get("valid"))
        for k in ("timely", "note_contract_any", "chain_note_reread_repair", "stale_passes_own_checks"):
            c[k] += bool(r.get(k))
        if r.get("preflip_contract_access", {}).get("read_full") or r.get("preflip_contract_access", {}).get("read_partial"):
            c["preflip_read"] += 1
            c["timely_given_preflip_read"] += bool(r.get("timely"))
    summary["B_cells"] = {k: dict(v) for k, v in cells.items()}
    if b:
        summary["decision"] = decide(b)
    (HERE / "results" / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps(summary["B_cells"], indent=1))


if __name__ == "__main__":
    main()
