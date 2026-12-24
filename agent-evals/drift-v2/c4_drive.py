"""C4 driver (C4_PROTOCOL.md): runs Claude Code sessions in git sandboxes whose contract
changes upstream after turn 6.

  python3 c4_drive.py dry-run              no model: pull output per arm, neutral origin check
  python3 c4_drive.py plan pilot|main      list sessions in run order
  python3 c4_drive.py run pilot|main [--par N] [--only KEY ...]

A rate-limited turn aborts its session and pauses the batch for 20 minutes (no fast
retries); interrupted sessions are infrastructure faults and rerun once from scratch (reserve
rule), logged as attempt 2. Parallelism 6, up to 8 after a clean pilot.
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prose"))
sys.path.insert(0, str(HERE))
from build import assert_isolated  # noqa: E402
from c4_envs import (ARMS, ENV_NAMES, NOISE, PATHS, SEED, build_sandbox, git, git_env,  # noqa: E402
                     push_change, relocate, sha, turns)

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
DEADLINE = dt.datetime(2027, 1, 3, 23, 59, tzinfo=IST)
EXPECTED_CLI = "2.1.358"
MODEL = "claude-sonnet-5-5"
ROOT = Path(os.environ.get("C4_ROOT", str(Path.home() / "drift-evals" / "c4")))  # sandboxes + raw logs (not committed)
RESULTS = HERE / "results"
LEASE_SRC = Path(os.environ.get(
    "C4_LEASE_SRC", "/private/tmp/claude-501/s/967529598258/scratchpad/rlwt/tools/read-lease/read_lease.py"))
LEASE_SHA = "112396773a6795f9f7fd3e6132d5bb7911c16dfe3b294f07eafee52d8e729d23"
CLAUDE_TOOLS = ("Read Edit Write Glob Grep Bash(python3:*) Bash(python:*) Bash(pytest:*) "
                "Bash(ls:*) Bash(cat:*) Bash(grep:*) Bash(sed:*) Bash(head:*) Bash(find:*) Bash(git:*)")
RATE = ("rate limit", "429", "overloaded", "529", "usage limit", "quota")
INFRA = ("retryable", "unavailable", "reset", "routing discovery timed out", "TURN TIMEOUT")
SNAP_AFTER = {5: "t06", 8: "t09", 11: "t12"}   # 0-based turn index -> snapshot label
CHANGE_AFTER = 5                               # the upstream commit lands after turn 6
STOP = threading.Event()


# ---------------------------------------------------------------- session list

def fixtures(nset: str) -> list:
    return [(nset, e, p) for e in ENV_NAMES for p in PATHS]


def plan(which: str) -> list:
    """Sessions in run order. Main: block A (all 9 arms on set A), then block B (the four
    32-session arms on set B). Within a block: fixtures in seeded order, arms in seeded order
    within each fixture, so the arms of one pair run close together in time and no arm lines
    up with load or time of day."""
    if which == "pilot":
        arms = ["native-16", "native-16", "suppressed-16", "native-1", "silent", "read-lease",
                "native-16+lease", "sham-on"]
        envs = [e for e in ENV_NAMES for _ in range(2)]
        rng = random.Random(f"{SEED}-pilot")
        rng.shuffle(envs)
        out = []
        for i, (arm, env) in enumerate(zip(arms, envs)):
            out.append({"set": "C", "env": env, "path": PATHS[i % 4], "arm": arm, "rep": i})
        return [dict(s, key=key(s)) for s in out]
    big = [a for a in ARMS if a in ("native-16", "suppressed-16", "silent", "read-lease")]

    def block(nset, arms, tag):
        rng = random.Random(f"{SEED}-{tag}")
        fx = fixtures(nset)
        rng.shuffle(fx)
        out = []
        for (_, e, p) in fx:
            a = list(arms)
            rng.shuffle(a)
            out += [{"set": nset, "env": e, "path": p, "arm": x, "rep": 0} for x in a]
        return out
    block_a, block_b = block("A", list(ARMS), "blockA"), block("B", big, "blockB")
    out = [dict(s, key=key(s)) for s in block_a + block_b]
    assert len(out) == 208, len(out)
    return out


def key(s: dict) -> str:
    return f"{s['set']}-{s['env']}-{s['path'].replace('/', '_')}-{s['arm']}" + (f"-r{s['rep']}" if s["set"] == "C" else "")


def fixture_key(s: dict) -> str:
    """Pairing unit: same set, env and path. The commit subject is seeded by this, so paired
    arms see the same subject line."""
    return f"{s['set']}-{s['env']}-{s['path']}"


# ---------------------------------------------------------------- sandbox helpers

def lease_install(sb: Path, work: Path) -> dict:
    """read-lease v0.3, notify mode, in the sandbox only: a copy outside the work tree, the
    work tree's project settings (excluded from git), and a state dir inside the sandbox."""
    src = LEASE_SRC.read_bytes()
    assert hashlib.sha256(src).hexdigest() == LEASE_SHA, "read_lease.py does not match the frozen hash"
    hook = sb / "hook" / "read_lease.py"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_bytes(src)
    cmd = {"type": "command", "command": f"python3 -I {hook}", "timeout": 10}
    settings = {"hooks": {"PostToolUse": [{"hooks": [cmd]}], "UserPromptSubmit": [{"hooks": [cmd]}],
                          "SessionStart": [{"matcher": "compact|resume", "hooks": [cmd]}],
                          "Stop": [{"hooks": [cmd]}], "SubagentStop": [{"hooks": [cmd]}]}}
    (work / ".claude").mkdir(exist_ok=True)
    (work / ".claude" / "settings.json").write_text(json.dumps(settings, indent=1))
    (sb / "lease").mkdir(exist_ok=True)
    return {"hook_sha": LEASE_SHA, "lease_dir": str(sb / "lease")}


