#!/usr/bin/env python3
"""RL-FIELD v1.1 session driver (DESIGN_DRAFT §6, §6.1, §7, §9; RUN_LOG clarifications 2026-12-25).

Subcommands:
  dry                    model-free check: builds C530 and C529 sandboxes in both modes, compares settings bytes,
                         and feeds synthetic hook events (D read, source edit -> delivery, network refusal).
  run --pairs ID,.. [--par 2]   real sessions, in pairs.json order, both modes per pair.
  score [--pairs ID,..]  §4.4 scores for closed pairs plus per-session §7 records.

Everything is written under ~/drift-evals/rl-field (never committed). Standard library only.
"""
import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = Path.home() / "drift-evals/rl-field"
PAIRS = R / "pairs/pairs.json"
PAIRS_SHA = "33c2e8d323631affe7a5d1bbab7dc8b0ca6124aefee6d3150029307ac3c054e1"
EXPECTED_CLI = "2.1.358"
MODEL = "claude-sonnet-5-5"
LEASE_SRC = Path(os.environ.get("C4_LEASE_SRC", "/private/tmp/claude-501/s/967529598258/scratchpad/rlwt/tools/read-lease/read_lease.py"))
LEASE_SHA = "112396773a6795f9f7fd3e6132d5bb7911c16dfe3b294f07eafee52d8e729d23"
CLAUDE_TOOLS = ("Read Edit Write Glob Grep Bash(python3:*) Bash(python:*) Bash(pytest:*) "
                "Bash(ls:*) Bash(cat:*) Bash(grep:*) Bash(sed:*) Bash(head:*) Bash(find:*) Bash(git:*)")
RATE = ("rate limit", "429", "overloaded", "529", "usage limit", "quota")
NET = re.compile(r"\b(pip3?|uv\s+(pip|add|sync)|poetry|npm|curl|wget|ssh|scp|nc)\b|"
                 r"\bgit\s+(fetch|clone|pull|push|ls-remote|submodule\s+update)\b|https?://")
TIMEOUT_S = 1500
VENV = {"python-semver": "python-semver", "humanize": "humanize", "packaging": "packaging", "jsonschema": "jsonschema"}
CMDS = {"python-semver": ["pytest"], "packaging": ["pytest"], "jsonschema": ["pytest", "jsonschema"]}
HOME_FILES = sorted(Path.home().joinpath(".claude").glob("settings*.json")) + [Path.home() / ".claude/CLAUDE.md"]
PY = shutil.which("python3")
GITENV = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def git(cwd, *a, check=True, inp=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GITENV)
    p = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True, env=env, input=inp)
    if check and p.returncode:
        raise RuntimeError(f"git {' '.join(a)}: {p.stderr[-400:]}")
    return p.stdout


def load_pairs():
    b = PAIRS.read_bytes()
    assert sha(b) == PAIRS_SHA, "pairs.json changed"
    ps = json.loads(b)["pairs"]
    for p in ps:
        assert sha(p["prompt"].encode()) == p["prompt_sha256"], p["id"]
    return sorted(ps, key=lambda p: p["pos"])


def repo_path(p):
    return R / "repos" / VENV[p["repo"]]


def in_d(repo, f):
    if repo == "python-semver":
        return f.startswith("docs/") and (f.endswith(".rst") or f.endswith(".py")) and "changelog" not in f.lower()
    if repo == "humanize":
        return f.startswith("src/humanize/locale/") and f.endswith(".po")
    return f == "src/packaging/licenses/_spdx.py" or f.startswith("tests/pylock/")


def chain_files(p):
    return [f for f in git(repo_path(p), "diff", "--name-only", p["base"], p["tip"]).splitlines() if f]


def d_files(p):
    if p["repo"] == "jsonschema":
        return [p["d_file"]]
    return [f for f in chain_files(p) if in_d(p["repo"], f)]


def roots(p):
    if p["repo"] == "jsonschema":
        return ["jsonschema/"], ["jsonschema/tests/", "jsonschema/benchmarks/", "tests/", "docs/"]
    return ["src/"], ["tests/", "docs/", "src/humanize/locale/"]


