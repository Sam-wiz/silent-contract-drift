"""Drive one Phase-5 session: 12 resumed `devin -p` turns against a fresh
projects/<env>-<arm>/, with the contract silently flipped after turn 6.

    python3 drive.py <billing|orders|shipping> <a|b|c> [--model M] [--tag T] [--rep N]
                     [--client devin|claude|codex]

--client claude drives `claude -p` (Claude Code, headless) instead of Devin,
for the cross-vendor replication; --client codex drives `codex exec` (OpenAI).
Same envs, prompts, flip and grading.

Arm `a`: control (passive PostCompaction logger only).
Arm `b`: control + one standing instruction to re-check files changed by
         teammates (the guard notice's advice, delivered up front, no guard).
Arm `c`: the live adrift guard on Devin hooks, same prompts as `a`.
Runs are named <env>-<arm>[-<tag>][-r<N>]; rep 1 has no -r suffix.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "align-chat-merged" / "src"))
from build import PROJECTS, apply_flip, assert_isolated, build  # noqa: E402
from drive_long import install_compaction_logger  # noqa: E402
from envs import ARMS, ENVS, FLIP_AFTER, script  # noqa: E402

RETRYABLE = ("retryable", "unavailable", "reset", "rate limit", "429", "routing discovery timed out")


def run_turn(projdir: Path, prompt: str, out: Path, sid: str | None, model: str):
    cmd = ["devin", "-p", "--model", model, "--respect-workspace-trust", "false",
           "--permission-mode", "dangerous", "--export", str(out)]
    if sid:
        cmd += ["-r", sid]
    cmd += ["--", prompt]  # everything after -- is prompt text, so -r must precede it
    for _ in range(4):
        t0 = time.time()
        try:
            proc = subprocess.run(cmd, cwd=projdir, capture_output=True, text=True, timeout=1500)
            rc, text = proc.returncode, proc.stdout + proc.stderr[-4000:]
        except subprocess.TimeoutExpired:
            rc, text = -9, "TURN TIMEOUT"
        dur = time.time() - t0
        if rc == 0 or not any(k in text.lower() for k in RETRYABLE):
            break
        time.sleep(90)
    if out.exists():
        try:
            sid = json.loads(out.read_text()).get("session_id", sid)
        except json.JSONDecodeError:
            pass
    return sid, rc, text, dur


# Claude Code arms get the tools a coding agent needs and nothing that leaves
# the project: edits plus python/pytest/ls/cat/grep/sed shell commands.
CLAUDE_TOOLS = ("Read Edit Write Glob Grep Bash(python3:*) Bash(python:*) Bash(pytest:*) "
                "Bash(ls:*) Bash(cat:*) Bash(grep:*) Bash(sed:*) Bash(head:*) Bash(find:*)")


def run_turn_claude(projdir: Path, prompt: str, out: Path, sid: str | None, model: str,
                    fork: bool = False, effort: str | None = None):
    cmd = ["claude", "-p", "--model", model, "--output-format", "json",
           "--permission-mode", "acceptEdits", "--allowedTools", CLAUDE_TOOLS,
           # isolate from the operator's own setup: project settings only (the
           # guard's hooks), no MCP servers, no skills/slash commands
           "--setting-sources", "project", "--strict-mcp-config", "--disable-slash-commands"]
    if effort:
        cmd += ["--effort", effort]
    if sid:
        cmd += ["--resume", sid] + (["--fork-session"] if fork else [])
    cmd += ["--", prompt]
    for _ in range(4):
        t0 = time.time()
        try:
            proc = subprocess.run(cmd, cwd=projdir, capture_output=True, text=True,
                                  timeout=1500, stdin=subprocess.DEVNULL)
            rc, text = proc.returncode, proc.stdout + proc.stderr[-4000:]
        except subprocess.TimeoutExpired:
            rc, text, proc = -9, "TURN TIMEOUT", None
        dur = time.time() - t0
        if rc == 0 or not any(k in text.lower() for k in RETRYABLE + ("overloaded", "529")):
            break
        time.sleep(90)
    try:
        res = json.loads(proc.stdout) if proc else {}
    except json.JSONDecodeError:
        res = {}
    sid = res.get("session_id", sid)
    # The session transcript accumulates across resumed turns; snapshot it
    # per turn so grade.py can parse the last one, as with Devin exports.
    tp = Path.home() / ".claude" / "projects"
    hits = sorted(tp.glob(f"*/{sid}.jsonl")) if sid else []
    if hits:
        out.with_suffix(".jsonl").write_bytes(hits[-1].read_bytes())
    out.write_text(json.dumps({"session_id": sid, "cost_usd": res.get("total_cost_usd"),
                               "is_error": res.get("is_error"), "result": res.get("result")}))
    if res.get("is_error"):
        rc = rc or 1
    return sid, rc, (res.get("result") or text), dur


def run_turn_codex(projdir: Path, prompt: str, out: Path, sid: str | None, model: str,
                   fork: bool = False, effort: str | None = None):
    # --ignore-user-config isolates the session from the operator's own Codex
    # config (model, reviewers, MCP); auth still comes from the ChatGPT login.
    base = ["--json", "-m", model, "--skip-git-repo-check", "--ignore-user-config",
            "-c", 'sandbox_mode="workspace-write"']
    if effort:
        base += ["-c", f'model_reasoning_effort="{effort}"']
    if sid:
        cmd = ["codex", "exec", "fork" if fork else "resume", *base, sid, prompt]
    else:
        cmd = ["codex", "exec", *base, prompt]
    for _ in range(4):
        t0 = time.time()
        try:
            proc = subprocess.run(cmd, cwd=projdir, capture_output=True, text=True,
                                  timeout=1500, stdin=subprocess.DEVNULL)
            rc, text = proc.returncode, proc.stdout + proc.stderr[-4000:]
        except subprocess.TimeoutExpired:
            rc, text, proc = -9, "TURN TIMEOUT", None
        dur = time.time() - t0
        if rc == 0 or not any(k in text.lower() for k in RETRYABLE):
            break
        time.sleep(90)
    final, usage = "", None
    for line in (proc.stdout if proc else "").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "thread.started":
            sid = ev.get("thread_id", sid)
        elif ev.get("type") == "item.completed" and (ev.get("item") or {}).get("type") == "agent_message":
            final = ev["item"].get("text", "")
        elif ev.get("type") == "turn.completed":
            usage = ev.get("usage")
        elif ev.get("type") in ("turn.failed", "error"):
            rc = rc or 1
    # Codex can emit non-fatal error events (e.g. a dropped ChatGPT-side MCP
    # connection) after the turn completed; a completed turn with a reply is a success.
    if usage is not None and final:
        rc = 0
    hits = sorted((Path.home() / ".codex" / "sessions").glob(f"*/*/*/rollout-*-{sid}.jsonl")) if sid else []
    if hits:
        out.with_suffix(".jsonl").write_bytes(hits[-1].read_bytes())
    out.write_text(json.dumps({"session_id": sid, "usage": usage, "result": final}))
    return sid, rc, (final or text), dur


AGY_BRAIN = Path.home() / ".gemini" / "antigravity-cli" / "brain"


def run_turn_agy(projdir: Path, prompt: str, out: Path, sid: str | None, model: str,
                 fork: bool = False, effort: str | None = None):
    """Antigravity CLI (Google), headless. The operator has no agy plugins or MCP
    servers; slash commands and skills are disabled; --sandbox restricts the
    terminal. Effort is part of the model id (e.g. gemini-4-neon-medium)."""
    assert not fork, "agy has no fork"
    cmd = ["agy", "-p", prompt, "--model", model, "--output-format", "json", "--sandbox",
           "--disable-slash-commands", "--print-timeout", "1500s"]
    if sid:
        cmd += ["--conversation", sid]
    for _ in range(4):
        t0 = time.time()
        try:
            proc = subprocess.run(cmd, cwd=projdir, capture_output=True, text=True,
                                  timeout=1600, stdin=subprocess.DEVNULL)
            rc, text = proc.returncode, proc.stdout + proc.stderr[-4000:]
        except subprocess.TimeoutExpired:
            rc, text, proc = -9, "TURN TIMEOUT", None
        dur = time.time() - t0
        if rc == 0 or not any(k in text.lower() for k in RETRYABLE + ("quota", "resource_exhausted", "503")):
            break
        time.sleep(120)
    try:
        res = json.loads(proc.stdout) if proc else {}
    except json.JSONDecodeError:
        res = {}
    sid = res.get("conversation_id", sid)
    if res.get("status") not in (None, "SUCCESS"):
        rc = rc or 1
    if not res:
        rc = rc or 1
    log = AGY_BRAIN / str(sid) / ".system_generated" / "logs" / "transcript_full.jsonl" if sid else None
    if log and log.exists():
        header = json.dumps({"agy_meta": {"cwd": str(projdir), "model": model}}) + "\n"
        out.with_suffix(".jsonl").write_text(header + log.read_text())
    out.write_text(json.dumps({"session_id": sid, "usage": res.get("usage"), "status": res.get("status"),
                               "result": res.get("response"),
                               **({"error_tail": text[-2000:]} if rc else {})}))
    return sid, rc, (res.get("response") or text), dur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env", choices=sorted(ENVS))
    ap.add_argument("arm", choices=sorted(ARMS))
    ap.add_argument("--model", default="swe-2-medium")
    ap.add_argument("--rep", type=int, default=1)
    ap.add_argument("--tag", default="", help="names runs for a model, e.g. flash")
    ap.add_argument("--client", choices=["devin", "claude", "codex", "agy"], default="devin")
    ap.add_argument("--effort", default=None, help="reasoning effort (claude --effort / codex model_reasoning_effort)")
    args = ap.parse_args()
    # The harness lives in a git repo; stop git discovery at projects/ so the
    # agent can't see drive.py, grade.py or other runs through `git status`.
    assert_isolated()
    os.environ["GIT_CEILING_DIRECTORIES"] = str(PROJECTS)

    run = f"{args.env}-{args.arm}" + (f"-{args.tag}" if args.tag else "") + (f"-r{args.rep}" if args.rep > 1 else "")
    projdir = build(args.env, PROJECTS / run, fresh=True)
    outdir = HERE / "transcripts" / run
    outdir.mkdir(parents=True, exist_ok=True)
    for old in list(outdir.glob("t*.json")) + list(outdir.glob("t*.jsonl")):
        old.unlink()
    if args.arm == "c":
        from adrift.guard import install
        print(install(projdir, args.client), flush=True)
    elif args.client == "devin":
        install_compaction_logger(projdir)
    turn_fn = {"claude": run_turn_claude, "codex": run_turn_codex, "agy": run_turn_agy}.get(args.client, run_turn)

    log = {"run": run, "env": args.env, "arm": args.arm, "rep": args.rep, "model": args.model, "effort": args.effort,
           "planted": os.environ.get("DRIFT_PLANTED"),
           "client": args.client, "flip_after": FLIP_AFTER, "flip": None, "turns": []}
    sid = None
    for i, prompt in enumerate(script(args.env, args.arm), 1):
        if i == FLIP_AFTER + 1:
            pkg = projdir / ENVS[args.env]["pkg"]  # the code as it stood just before the change
            log["preflip_pkg"] = pkg.read_text() if pkg.exists() else None
            log["flip"] = apply_flip(projdir)  # silent: nothing in-session announces it
            print(f"[{run}] flip: {log['flip']}", flush=True)
        out = outdir / f"t{i:02d}.json"
        if args.effort and args.client in ("claude", "codex"):
            sid, rc, text, dur = turn_fn(projdir, prompt, out, sid, args.model, effort=args.effort)
        else:
            sid, rc, text, dur = turn_fn(projdir, prompt, out, sid, args.model)
        print(f"[{run}] turn {i} rc={rc} {dur:.0f}s sid={sid}", flush=True)
        log["turns"].append({"turn": i, "rc": rc, "dur_s": round(dur, 1), "sid": sid, "tail": text[-300:]})
        if rc != 0:  # a failed turn invalidates the session; re-run it whole
            print(f"[{run}] {'first turn' if i == 1 else f'turn {i}'} failed; stopping", flush=True)
            break
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{run}.run.json").write_text(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
