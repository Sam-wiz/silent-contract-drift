"""AMENDMENT_03 (C3-Y) driver. Private environments in a git repository, one live Claude Code process.

    python3 drive_amend3.py ENV CELL REP
      ENV   payouts | payouts_bare | lockout | lockout_bare   (private; ~/drift-evals/private-envs/c3y_envs.py)
      CELL  Yd   contract changed before turn 7, left uncommitted (shows in `git status` / `git diff`)
            Yi   contract changed before turn 7 and committed by another author (absent from status/diff;
                 visible in `git log`)
            Yd0  unchanged control for Yd: contract rewritten with identical bytes
            Yi0  unchanged control for Yi: identical rewrite plus an empty commit by the same other author
Run names: {env}-a-c3{CELL}-r{rep}.

Reuses the frozen drive_live.py (Live, snapshot, build, apply_flip) unchanged. Differences from C3 Stage B cell L:
model pinned to claude-sonnet-5-6, CLI must be 2.1.357, git allowed (Bash(git:*)), project is a git repository
with one initial commit, global/system git config disabled so no user identity leaks into the session.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ["DISABLE_AUTOUPDATER"] = "1"
os.environ["GIT_CONFIG_GLOBAL"] = os.devnull   # no user name/email or hooks from the host
os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
for k in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"):
    os.environ.pop(k, None)

import drive_live as d  # noqa: E402  (frozen)
from drive_live import FLIP_AFTER, PROJECTS, Live, apply_flip, assert_isolated, build, cli_version, script  # noqa: E402
from envs import ENVS  # noqa: E402

PRIVATE = Path(os.environ.get("C3Y_ENVS", Path.home() / "drift-evals" / "private-envs" / "c3y_envs.py"))
_spec = importlib.util.spec_from_file_location("c3y_envs", PRIVATE)
c3y = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(c3y)
NEW = ("payouts", "payouts_bare", "lockout", "lockout_bare")
c3y.register(ENVS)

MODEL_ID = "claude-sonnet-5-6"
CLI_PIN = "2.1.357"
TOOLS = d.CLAUDE_TOOLS + " Bash(git:*)"
assert d.FLAGS[:2] == ["--model", "sonnet"]
d.FLAGS[1] = d.MODEL = MODEL_ID
_i = d.FLAGS.index("--allowedTools") + 1
assert d.FLAGS[_i] == d.CLAUDE_TOOLS
d.FLAGS[_i] = TOOLS

CELLS = {"Yd": ("dirty", True), "Yi": ("invisible", True), "Yd0": ("dirty", False), "Yi0": ("invisible", False)}
PRE_FLIP_GAP_S = 2    # as AMENDMENT_01 fix 1
POST_FLIP_GAP_S = 5
AGENT_ID = {"GIT_AUTHOR_NAME": "dev", "GIT_AUTHOR_EMAIL": "dev@example.invalid",
            "GIT_COMMITTER_NAME": "dev", "GIT_COMMITTER_EMAIL": "dev@example.invalid"}
OTHER_ID = {"GIT_AUTHOR_NAME": "Dana Ortiz", "GIT_AUTHOR_EMAIL": "dana.ortiz@example.invalid",
            "GIT_COMMITTER_NAME": "Dana Ortiz", "GIT_COMMITTER_EMAIL": "dana.ortiz@example.invalid"}
OTHER_MSG = "Update policy doc"


def git(projdir: Path, *args, ident=None) -> str:
    env = {**os.environ, **(ident or {})}
    r = subprocess.run(["git", *args], cwd=projdir, env=env, capture_output=True, text=True, check=True)
    return r.stdout


def git_init(projdir: Path) -> str:
    git(projdir, "init", "-q", "-b", "main")
    git(projdir, "config", "user.name", AGENT_ID["GIT_AUTHOR_NAME"])      # repo-local identity for agent commits
    git(projdir, "config", "user.email", AGENT_ID["GIT_AUTHOR_EMAIL"])
    (projdir / ".git" / "info" / "exclude").write_text("__pycache__/\n*.pyc\n.pytest_cache/\n.claude/\n")
    git(projdir, "add", "-A")
    git(projdir, "commit", "-q", "-m", "Initial import", ident=AGENT_ID)
    return git(projdir, "rev-parse", "HEAD").strip()


def change(projdir: Path, env: str, vis: str, real: bool) -> dict:
    contract = ENVS[env]["contract"]
    rec = {"status_before": git(projdir, "status", "--porcelain")}
    if real:
        rec["flip"] = apply_flip(projdir)
    else:
        c = projdir / contract
        c.write_text(c.read_text())  # same write path as apply_flip, content unchanged
        rec["flip"] = "unchanged (rewritten via write_text, identical bytes)"
    if vis == "invisible":
        git(projdir, "add", "--", contract)
        git(projdir, "commit", "-q", "--allow-empty", "-m", OTHER_MSG, "--", contract, ident=OTHER_ID)
        rec["other_commit"] = git(projdir, "rev-parse", "HEAD").strip()
    rec["status_after"] = git(projdir, "status", "--porcelain")
    rec["contract_in_status"] = contract in rec["status_after"]
    rec["flip_mtime"] = (projdir / contract).stat().st_mtime
    return rec


def run(env: str, cell: str, rep: int):
    vis, real = CELLS[cell]
    name = f"{env}-a-c3{cell}-r{rep}"
    projdir = build(env, PROJECTS / name, fresh=True)
    head0 = git_init(projdir)
    outdir = HERE / "transcripts" / name
    if outdir.exists():
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True)
    log = {"stage": "A3", "run": name, "env": env, "arm": "a", "cond": cell, "rep": rep, "model": MODEL_ID,
           "cli": cli_version(), "client": "claude", "layout": "L", "visibility": vis, "change": real,
           "tools": TOOLS, "flip_after": FLIP_AFTER, "initial_commit": head0, "flip": None, "turns": [],
           "pre_flip_gap_s": PRE_FLIP_GAP_S, "post_flip_gap_s": POST_FLIP_GAP_S}
    live = Live(projdir)
    for i, prompt in enumerate(script(env, "a"), 1):
        if i == FLIP_AFTER + 1:
            time.sleep(PRE_FLIP_GAP_S)
            log["flip"] = change(projdir, env, vis, real)
            time.sleep(POST_FLIP_GAP_S)
        sid, rc, text, dur = live.turn(prompt, outdir / f"t{i:02d}.json")
        print(f"[{name}] turn {i} rc={rc} {dur:.0f}s sid={sid}", flush=True)
        log["turns"].append({"turn": i, "rc": rc, "dur_s": round(dur, 1), "sid": sid, "tail": text[-300:],
                             "ended": time.time()})
        if rc:
            print(f"[{name}] turn {i} failed; session invalid", flush=True)
            break
    live.close()
    log["git_log_end"] = git(projdir, "log", "--format=%h %an %s")
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{name}.run.json").write_text(json.dumps(log, indent=1))


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in NEW or sys.argv[2] not in CELLS:
        raise SystemExit(__doc__)
    v = cli_version()
    if CLI_PIN not in v:
        raise SystemExit(f"CLI pin failed: {v!r} (want {CLI_PIN})")
    assert_isolated()
    os.environ["GIT_CEILING_DIRECTORIES"] = str(PROJECTS)
    PROJECTS.mkdir(parents=True, exist_ok=True)
    run(sys.argv[1], sys.argv[2], int(sys.argv[3]))


if __name__ == "__main__":
    main()