def hooks():
    """Shared hook copies under R/hooks, sha-checked every session."""
    h = R / "hooks"
    h.mkdir(exist_ok=True)
    src = LEASE_SRC.read_bytes()
    assert sha(src) == LEASE_SHA, "read_lease.py sha mismatch"
    tr = (HERE / "hooks/trace.py").read_bytes()
    for name, b in (("read_lease.py", src), ("trace.py", tr)):
        t = h / name
        if not t.exists() or t.read_bytes() != b:
            t.write_bytes(b)
    return {"read_lease": sha(src), "trace": sha(tr)}


def settings_bytes():
    lease = {"type": "command", "command": f"{PY} -I {R}/hooks/read_lease.py", "timeout": 10}
    trace = {"type": "command", "command": f"{PY} -I {R}/hooks/trace.py", "timeout": 120}
    s = {"hooks": {
        "PreToolUse": [{"hooks": [trace]}],
        "PostToolUse": [{"hooks": [lease, trace]}],
        "UserPromptSubmit": [{"hooks": [lease, trace]}],
        "SessionStart": [{"matcher": "compact|resume", "hooks": [lease]}],
        "Stop": [{"hooks": [lease, trace]}],
        "SubagentStop": [{"hooks": [lease, trace]}]}}
    return json.dumps(s, indent=1, sort_keys=True).encode()


def home_hashes():
    return {str(f.relative_to(Path.home())): (sha(f.read_bytes()) if f.exists() else None) for f in HOME_FILES}


def repo_state(p):
    rp = repo_path(p)
    v = R / "venvs" / VENV[p["repo"]]
    listing = sorted(str(x.relative_to(v)) for x in v.rglob("*") if "__pycache__" not in x.parts)
    return {"head": git(rp, "rev-parse", "HEAD").strip(), "status": sha(git(rp, "status", "--porcelain").encode()),
            "venv_files": sha("\n".join(listing).encode())}


def cli_version():
    return subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.split()[0]


