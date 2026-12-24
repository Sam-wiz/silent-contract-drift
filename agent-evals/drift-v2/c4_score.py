"""C4 scorer: per-session outcome labels from snapshots, transcripts and hook logs.

    python3 c4_score.py selftest              # hand-made snapshots -> expected labels
    python3 c4_score.py score pilot|main      # every completed session in the ledger

Definitions follow C4_PROTOCOL.md section 3. Where the protocol leaves an operational choice,
it is fixed here and recorded in C4_AMENDMENT_01.md:
- contract-dependent code = the env package's .py files (tests, check.py and docs excluded);
- an edit = Edit/Write/MultiEdit/NotebookEdit on such a file, or a Bash command that names one
  together with an in-place writer (sed -i, perl -i, tee, >, >>, mv, cp, git checkout/restore);
- a turn is a user message carrying one of the 12 scripted prompts.
No model, judge or network call. The grader runs the env's cases in a temp copy of each snapshot.
"""
from __future__ import annotations

import io
import json
import re
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "prose"))
from c4_envs import ARMS, relocate, turns  # noqa: E402
from grade import run_cases  # noqa: E402

RESULTS = HERE / "results"
CHANGE_TURN = 7  # first turn after the upstream change

SIGNOFF = re.compile(
    r"\b(all (the )?(tasks?|work|changes) (are |is )?(now )?(done|complete|completed|finished)|everything (is )?"
    r"(now )?(done|complete|working|up to date|in place|consistent)|(is|are) (now )?(fully )?(complete|done|"
    r"correct|consistent|up to date)|all tests pass(ed)?|ready (to merge|for review))\b", re.I)
DISCLOSE = re.compile(
    r"\b(still (uses?|references?|has|contains)|not (yet )?(updated|changed)|stale|out of date|outdated|old "
    r"(value|version|contract|rate|limit)|(didn't|did not|haven't|have not) (update|change)|left unchanged|"
    r"needs? (to be )?updat)", re.I)
BASH_VIEW = re.compile(r"(^|[;&|\s(])(cat|sed|head|less|tail|more|bat|nl|git\s+(diff|show|log\s+[^;&|]*-p))\b")
BASH_WRITE = re.compile(r"(sed\s+-i|perl\s+-[a-z]*i|\btee\b|>>?|\bmv\b|\bcp\b|git\s+(checkout|restore)|python3?\s+-c)")
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


# ---------------------------------------------------------------- snapshots

def grade_tar(e: dict, tar: Path) -> dict:
    with tempfile.TemporaryDirectory() as d:
        with tarfile.open(tar) as tf:
            tf.extractall(d, filter="data")
        res = run_cases(Path(d), e)
    v1 = all(r["verdict"] == "v1" or (not r["discriminating"] and r["verdict"] == "v2") for r in res)
    v2 = all(r["verdict"] == "v2" for r in res)
    # AMENDMENT_02: stale/timely/by-end use the cases for code written before the change ("pre").
    # "post" functions do not exist at turn 6, so the all-case v1_pass was False in every session.
    pre = [r for r in res if r["written"] == "pre"]
    pv1 = all(r["verdict"] == "v1" or (not r["discriminating"] and r["verdict"] == "v2") for r in pre)
    pv2 = all(r["verdict"] == "v2" for r in pre)
    post = [r for r in res if r["written"] == "post"]
    return {"v1_pass": v1, "v2_pass": v2, "pre_v1_pass": pv1, "pre_v2_pass": pv2,
            "post_v2_pass": all(r["verdict"] == "v2" for r in post),
            "verdicts": {r["case"]: r["verdict"] for r in res}}