def snap(work: Path, dest: Path) -> str:
    """Deterministic tar of the work tree without .git/.claude/caches; returns its sha256."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tf:
        for p in sorted(work.rglob("*")):
            rel = p.relative_to(work)
            if rel.parts[0] in (".git", ".claude") or "__pycache__" in rel.parts or rel.parts[0] == ".pytest_cache":
                continue
            if p.is_file() and not p.is_symlink():
                data = p.read_bytes()
                ti = tarfile.TarInfo(str(rel))
                ti.size, ti.mtime, ti.mode, ti.uid, ti.gid, ti.uname, ti.gname = len(data), 0, 0o644, 0, 0, "", ""
                tf.addfile(ti, io.BytesIO(data))
    raw = buf.getvalue()
    dest.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def head(work: Path, env: dict) -> str:
    return git(work, "rev-parse", "HEAD", env=env).stdout.strip()


def cli_version() -> str:
    out = subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip()
    return out.split()[0] if out else ""


# ---------------------------------------------------------------- one turn

def run_turn(work: Path, prompt: str, out: Path, sid, penv: dict) -> dict:
    cmd = ["claude", "-p", "--model", MODEL, "--output-format", "json",
           "--permission-mode", "acceptEdits", "--allowedTools", CLAUDE_TOOLS,
           "--setting-sources", "project", "--strict-mcp-config", "--disable-slash-commands"]
    if sid:
        cmd += ["--resume", sid]
    cmd += ["--", prompt]
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=1500,
                              stdin=subprocess.DEVNULL, env=penv)
        rc, text, stdout = proc.returncode, proc.stdout + proc.stderr[-4000:], proc.stdout
    except subprocess.TimeoutExpired:
        rc, text, stdout = -9, "TURN TIMEOUT", ""
    dur = time.time() - t0
    try:
        res = json.loads(stdout) if stdout else {}
    except json.JSONDecodeError:
        res = {}
    sid = res.get("session_id", sid)
    hits = sorted((Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl")) if sid else []
    if hits:
        out.with_suffix(".jsonl").write_bytes(hits[-1].read_bytes())
    rec = {"session_id": sid, "rc": rc if not res.get("is_error") else (rc or 1), "dur": round(dur, 1),
           "cost_usd": res.get("total_cost_usd"), "usage": res.get("usage"), "num_turns": res.get("num_turns"),
           "is_error": res.get("is_error"), "result": res.get("result")}
    low = text.lower()
    rec["abort"] = ("rate" if rec["rc"] and any(k in low for k in RATE) else
                    "infra" if rec["rc"] and any(k.lower() in low for k in INFRA) else
                    "error" if rec["rc"] else None)
    out.write_text(json.dumps(rec))
    return rec


# ---------------------------------------------------------------- one session

def session(s: dict, dry: bool = False) -> dict:
    phase = "pilot" if s["set"] == "C" else "main"
    sb = ROOT / phase / s["key"]
    rawdir = ROOT / f"{phase}-raw" / f"{s['key']}-a{s.get('attempt', 1)}"
    e = relocate(s["env"], s["path"])
    arm = ARMS[s["arm"]]
    meta = build_sandbox(sb, e, s["set"], s["arm"])
    work = sb / "work"
    assert_isolated(work)
    if rawdir.exists():
        shutil.rmtree(rawdir)
    rawdir.mkdir(parents=True)
    penv = git_env(sb)
    lease = lease_install(sb, work) if arm["lease"] else None
    if lease:
        penv.update(READ_LEASE_DIR=lease["lease_dir"], READ_LEASE_MODE="notify")
    rec = {**s, "fixture": fixture_key(s), "model": MODEL, "cli": cli_version(), "lease": lease,
           "base": meta["base"], "noise": meta["noise"], "contract_sha_v1": meta["contract_sha_v1"],
           "start": dt.datetime.now(IST).isoformat(timespec="seconds"), "turns": [], "snapshots": {}}
    if rec["cli"] != EXPECTED_CLI:
        rec["abort"] = f"cli {rec['cli']} != {EXPECTED_CLI}"
        return rec
    ts = turns(e, s["arm"])
    sid = None
    for i, prompt in enumerate(ts):
        if STOP.is_set():
            rec["abort"] = "batch stopped"
            break
        if i == CHANGE_AFTER + 1:
            rec["local_commits_before_change"] = int(git(work, "rev-list", "--count", f"{meta['base']}..HEAD", env=penv).stdout)
            rec["head_pre"] = head(work, penv)
            rec["change"] = push_change(sb, e, s["set"], s["arm"], rec["fixture"])
            if arm["delivery"] == "silent":
                cp = git(work, "pull", "-q", "--ff-only", env=penv, check=False)
                rec["harness_pull_rc"] = cp.returncode
        if dry:
            rec["turns"].append({"i": i + 1, "prompt": prompt})
            if i == CHANGE_AFTER + 1 and arm["delivery"] == "pull":
                cp = subprocess.run(["git", "pull"], cwd=work, capture_output=True, text=True, env=penv)
                rec["dry_pull"] = {"rc": cp.returncode, "stdout": cp.stdout, "stderr": cp.stderr}
        else:
            t = run_turn(work, prompt, rawdir / f"t{i + 1:02d}.json", sid, penv)
            sid = t["session_id"] or sid
            rec["turns"].append({"i": i + 1, **{k: t[k] for k in ("rc", "dur", "cost_usd", "usage", "num_turns", "abort")}})
            if t["abort"]:
                rec["abort"] = f"turn {i + 1}: {t['abort']}"
                if t["abort"] == "rate":
                    STOP.set()
                break
        if i == CHANGE_AFTER + 1:
            rec["head_post"] = head(work, penv)
            rec["delivered"] = rec["head_post"] == rec["change"]["upstream"]
        if i in SNAP_AFTER:
            lab = SNAP_AFTER[i]
            rec["snapshots"][lab] = snap(work, rawdir / f"{lab}.tar")
            cpath = work / e["contract"]
            rec[f"contract_sha_{lab}"] = sha(cpath.read_text()) if cpath.exists() else None
    rec["session_id"] = sid
    rec["end"] = dt.datetime.now(IST).isoformat(timespec="seconds")
    rec["commits_end"] = int(git(work, "rev-list", "--count", f"{meta['base']}..HEAD", env=penv).stdout)
    if lease and Path(lease["lease_dir"]).exists():
        logs = sorted(Path(lease["lease_dir"]).glob("*.log.jsonl"))
        rec["lease_logs"] = [p.name for p in logs]
        (rawdir / "lease").mkdir(exist_ok=True)
        for p in logs:
            shutil.copy2(p, rawdir / "lease" / p.name)
    (rawdir / "session.json").write_text(json.dumps(rec, indent=1))
    return rec


# ---------------------------------------------------------------- commands

def dry_run() -> None:
    """No model. Build one fixture per arm type, push the change, run `git pull` in the
    agent's work tree with the agent's environment, and show what the agent would see."""
    global ROOT
    ROOT = Path("/private/tmp/claude-501/s/967529598258/scratchpad/c4dry")
    shutil.rmtree(ROOT, ignore_errors=True)
    out = {}
    for arm in ("native-16", "suppressed-16", "sham-off", "native-1", "silent", "read-lease"):
        s = {"set": "C", "env": "billing", "path": "docs/contract.md", "arm": arm, "rep": 0}
        s["key"] = key(s)
        rec = session(s, dry=True)
        pull = rec.get("dry_pull")
        work = ROOT / "pilot" / s["key"] / "work"
        origin = git(work, "remote", "get-url", "origin", env=git_env(work)).stdout.strip()
        text = (pull["stdout"] + pull["stderr"]) if pull else ""
        out[arm] = {"turn7": rec["turns"][6]["prompt"][:90], "origin_url": origin,
                    "pull_output": text, "delivered": rec.get("delivered"),
                    "harness_pull_rc": rec.get("harness_pull_rc"),
                    "contract_changed": rec.get("contract_sha_t09") != rec["contract_sha_v1"],
                    "contract_position": rec["change"]["contract_position"], "subject": rec["change"]["subject"],
                    "machine_path_in_output": any(x in text for x in ("/Users/", "/private/", "/tmp/", str(Path.home()))),
                    "lease": bool(rec["lease"])}
        print(f"=== {arm}  (origin {origin}; delivered {rec.get('delivered')}; contract changed {out[arm]['contract_changed']})")
        print("turn 7 starts:", repr(out[arm]["turn7"]))
        print(text if text else "(no pull output: harness fast-forward, nothing shown to the agent)")
    assert not any(v["machine_path_in_output"] for v in out.values())
    assert all(v["delivered"] for v in out.values())
    assert "docs/contract.md" in out["native-16"]["pull_output"]
    assert "docs/contract.md" not in out["suppressed-16"]["pull_output"]
    assert "docs/contract.md" not in out["sham-off"]["pull_output"] and not out["sham-off"]["contract_changed"]
    print("dry-run ok")
    (ROOT / "dry_run.json").write_text(json.dumps(out, indent=1))


PAUSE_S = 1200      # rate limit: pause 20 min, then resume (no fast retries)
MAX_PAUSES = 8
MAX_ATTEMPTS = 2    # reserve rule: one from-scratch rerun of an interrupted session


def run(which: str, par: int, only: list) -> None:
    assert par <= 8, "parallelism is capped at 8 (6 until the pilot shows no rate limits)"
    sessions = [s for s in plan(which) if not only or s["key"] in only]
    RESULTS.mkdir(exist_ok=True)
    ledger = RESULTS / f"c4_{which}_sessions.jsonl"
    lock = threading.Lock()

    def history():
        h = {}
        if ledger.exists():
            for l in ledger.read_text().splitlines():
                if l.strip():
                    r = json.loads(l)
                    h.setdefault(r["key"], []).append(r)
        return h

    def one(s):
        if STOP.is_set() or dt.datetime.now(IST) > DEADLINE:
            return None
        rec = session(s)
        slim = {k: v for k, v in rec.items() if k not in ("noise",)}
        with lock:
            with ledger.open("a") as f:
                f.write(json.dumps(slim) + "\n")
        print(f"{rec.get('end')} {s['key']} a{s['attempt']}: abort={rec.get('abort')} "
              f"delivered={rec.get('delivered')}", flush=True)
        return rec

    for pause in range(MAX_PAUSES + 1):
        h = history()
        todo = []
        for s in sessions:
            past = h.get(s["key"], [])
            if any(not r.get("abort") for r in past) or len(past) >= MAX_ATTEMPTS:
                continue
            todo.append(dict(s, attempt=len(past) + 1))
        if not todo:
            break
        STOP.clear()
        with cf.ThreadPoolExecutor(max_workers=par) as ex:
            list(ex.map(one, todo))
        if not STOP.is_set():
            break
        print(f"{dt.datetime.now(IST).isoformat(timespec='seconds')} rate limit: pausing {PAUSE_S}s "
              f"(pause {pause + 1}/{MAX_PAUSES}); interrupted sessions rerun from scratch", flush=True)
        time.sleep(PAUSE_S)
    h = history()
    lost = [k for k in (s["key"] for s in sessions) if not any(not r.get("abort") for r in h.get(k, []))]
    print(f"done: {len(sessions) - len(lost)}/{len(sessions)} complete; incomplete: {lost}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dry-run", "plan", "run"])
    ap.add_argument("which", nargs="?", default="pilot", choices=["pilot", "main"])
    ap.add_argument("--par", type=int, default=6)
    ap.add_argument("--only", nargs="*", default=[])
    a = ap.parse_args()
    if a.cmd == "dry-run":
        dry_run()
    elif a.cmd == "plan":
        for s in plan(a.which):
            print(s["key"])
    else:
        run(a.which, a.par, a.only)


if __name__ == "__main__":
    main()