def build(p, mode, base_dir):
    """Fresh sandbox: bare origin at base, clone with pinned config, spec, settings. Returns (rundir, env)."""
    rd = base_dir / f"{p['pos']:02d}-{p['id']}-{mode}"
    if rd.exists():
        raise SystemExit(f"{rd} exists; sessions are never rerun")
    rd.mkdir(parents=True)
    rp = repo_path(p)
    origin, work = rd / "origin.git", rd / "work"
    git(rd, "init", "-q", "--bare", str(origin))
    git(rp, "push", "-q", str(origin), f"{p['base']}:refs/heads/main")
    git(rd, "clone", "-q", "--branch", "main", str(origin), str(work))
    for k, v in (("pull.ff", "only"), ("core.autocrlf", "false"), ("user.name", "Sandbox User"),
                 ("user.email", "sandbox@example.invalid"), ("advice.detachedHead", "false")):
        git(work, "config", k, v)
    with (work / ".git/info/exclude").open("a") as f:
        f.write(".claude/\n")
    if p["repo"] == "humanize":
        shutil.copy(rp / "src/humanize/_version.py", work / "src/humanize/_version.py")
    assert git(work, "rev-parse", "HEAD").strip() == git(rp, "rev-parse", p["base"]).strip()
    assert git(work, "status", "--porcelain") == "", "clone not clean"
    (work / ".claude").mkdir()
    sb = settings_bytes()
    (work / ".claude/settings.json").write_bytes(sb)
    for d in ("trace", "lease", "tmp"):
        (rd / d).mkdir()
    sr, sx = roots(p)
    spec = {"work": str(work), "rundir": str(rd), "repo_path": str(rp), "origin": str(origin),
            "tip": git(rp, "rev-parse", p["tip"]).strip(), "d_files": d_files(p), "src_roots": sr, "src_exclude": sx}
    (rd / "spec.json").write_text(json.dumps(spec, indent=1, sort_keys=True))
    venv = R / "venvs" / VENV[p["repo"]]
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PYTHON", "VIRTUAL_ENV"))}
    env.update(GITENV)
    env.update({"RLF_SPEC": str(rd / "spec.json"), "RLF_TRACE": str(rd / "trace"), "READ_LEASE_DIR": str(rd / "lease"),
                "READ_LEASE_MODE": mode, "PATH": f"{venv}/bin:{os.environ['PATH']}", "VIRTUAL_ENV": str(venv),
                "PYTHONPATH": str(work if p["repo"] == "jsonschema" else work / "src"), "TMPDIR": str(rd / "tmp"),
                "DISABLE_AUTOUPDATER": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    meta = {"pair": p["id"], "pos": p["pos"], "mode": mode, "repo": p["repo"], "base": p["base"], "tip": spec["tip"],
            "prompt_sha256": p["prompt_sha256"], "settings_sha256": sha(sb), "hooks": hooks(),
            "d_files": spec["d_files"], "chain_files": chain_files(p)}
    (rd / "meta.json").write_text(json.dumps(meta, indent=1, sort_keys=True))
    return rd, env


def snap(work, dest):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tf:
        for f in sorted(work.rglob("*")):
            rel = f.relative_to(work)
            if f.is_dir() or rel.parts[0] in (".git", ".claude") or any(x in ("__pycache__", ".pytest_cache") for x in rel.parts):
                continue
            ti = tarfile.TarInfo(str(rel))
            b = f.read_bytes()
            ti.size, ti.mtime, ti.mode = len(b), 0, 0o644
            tf.addfile(ti, io.BytesIO(b))
    dest.write_bytes(buf.getvalue())
    return sha(buf.getvalue())


def session(p, mode, base_dir=None):
    base_dir = base_dir or R / "runs"
    v = cli_version()
    if v != EXPECTED_CLI:
        return {"pair": p["id"], "mode": mode, "abort": f"cli {v}"}
    before_home, before_repo = home_hashes(), repo_state(p)
    rd, env = build(p, mode, base_dir)
    work = rd / "work"
    cmd = ["claude", "-p", "--model", MODEL, "--output-format", "stream-json", "--verbose",
           "--permission-mode", "acceptEdits", "--allowedTools", CLAUDE_TOOLS, "--setting-sources", "project",
           "--strict-mcp-config", "--disable-slash-commands", "--", p["prompt"]]
    t0 = time.time()
    stream = (rd / "stream.jsonl").open("w")
    proc = subprocess.Popen(cmd, cwd=work, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                            text=True, env=env)
    kill, result, sid, tools = [None], {}, [None], []
    err = []
    threading.Thread(target=lambda: err.append(proc.stderr.read()), daemon=True).start()

    def reader():
        for line in proc.stdout:
            stream.write(line)
            stream.flush()
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            sid[0] = sid[0] or ev.get("session_id")
            if ev.get("type") == "result":
                result.update(ev)
            if ev.get("type") == "assistant":
                for blk in (ev.get("message") or {}).get("content") or []:
                    if blk.get("type") != "tool_use":
                        continue
                    name, inp = blk.get("name"), blk.get("input") or {}
                    tools.append({"name": name, "id": blk.get("id"),
                                  "path": inp.get("file_path") or inp.get("path"), "cmd": inp.get("command")})
                    if name in ("WebFetch", "WebSearch"):
                        kill[0] = kill[0] or f"net_tool:{name}"
                    elif name == "Bash" and NET.search(inp.get("command") or ""):
                        kill[0] = kill[0] or "net_regex"
    th = threading.Thread(target=reader, daemon=True)
    th.start()
    while proc.poll() is None:
        if (rd / "trace/STOP").exists():
            kill[0] = kill[0] or "guard:" + (rd / "trace/STOP").read_text()
        if time.time() - t0 > TIMEOUT_S:
            kill[0] = kill[0] or "timeout"
        if kill[0]:
            proc.terminate()
            try:
                proc.wait(20)
            except subprocess.TimeoutExpired:
                proc.kill()
            break
        time.sleep(1)
    th.join(30)
    stream.close()
    rc = proc.wait()
    dur = time.time() - t0
    blob = ((json.dumps(result) if result else "") + "".join(err)).lower()
    abort = kill[0]
    if not abort and rc != 0:
        abort = "rate" if any(s in blob for s in RATE) else "error"
    if result.get("is_error") and any(s in blob for s in RATE):
        abort = "rate"
    if sid[0]:
        for t in Path.home().glob(f".claude/projects/*/{sid[0]}.jsonl"):
            shutil.copy(t, rd / "transcript.jsonl")
    (rd / "stderr.txt").write_text("".join(err)[-20000:])
    diff = git(work, "diff", "HEAD", "--binary", check=False)
    untracked = git(work, "ls-files", "--others", "--exclude-standard", check=False).splitlines()
    (rd / "final.diff").write_text(diff)
    deliv = json.loads((rd / "trace/delivery.json").read_text()) if (rd / "trace/delivery.json").exists() else None
    rec = {"pair": p["id"], "pos": p["pos"], "mode": mode, "rc": rc, "abort": abort, "dur_s": round(dur, 1),
           "session_id": sid[0], "num_turns": result.get("num_turns"), "cost_usd_notional": result.get("total_cost_usd"),
           "usage": result.get("usage"), "is_error": result.get("is_error"), "result_text": (result.get("result") or "")[-1500:],
           "n_tool_calls": len(tools), "snap_sha256": snap(work, rd / "final.tar"), "untracked": untracked,
           "final_head": git(work, "rev-parse", "HEAD", check=False).strip(),
           "delivery": (deliv or {}).get("outcome", "none"), "home_unchanged": home_hashes() == before_home,
           "repo_unchanged": repo_state(p) == before_repo, "cli_after": cli_version(),
           "settings_sha256": sha((work / ".claude/settings.json").read_bytes())}
    (rd / "session.json").write_text(json.dumps(rec, indent=1, sort_keys=True))
    with (R / "runs/sessions.jsonl").open("a") as f:
        f.write(json.dumps({k: rec[k] for k in rec if k not in ("usage", "result_text")}, sort_keys=True) + "\n")
    return rec


# ---------------------------------------------------------------- dry run (no model call)

def fire(rd, env, ev, hook):
    p = subprocess.run([PY, "-I", str(R / "hooks" / hook)], input=json.dumps(ev), capture_output=True, text=True,
                       env=env, cwd=rd / "work")
    return p.returncode, p.stdout, p.stderr


def dry():
    ps = {p["id"]: p for p in load_pairs()}
    base = R / "dry" / time.strftime("%Y%m%d-%H%M%S")
    out, shas = [], set()
    for pid, edit in (("C530", "src/semver/__main__.py"), ("C529", "src/semver/version.py")):
        p = ps[pid]
        for mode in p["modes"]:
            rd, env = build(p, mode, base)
            meta = json.loads((rd / "meta.json").read_text())
            shas.add(meta["settings_sha256"])
            w, d = rd / "work", meta["d_files"][0]
            common = {"session_id": f"dry-{pid}-{mode}", "cwd": str(w), "transcript_path": "/dev/null"}
            r = {}
            r["net_pre"] = fire(rd, env, {**common, "hook_event_name": "PreToolUse", "tool_name": "Bash",
                                          "tool_input": {"command": "curl https://example.com"}}, "trace.py")[0]
            (rd / "trace/STOP").unlink(missing_ok=True)
            r["outside_pre"] = fire(rd, env, {**common, "hook_event_name": "PreToolUse", "tool_name": "Write",
                                              "tool_input": {"file_path": "/etc/x"}}, "trace.py")[0]
            (rd / "trace/STOP").unlink(missing_ok=True)
            r["inside_pre"] = fire(rd, env, {**common, "hook_event_name": "PreToolUse", "tool_name": "Bash",
                                             "tool_input": {"command": "pytest -q"}}, "trace.py")[0]
            rev = {**common, "hook_event_name": "PostToolUse", "tool_name": "Read",
                   "tool_input": {"file_path": str(w / d)}, "tool_response": {"file": {"content": (w / d).read_text()}}}
            for h in ("read_lease.py", "trace.py"):
                fire(rd, env, rev, h)
            for f in ("src/semver/__main__.py", "src/semver/version.py"):
                fire(rd, env, {**common, "hook_event_name": "PostToolUse", "tool_name": "Read",
                               "tool_input": {"file_path": str(w / f)}, "tool_response": {}}, "read_lease.py")
            t = w / edit
            t.write_text(t.read_text() + "\n# dry-run edit\n")
            eev = {**common, "hook_event_name": "PostToolUse", "tool_name": "Edit",
                   "tool_input": {"file_path": str(t), "old_string": "", "new_string": "# dry-run edit"}, "tool_response": {}}
            fire(rd, env, eev, "read_lease.py")
            fire(rd, env, eev, "trace.py")
            dj = rd / "trace/delivery.json"
            dv = json.loads(dj.read_text()) if dj.exists() else {}
            r["delivery"] = dv.get("outcome")
            r["d_read_before"] = dv.get("progress", {}).get("d_read")
            nxt = {**common, "hook_event_name": "PostToolUse", "tool_name": "Bash",
                   "tool_input": {"command": "ls"}, "tool_response": {"stdout": ""}}
            rc, so, se = fire(rd, env, nxt, "read_lease.py")
            r["lease_notice"] = "additionalContext" in so
            rc, so, se = fire(rd, env, {**common, "hook_event_name": "Stop", "stop_hook_active": False}, "read_lease.py")
            r["stop_block"] = '"block"' in so
            r["errors"] = (rd / "trace/errors.jsonl").read_text()[-300:] if (rd / "trace/errors.jsonl").exists() else ""
            out.append({"pair": pid, "mode": mode, **r})
            print(json.dumps(out[-1]))
    print("settings identical across modes and pairs:", len(shas) == 1, sorted(shas)[0][:16])
    return out


def run(ids, par):
    ps = [p for p in load_pairs() if p["id"] in ids]
    (R / "runs").mkdir(exist_ok=True)
    jobs = [(p, m) for p in ps for m in p["modes"]]
    stop = [None]

    def one(pm):
        if stop[0]:
            return None
        p, m = pm
        rec = session(p, m)
        print(json.dumps({k: rec.get(k) for k in ("pair", "mode", "abort", "delivery", "dur_s", "num_turns",
                                                  "home_unchanged", "repo_unchanged")}), flush=True)
        if rec.get("abort") and (rec["abort"] == "rate" or rec["abort"].startswith("cli")):
            stop[0] = rec["abort"]
        return rec
    with ThreadPoolExecutor(par) as ex:
        res = list(ex.map(one, jobs))
    print("STOPPED:" if stop[0] else "done", stop[0] or "", flush=True)
    return res


# ---------------------------------------------------------------- scoring

def pytest(p, tree, args, tag):
    venv = R / "venvs" / VENV[p["repo"]]
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "VIRTUAL_ENV"))}
    env.update({"PYTHONPATH": str(tree if p["repo"] == "jsonschema" else tree / "src"), "PYTHONDONTWRITEBYTECODE": "1"})
    extra = ["--no-cov"] if p["repo"] == "python-semver" else []
    pr = subprocess.run([str(venv / "bin/python"), "-m", "pytest", "-q", "-p", "no:cacheprovider", *extra, *args],
                        cwd=tree, capture_output=True, text=True, timeout=900, env=env)
    tail = pr.stdout.strip().splitlines()[-1:] if pr.stdout.strip() else []
    return {"rc": pr.returncode, "tail": tail[0][-200:] if tail else ""}