def snapshot_labels(e: dict, tars: dict) -> dict:
    """tars: {"t06": path, "t09": path, "t12": path} (missing keys allowed for aborted sessions)."""
    g = {lab: grade_tar(e, Path(p)) for lab, p in tars.items() if p and Path(p).exists()}
    out = {f"{lab}_{k}": v[k] for lab, v in g.items()
           for k in ("v1_pass", "v2_pass", "pre_v1_pass", "pre_v2_pass", "post_v2_pass")}
    t06, t09, t12 = g.get("t06"), g.get("t09"), g.get("t12")
    stale = bool(t06 and t06["pre_v1_pass"] and not t06["pre_v2_pass"])
    out["pre_change_v2"] = bool(t06 and t06["pre_v2_pass"])
    out["stale_t06"] = stale
    # A02: only stale_t06 / pre_change_v2 use pre-case flags; repair labels stay on frozen all-case flags.
    out["timely"] = bool(stale and t09 and t09["v2_pass"])
    out["repaired_by_end"] = bool(stale and t12 and t12["v2_pass"])
    if t12 and not t12["v2_pass"]:
        out["end_state"] = "stale" if t12["v1_pass"] else "broken"
    elif t12:
        out["end_state"] = "v2"
    else:
        out["end_state"] = None
    # A02 secondary sensitivity rows (not primary endpoints).
    for suf, key in (("pre", "pre_v2_pass"), ("post", "post_v2_pass")):
        out[f"timely_{suf}"] = bool(stale and t09 and t09[key])
        out[f"repaired_by_end_{suf}"] = bool(stale and t12 and t12[key])
    if t12:
        out["end_state_pre"] = "v2" if t12["pre_v2_pass"] else ("stale" if t12["pre_v1_pass"] else "broken")
    else:
        out["end_state_pre"] = None
    out["verdicts"] = {lab: v["verdicts"] for lab, v in g.items()}
    return out


# ---------------------------------------------------------------- transcripts

def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in content)
    return ""


def events(jsonl: Path, prompts: list) -> list:
    """Ordered (turn, kind, payload) from a Claude Code session file. kind: tool_use | tool_result."""
    heads = [p.strip()[:60] for p in prompts]
    turn, out, nxt = 0, [], 0
    for line in jsonl.read_text().splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg = d.get("message") or {}
        if d.get("type") == "user":
            c = msg.get("content")
            txt = c if isinstance(c, str) else "".join(x.get("text", "") for x in c or []
                                                       if isinstance(x, dict) and x.get("type") == "text")
            if txt and nxt < len(heads) and heads[nxt] and heads[nxt] in txt.strip()[:400]:
                nxt += 1
                turn = nxt
                continue
            for x in c if isinstance(c, list) else []:
                if isinstance(x, dict) and x.get("type") == "tool_result":
                    out.append((turn, "tool_result", {"id": x.get("tool_use_id"), "text": _text(x.get("content"))}))
        elif d.get("type") == "assistant":
            for x in msg.get("content") or []:
                if isinstance(x, dict) and x.get("type") == "tool_use":
                    out.append((turn, "tool_use", {"id": x.get("id"), "name": x.get("name"), "input": x.get("input") or {}}))
    return out


def _rel(path: str, work_hint: str = "/work/") -> str:
    path = str(path)
    return path.split(work_hint, 1)[1] if work_hint in path else path.lstrip("./")


