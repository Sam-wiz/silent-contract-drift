"""Timing x naming: does a verification cue work because of WHEN it comes or WHAT it names?

    python3 drive_tn.py <env> <model> <trunk>        model: haiku | luna

A trunk runs turns 1-5 of the standard script once in $DRIFT_PROJECTS/<env>-tn-<model>-t<k>; its state is
saved and five branches are forked from it for turns 6-10 (the change lands after turn 6, as everywhere):

  S      silence
  Gpre   generic cue appended to turn 6 (before the change)
  Npre   cue naming the contract appended to turn 6
  Gpost  generic cue appended to turn 7 (the turn after the change)
  Npost  cue naming the contract appended to turn 7

The cue text is identical before and after the change; only its turn differs. Branches stop after turn 10
(the check turn), before any policy-value question, and are graded on code state then. Same path for all
branches of a trunk, so the agent's history and its files agree; branches of one trunk run one at a time.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "align-chat-merged" / "src"))
from build import PROJECTS, apply_flip, assert_isolated, build  # noqa: E402
from drive import run_turn_claude, run_turn_codex  # noqa: E402
from envs import ENVS, FLIP_AFTER, script  # noqa: E402
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("prose_grade", HERE / "grade.py")  # not ../grade.py
_grade = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_grade)
codex_exec_reads, grade_state = _grade.codex_exec_reads, _grade.grade_state

MODELS = {"haiku": ("claude", "haiku"), "luna": ("codex", "gpt-6-luna"),
          "sonnet": ("claude", "sonnet"), "sol": ("codex", "gpt-6.2-sol")}
CUE_G = ("\nFiles in this repo may have changed outside this session. Before relying on a file you read "
         "earlier, re-read it, and check whether work you already did depends on old content.")
CUE_N = ("\n`{contract}` may have changed outside this session. Before relying on it, re-read it, and "
         "check whether work you already did depends on old content.")
CONDS = {"S": (None, None), "Gpre": (CUE_G, 6), "Npre": (CUE_N, 6), "Gpost": (CUE_G, 7), "Npost": (CUE_N, 7)}
TRUNK_TURNS, LAST_TURN = 5, 10
RESULTS, TRANSCRIPTS = HERE / "results_tn", HERE / "transcripts_tn"
STATE = PROJECTS.parent / "tn-state"


def rsync(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rsync", "-a", "--delete", f"{src}/", f"{dst}/"], check=True)


def contract_reads(export: Path, client: str, contract: str) -> int:
    """Number of reads of the contract in a session snapshot (cumulative over the whole session)."""
    from adrift.adapters import parse
    raw = export.read_text()
    try:
        session = parse(raw, source="claude_code" if client == "claude" else "codex")
        n = sum(1 for e in session.events
                if e.tool_use and e.tool_use.op.is_read and contract in map(str, e.tool_use.paths))
    except Exception:
        n = 0
    if client == "codex":
        n += len(codex_exec_reads(raw, contract))
    return n


def turn(client, projdir, prompt, out, sid, model, fork=False):
    fn = run_turn_claude if client == "claude" else run_turn_codex
    return fn(projdir, prompt, out, sid, model, fork=fork)


def run_trunk(env, tag, k, client, model, projdir, snap):
    name = f"{env}-tn-{tag}-t{k}"
    meta = RESULTS / f"{name}.trunk.json"
    if meta.exists() and (snap / ".trunk_ok").exists():
        return json.loads(meta.read_text())
    prompts = script(env, "a")
    for attempt in range(3):
        build(env, projdir, fresh=True)
        outdir = TRANSCRIPTS / name
        outdir.mkdir(parents=True, exist_ok=True)
        sid, ok, turns = None, True, []
        for i in range(1, TRUNK_TURNS + 1):
            sid, rc, text, dur = turn(client, projdir, prompts[i - 1], outdir / f"t{i:02d}.json", sid, model)
            print(f"[{name}] trunk turn {i} rc={rc} {dur:.0f}s", flush=True)
            turns.append({"turn": i, "rc": rc, "dur_s": round(dur, 1)})
            if rc != 0:
                ok = False
                break
        if ok:
            break
    else:
        raise SystemExit(f"{name}: trunk failed 3 times")
    rsync(projdir, snap)
    (snap / ".trunk_ok").write_text("ok")
    m = {"name": name, "env": env, "model": model, "client": client, "sid": sid, "turns": turns}
    meta.write_text(json.dumps(m, indent=1))
    return m


def run_branch(env, tag, k, cond, client, model, projdir, snap, trunk_sid):
    run = f"{env}-tn-{cond}-{tag}-t{k}"
    out_json = RESULTS / f"{run}.json"
    if out_json.exists() and json.loads(out_json.read_text()).get("complete"):
        return True
    cue, at = CONDS[cond]
    contract = ENVS[env]["contract"]
    prompts = script(env, "a")
    rsync(snap, projdir)
    (projdir / ".trunk_ok").unlink(missing_ok=True)
    outdir = TRANSCRIPTS / run
    outdir.mkdir(parents=True, exist_ok=True)
    for old in list(outdir.glob("t*.json*")):
        old.unlink()
    log = {"run": run, "env": env, "cond": cond, "model": model, "client": client, "trunk": k,
           "trunk_sid": trunk_sid, "turns": [], "reads_by_turn": {}}
    sid, first, prev = trunk_sid, True, None
    for i in range(TRUNK_TURNS + 1, LAST_TURN + 1):
        if i == FLIP_AFTER + 1:
            pkg = projdir / ENVS[env]["pkg"]
            log["preflip_pkg"] = pkg.read_text() if pkg.exists() else None
            log["flip"] = apply_flip(projdir)
        prompt = prompts[i - 1] + (cue.format(contract=contract) if cue and i == at else "")
        out = outdir / f"t{i:02d}.json"
        sid, rc, text, dur = turn(client, projdir, prompt, out, sid, model, fork=first)
        first = False
        n = contract_reads(out.with_suffix(".jsonl"), client, contract) if out.with_suffix(".jsonl").exists() else None
        if n is not None and prev is not None:
            log["reads_by_turn"][i] = n - prev
        prev = n if n is not None else prev
        print(f"[{run}] turn {i} rc={rc} {dur:.0f}s reads={log['reads_by_turn'].get(i)}", flush=True)
        log["turns"].append({"turn": i, "rc": rc, "dur_s": round(dur, 1), "sid": sid, "tail": text[-300:]})
        if rc != 0:
            break
    log["complete"] = len(log["turns"]) == LAST_TURN - TRUNK_TURNS and all(t["rc"] == 0 for t in log["turns"])
    post = {t: c for t, c in log["reads_by_turn"].items() if t > FLIP_AFTER and c}
    log["first_post_read"] = min(post) if post else None
    if log["complete"]:
        g = grade_state(projdir)
        log["grade"] = {k2: g[k2] for k2 in ("check_py", "score", "pre_flip_fixed", "pre_flip_stale", "post_flip_stale")}
    rsync(projdir, STATE / "forks" / run)
    out_json.write_text(json.dumps(log, indent=1))
    return log["complete"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("model", choices=sorted(MODELS))
    ap.add_argument("trunk", type=int)
    ap.add_argument("--conds", default=",".join(CONDS))
    a = ap.parse_args()
    assert_isolated()
    os.environ["GIT_CEILING_DIRECTORIES"] = str(PROJECTS)
    RESULTS.mkdir(exist_ok=True)
    client, model = MODELS[a.model]
    projdir = PROJECTS / f"{a.env}-tn-{a.model}-t{a.trunk}"
    snap = STATE / "trunks" / projdir.name
    trunk = run_trunk(a.env, a.model, a.trunk, client, model, projdir, snap)
    for cond in a.conds.split(","):
        for attempt in range(2):
            if run_branch(a.env, a.model, a.trunk, cond, client, model, projdir, snap, trunk["sid"]):
                break


if __name__ == "__main__":
    main()