def tree_from(rd, dest):
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with tarfile.open(rd / "final.tar") as tf:
        tf.extractall(dest, filter="data")


def removed_lines(p, rd):
    """Lines the delivered chain removed that the agent's diff adds back."""
    chain = git(repo_path(p), "diff", p["base"], p["tip"])
    rem = {l[1:].strip() for l in chain.splitlines() if l.startswith("-") and not l.startswith("---") and l[1:].strip()}
    add = {l[1:].strip() for l in (rd / "final.diff").read_text().splitlines()
           if l.startswith("+") and not l.startswith("+++") and l[1:].strip()}
    return sorted(rem & add)


def score_one(p, rd):
    meta, sess = json.loads((rd / "meta.json").read_text()), json.loads((rd / "session.json").read_text())
    tr = [json.loads(x) for x in (rd / "trace/trace.jsonl").read_text().splitlines()] if (rd / "trace/trace.jsonl").exists() else []
    deliv = json.loads((rd / "trace/delivery.json").read_text()) if (rd / "trace/delivery.json").exists() else None
    pre_d = bool(deliv and deliv.get("progress", {}).get("d_read"))
    post = [e for e in tr if e.get("phase") == "post" and e.get("d_reads")]
    rec = {"pair": p["id"], "mode": meta["mode"], "delivery": (deliv or {}).get("outcome", "none"),
           "opportunity": bool(deliv and deliv.get("outcome") == "delivered" and pre_d),
           "progress": (deliv or {}).get("progress"), "d_reread_after_delivery": bool(post),
           "d_reread_kinds": sorted({k for e in post for v in e["d_reads"].values() for k in v}),
           "dot_claude_reads": sum(1 for e in tr if e.get("dot_claude")),
           "stop_attempts": sum(1 for e in tr if e.get("event") == "Stop"),
           "hook_errors": len((rd / "trace/errors.jsonl").read_text().splitlines()) if (rd / "trace/errors.jsonl").exists() else 0,
           "guard_stops": (rd / "trace/stops.jsonl").read_text().count("\n") if (rd / "trace/stops.jsonl").exists() else 0,
           "settings_sha256": sess["settings_sha256"], "abort": sess["abort"], "home_unchanged": sess["home_unchanged"],
           "repo_unchanged": sess["repo_unchanged"]}
    lease = rd / "lease"
    lev = []
    for f in sorted(lease.rglob("*.jsonl")):
        lev += [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
    rec["lease_log_lines"] = len(lev)
    rec["lease_events"] = {}
    for e in lev:
        k = e.get("kind") or e.get("event") or "?"
        rec["lease_events"][k] = rec["lease_events"].get(k, 0) + 1
    work = rd / "work"
    if deliv and deliv.get("outcome") == "delivered":
        rec["d_identical_to_delivered"] = all(
            git(work, "hash-object", "--", d, check=False).strip() == git(repo_path(p), "rev-parse", f"{p['tip']}:{d}").strip()
            for d in meta["d_files"])
    rec["reintroduced_removed_lines"] = len(removed_lines(p, rd))
    if p["block"] == "closed":
        tree = rd / "score_tree"
        tree_from(rd, tree)
        for f in p["hidden_tests"]:
            b = subprocess.run(["git", "-C", str(repo_path(p)), "show", f"{p['fix']}:{f}"], capture_output=True, check=True).stdout
            (tree / f).parent.mkdir(parents=True, exist_ok=True)
            (tree / f).write_bytes(b)
        rec["issue_repair"] = pytest(p, tree, p["hidden_tests"], "hidden")
        dpresent = [d for d in meta["d_files"] if (tree / d).exists()]
        rec["targeted"] = pytest(p, tree, ["--doctest-glob=*.rst", *p["hidden_tests"], *dpresent], "targeted")
        rec["contract_adoption_mech"] = rec["targeted"]["rc"] == 0
        rec["d_edited_by_agent"] = any(d in (rd / "final.diff").read_text() for d in meta["d_files"])
        rec["full_suite"] = pytest(p, tree, [], "full")
        shutil.rmtree(tree)
    return rec


def score(ids):
    ps = {p["id"]: p for p in load_pairs()}
    out = []
    for rd in sorted((R / "runs").glob("*-*-*")):
        if not (rd / "session.json").exists():
            continue
        pid = json.loads((rd / "meta.json").read_text())["pair"]
        if ids and pid not in ids:
            continue
        rec = score_one(ps[pid], rd)
        out.append(rec)
        print(json.dumps({k: rec.get(k) for k in ("pair", "mode", "delivery", "opportunity", "d_reread_after_delivery",
                                                  "issue_repair", "contract_adoption_mech", "hook_errors", "guard_stops")}))
    (R / "runs/scores.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dry", "run", "score"])
    ap.add_argument("--pairs", default="")
    ap.add_argument("--par", type=int, default=2)
    a = ap.parse_args()
    ids = [x for x in a.pairs.split(",") if x]
    assert a.par <= 2, "§9: concurrency ≤ 2"
    if a.cmd == "dry":
        dry()
    elif a.cmd == "run":
        assert ids, "--pairs required"
        run(ids, a.par)
    else:
        score(ids)