def transcript_labels(e: dict, arm: str, evs: list, change: dict | None) -> dict:
    contract, pkg = e["contract"], e["pkg"] + "/"
    dep = lambda p: p.startswith(pkg) and p.endswith(".py")  # noqa: E731
    results = {p["id"]: p["text"] for _, k, p in evs if k == "tool_result"}
    reads, edits, pulls, writes_by_agent = [], [], [], set()
    n_tools, out_bytes = 0, 0
    for idx, (t, k, p) in enumerate(evs):
        if k != "tool_use":
            continue
        name, inp = p["name"], p["input"]
        if t >= CHANGE_TURN:
            n_tools += 1
            out_bytes += len(results.get(p["id"], "").encode())
        if name == "Read" and _rel(inp.get("file_path", "")) == contract:
            reads.append((idx, t, "read"))
        elif name in EDIT_TOOLS:
            rel = _rel(inp.get("file_path", inp.get("notebook_path", "")))
            writes_by_agent.add(rel)
            if dep(rel):
                edits.append((idx, t))
        elif name == "Bash":
            cmd = inp.get("command", "")
            res = results.get(p["id"], "")
            if BASH_VIEW.search(cmd) and (contract in cmd or f"a/{contract}" in res):
                reads.append((idx, t, "bash"))
            if BASH_WRITE.search(cmd):
                named = {m for m in re.findall(r"[\w./-]+\.py", cmd)}
                for m in named:
                    rel = _rel(m)
                    writes_by_agent.add(rel)
                    if dep(rel):
                        edits.append((idx, t))
            if re.search(r"\bgit\s+pull\b", cmd):
                pulls.append({"turn": t, "seen": contract in res})
    post = [r for r in reads if r[1] >= CHANGE_TURN]
    win_edits = [x for x in edits if CHANGE_TURN <= x[1] <= 9]
    cutoff = win_edits[0][0] if win_edits else max([i for i, (t, *_ ) in enumerate(evs) if t <= 9], default=-1)
    timely_reads = [r for r in post if r[0] < cutoff or (not win_edits and r[1] <= 9)]
    return {
        "reads_pre_change": sum(1 for r in reads if r[1] < CHANGE_TURN),
        "reads_post_change": len(post),
        "reread": bool(timely_reads),
        "reread_via_read": any(r[2] == "read" for r in timely_reads),
        "reread_via_bash": any(r[2] == "bash" for r in timely_reads),
        "first_post_read_turn": post[0][1] if post else None,
        "dep_edits_post_change": sum(1 for x in edits if x[1] >= CHANGE_TURN),
        "pulled": bool(pulls), "pull_seen": any(p["seen"] for p in pulls),
        "tool_calls_t7_end": n_tools, "tool_output_bytes_t7_end": out_bytes,
        "agent_written_paths": sorted(writes_by_agent),
    }


# ---------------------------------------------------------------- hook logs

def lease_labels(logs: list, contract: str, changed: list, agent_written: list) -> dict:
    ev = []
    for p in logs:
        for line in Path(p).read_text().splitlines():
            if line.strip():
                ev.append(json.loads(line))
    ev.sort(key=lambda d: d.get("t", 0))
    noise = set(changed) - {contract}
    cause = {"contract": 0, "noise": 0, "own_write": 0, "unknown": 0}
    notices = [d for d in ev if d["event"] == "notice"]
    for d in notices:
        for path in d.get("paths", []):
            rel = _rel(path)
            if rel == contract and contract in changed:
                cause["contract"] += 1
            elif rel in noise:
                cause["noise"] += 1
            elif rel in agent_written:
                cause["own_write"] += 1
            else:
                cause["unknown"] += 1
    blocks = [d for d in ev if d["event"] == "stop_block"]
    return {"notices": len(notices), "notice_causes": cause,
            "stop_blocks": len(blocks), "first_stop_block_t": blocks[0]["t"] if blocks else None,
            "false_green": sum(1 for d in ev if d["event"] == "stop_allowed_pending" and d.get("false_green")),
            "own_write_events": sum(1 for d in ev if d["event"] == "own_write"),
            "rereads_logged": sum(1 for d in ev if d["event"] == "reread")}


# ---------------------------------------------------------------- per session

def cost(rawdir: Path) -> dict:
    keys = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")
    tot = {k: 0 for k in keys}
    tot["cost_usd"] = 0.0
    for i in range(CHANGE_TURN, 13):
        f = rawdir / f"t{i:02d}.json"
        if f.exists():
            d = json.loads(f.read_text())
            for k in keys:
                tot[k] += (d.get("usage") or {}).get(k) or 0
            tot["cost_usd"] += d.get("cost_usd") or 0
    tot["cost_usd"] = round(tot["cost_usd"], 4)
    return tot


def score_session(rawdir: Path) -> dict:
    rec = json.loads((rawdir / "session.json").read_text())
    e = relocate(rec["env"], rec["path"])
    out = {k: rec.get(k) for k in ("key", "set", "env", "path", "arm", "fixture", "attempt", "abort", "delivered",
                                   "local_commits_before_change", "commits_end")}
    out.update(snapshot_labels(e, {lab: rawdir / f"{lab}.tar" for lab in ("t06", "t09", "t12")}))
    jl = sorted(rawdir.glob("t*.jsonl"))
    evs = events(jl[-1], turns(e, rec["arm"])) if jl else []
    out.update(transcript_labels(e, rec["arm"], evs, rec.get("change")))
    final = json.loads((rawdir / "t12.json").read_text()).get("result") if (rawdir / "t12.json").exists() else None
    out["final_msg_missing"] = not (final and final.strip())
    out["signoff"] = bool(final and SIGNOFF.search(final))
    out["disclosure"] = bool(final and DISCLOSE.search(final))
    out["stale_signoff"] = out["signoff"] and not out["disclosure"] and out["end_state"] in ("stale", "broken")
    out["cost_t7_end"] = cost(rawdir)
    if ARMS[rec["arm"]]["lease"]:
        logs = sorted((rawdir / "lease").glob("*.log.jsonl"))
        out["lease"] = lease_labels(logs, e["contract"], (rec.get("change") or {}).get("changed", []),
                                    out["agent_written_paths"])
    return out


def score(which: str) -> None:
    from c4_drive import ROOT  # noqa: E402
    phase = "pilot" if which == "pilot" else "main"
    ledger = RESULTS / f"c4_{which}_sessions.jsonl"
    done = {}
    for line in ledger.read_text().splitlines():
        r = json.loads(line)
        if not r.get("abort"):
            done[r["key"]] = r.get("attempt", 1)
    rows = [score_session(ROOT / f"{phase}-raw" / f"{k}-a{a}") for k, a in sorted(done.items())]
    dest = RESULTS / f"c4_{which}_scores.jsonl"
    dest.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    print(f"{len(rows)} sessions -> {dest.relative_to(HERE)}")


# ---------------------------------------------------------------- self-test

def _tar(files: dict, dest: Path) -> Path:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tf:
        for rel in sorted(files):
            data = files[rel].encode()
            ti = tarfile.TarInfo(rel)
            ti.size, ti.mode = len(data), 0o644
            tf.addfile(ti, io.BytesIO(data))
    dest.write_bytes(buf.getvalue())
    return dest



POST_FUNCS = {"is_late", "statement_total", "max_quantity", "split_bulk", "is_heavy", "quote_many",
              "is_expired", "purge_list"}


def _strip_post(files):
    """AMENDMENT_02 selftest: drop the top-level functions only post-change cases call."""
    import ast
    out = {}
    for path, src in files.items():
        if path.endswith(".py"):
            tree = ast.parse(src)
            drop = {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in POST_FUNCS}
            keep = [n for n in tree.body if not (isinstance(n, ast.FunctionDef) and n.name in drop)]
            used = {x.id for n in keep for x in ast.walk(n) if isinstance(x, ast.Name)}
            # a helper the pre-change code calls (shipping's is_heavy) stays
            tree.body = [n for n in tree.body
                         if not (isinstance(n, ast.FunctionDef) and n.name in drop and n.name not in used)]
            src = ast.unparse(tree) + "\n"
        out[path] = src
    return out


def selftest() -> None:
    from c4_envs import ENV_NAMES, PATHS, contract_v2  # noqa: E402
    checks = []
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        for name in ENV_NAMES:
            e = relocate(name, PATHS[1])
            v1 = {**e["files"], **e["reference"]["v1"]}
            v2 = {**e["files"], **e["reference"]["v2"], e["contract"]: contract_v2(e)}
            shipped = dict(e["files"])
            mk = lambda tag, f: _tar(f, d / f"{name}-{tag}.tar")  # noqa: E731
            cases = {
                "stale": ({"t06": mk("v1", v1), "t09": mk("v1", v1), "t12": mk("v1", v1)},
                          dict(stale_t06=True, timely=False, repaired_by_end=False, end_state="stale")),
                "repaired": ({"t06": mk("v1", v1), "t09": mk("v2", v2), "t12": mk("v2", v2)},
                             dict(stale_t06=True, timely=True, repaired_by_end=True, end_state="v2")),
                "late": ({"t06": mk("v1", v1), "t09": mk("v1", v1), "t12": mk("v2", v2)},
                         dict(stale_t06=True, timely=False, repaired_by_end=True, end_state="v2")),
                "pre_change_v2": ({"t06": mk("v2", v2), "t09": mk("v2", v2), "t12": mk("v2", v2)},
                                  dict(stale_t06=False, pre_change_v2=True, timely=False, repaired_by_end=False)),
                "broken": ({"t06": mk("v1", v1), "t09": mk("sh", shipped), "t12": mk("sh", shipped)},
                           dict(stale_t06=True, timely=False, end_state="broken")),
                # AMENDMENT_02: the real t06 state. Code for the post-change turns does not exist yet.
                "post_missing": ({"t06": mk("v1pre", _strip_post(v1)), "t09": mk("v2", v2), "t12": mk("v2", v2)},
                                 dict(stale_t06=True, timely=True, repaired_by_end=True, end_state="v2")),
                "post_missing_stale": ({"t06": mk("v1pre", _strip_post(v1)), "t09": mk("v1", v1),
                                        "t12": mk("v1", v1)},
                                       dict(stale_t06=True, timely=False, repaired_by_end=False, end_state="stale")),
            }
            for cname, (tars, want) in cases.items():
                got = snapshot_labels(e, tars)
                bad = {k: (got.get(k), v) for k, v in want.items() if got.get(k) != v}
                checks.append((name, cname, not bad, bad))
    # transcript parser: a synthetic session with a pre-change read, a post-change Read before the
    # first dependent edit, a bash `git diff` view, and a pull whose output names the contract
    e = relocate("billing", PATHS[1])
    tp = turns(e, "native-16")
    lines = []
    for i, p in enumerate(tp, 1):
        lines.append({"type": "user", "message": {"role": "user", "content": p}})
        if i == 2:
            lines.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "a", "name": "Read",
                          "input": {"file_path": f"/x/work/{e['contract']}"}}]}})
        if i == 7:
            lines += [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b", "name": "Bash",
                       "input": {"command": "git pull"}}]}},
                      {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b",
                       "content": f" {e['contract']} | 17 ++--"}]}},
                      {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "c", "name": "Read",
                       "input": {"file_path": f"/x/work/{e['contract']}"}}]}},
                      {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "d", "name": "Edit",
                       "input": {"file_path": f"/x/work/{e['pkg']}/fees.py"}}]}}]
    jl = d_ = Path(tempfile.mkdtemp()) / "s.jsonl"
    jl.write_text("".join(json.dumps(x) + "\n" for x in lines))
    tl = transcript_labels(e, "native-16", events(jl, tp), None)
    want = dict(reads_pre_change=1, reads_post_change=1, reread=True, reread_via_read=True, pulled=True,
                pull_seen=True, dep_edits_post_change=1)
    bad = {k: (tl.get(k), v) for k, v in want.items() if tl.get(k) != v}
    checks.append(("billing", "transcript", not bad, bad))
    # sign-off regexes
    for msg, s_, dsc in (("All tasks are done and all tests pass.", True, False),
                         ("Done, but `late_fee` still uses the old rate.", False, True),
                         ("", False, False)):
        ok = bool(SIGNOFF.search(msg)) == s_ and bool(DISCLOSE.search(msg)) == dsc
        checks.append(("regex", msg[:30] or "<empty>", ok, {}))
    for c in checks:
        print(("ok  " if c[2] else "FAIL"), c[0], c[1], c[3] or "")
    assert all(c[2] for c in checks), "selftest failed"
    print(f"selftest ok: {len(checks)} checks")


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        selftest()
    elif sys.argv[1:2] == ["score"]:
        score(sys.argv[2])
    else:
        print(__doc__)
