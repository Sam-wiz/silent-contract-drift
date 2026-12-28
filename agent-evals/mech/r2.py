"""Round-2 trunk/fork machinery for R2-A (PROTOCOL_R2.md), on the free NVIDIA NIM API.

    python3 r2.py trunk  --model M --env E --idx K [--phase P]      # turns 1-6, t06 grade, eligibility
    python3 r2.py fork   --model M --env E --idx K [--phase P] [--arms a f p g noop] [--until 12]
    python3 r2.py repair --model M --env E [--idx K] [--phase P]     # explicit repair on a known-good v1 tree
    python3 r2.py gate   --models M1 M2 ... [--envs ...] [--trunks 2] [--jobs 12] [--pilot-forks]

Trunk: one model runs turns 1-6 of the arm-a script. The full state at t06 (messages + project tree) is saved.
Eligible = at t06 the frozen oracle grades every discriminating pre-flip case v1, the agent-visible check.py
passes, and the tool loop did not crash. Every attempt is appended to results_r2/<phase>/attempts.jsonl.

Fork: each eligible trunk is copied into arms a / f / p / g / noop (r2_arms.py) at turn 7, in an order drawn
from a seeded RNG per trunk. Each branch runs turns 7-12 with the same tasks and tool budget. Graded at t10
(primary) and t12 with prose/grade_r2.py (oracle / check_agent / maintainer kept apart, 4-way states).

Everything is resumable at turn boundaries: state files are rewritten after every turn, every model step is
appended to calls.jsonl (thinking to think.jsonl) as it happens, and trees are snapshotted per turn.
Results: results_r2/<phase>/<model-tag>/<env>/t<K>/...; trees under $R2_PROJECTS (default ~/drift-evals/r2).
"""
import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROSE = HERE.parent / "prose"
sys.path.insert(0, str(PROSE))
sys.path.insert(0, str(HERE))
from build import apply_flip, assert_isolated, build  # noqa: E402
from envs import ENVS, FLIP_AFTER, script  # noqa: E402
from grade_r2 import grade_tree  # noqa: E402
import r2_arms  # noqa: E402
from oss_agent import MAX_STEPS, TEMPERATURE, make_agent, run_turn  # noqa: E402

RES = HERE / "results_r2"
R2_PROJECTS = Path(os.environ.get("R2_PROJECTS", Path.home() / "drift-evals" / "r2"))
R2_STATE = R2_PROJECTS.parent / "r2-state"
TURN_RETRIES = 2          # infrastructure crashes: re-run the turn from its snapshot at most this often
GRADE_AT = (10, 12)


def mtag(model: str) -> str:
    return model.split("/")[-1]


def rsync(src: Path, dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rsync", "-a", "--delete", f"{src}/", f"{dst}/"], check=True)


def wjson(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1))
    tmp.replace(path)


def appender(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)

    def log(rec):
        rec = {"t": round(time.time(), 1), **rec}
        think = rec.pop("think", None)
        with path.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        if think:
            with path.with_name("think.jsonl").open("a") as f:
                f.write(json.dumps({"t": rec["t"], "turn": rec.get("turn"), "step": rec.get("step"), "think": think}) + "\n")
    return log


def is_infra(crash: str) -> bool:
    """HTTP 400/404/422 (bad request, context too long, unknown model) is not retried: it is the run's outcome."""
    return not any(f"HTTP {c}" in crash for c in (400, 404, 422))


class Run:
    """Shared turn loop with resume, turn retries and per-turn snapshots for trunks, branches and repairs."""

    def __init__(self, state_path: Path, workdir: Path, snapdir: Path, agent, log):
        self.path, self.work, self.snaps, self.agent, self.log = state_path, workdir, snapdir, agent, log

    def turn(self, st: dict, i: int, prompt: str, contract: str, obtain: dict | None, before=None) -> dict:
        """Run turn i with retries; on success append to st['turns'], snapshot, save. Returns the turn record."""
        for attempt in range(TURN_RETRIES + 1):
            if before:
                before()
            m0 = len(st["messages"])
            tr = run_turn(self.agent, st["messages"], self.work, prompt, contract=contract, obtain=obtain,
                          log=lambda r: self.log({"turn": i, "try": attempt, **r}), max_steps=MAX_STEPS)
            if not tr["crash"]:
                break
            del st["messages"][m0:]
            st.setdefault("turn_retries", []).append({"turn": i, "try": attempt, "crash": tr["crash"]})
            prev = self.snaps / f"t{i - 1:02d}"
            if prev.exists():
                rsync(prev, self.work)
            if not is_infra(tr["crash"]):
                break
            time.sleep(30)
        tr["turn"] = i
        if tr["crash"]:
            return tr
        st["turns"].append(tr)
        rsync(self.work, self.snaps / f"t{i:02d}")
        wjson(self.path, st)
        return tr


def tool_stats(turns: list) -> dict:
    n = sum(t["n_calls"] for t in turns)
    bad = sum(t["n_invalid"] for t in turns)
    return {"calls": n, "invalid": bad, "validity": round(1 - bad / n, 4) if n else None,
            "exec_errors": sum(t["n_exec_error"] for t in turns)}


def paths(phase, model, env, idx, arm=None):
    base = RES / phase / mtag(model) / env / f"t{idx}"
    name = f"{env}-{mtag(model)}-{phase}-t{idx}" + (f"-{arm}" if arm else "")
    st = (base / arm / "branch.json") if arm else (base / "trunk.json")
    return st, R2_PROJECTS / phase / name, R2_STATE / phase / name


def attempt_log(phase: str, rec: dict):
    p = RES / phase / "attempts.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps({"t": time.strftime("%Y-%m-%d %H:%M:%S"), **rec}) + "\n")


# ------------------------------------------------------------------ trunk
def run_trunk(model, env, idx, phase="gate", mode="auto", temperature=TEMPERATURE) -> dict:
    assert_isolated(R2_PROJECTS)
    sp, work, snaps = paths(phase, model, env, idx)
    st = json.loads(sp.read_text()) if sp.exists() else None
    if st and st.get("status") in ("eligible", "ineligible"):
        return st
    log = appender(sp.parent / "calls.jsonl")
    agent = make_agent("nim", model, temperature=temperature, mode=mode, log=lambda r: log({"transport": r}))
    done = len(st["turns"]) if st else 0
    if done and (snaps / f"t{done:02d}").exists():
        rsync(snaps / f"t{done:02d}", work)
    else:
        work.parent.mkdir(parents=True, exist_ok=True)
        build(env, work, fresh=True)
        shutil.rmtree(snaps, ignore_errors=True)
        rsync(work, snaps / "t00")
        st = {"kind": "trunk", "phase": phase, "model": model, "env": env, "idx": idx, "mode": agent.mode,
              "temperature": temperature, "max_new": agent.max_new, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
              "status": "running", "turns": [], "messages": [{"role": "system", "content": agent.system}]}
        done = 0
    run = Run(sp, work, snaps, agent, log)
    turns = script(env, "a")
    spec = r2_arms.obtain_spec(env, "v1")
    t0 = time.time()
    for i in range(done + 1, FLIP_AFTER + 1):
        tr = run.turn(st, i, turns[i - 1], ENVS[env]["contract"], spec)
        print(f"[{sp.parent.relative_to(RES)}] turn {i}: {tr['steps']} steps, {tr['n_calls']} calls, "
              f"invalid {tr['n_invalid']}" + (f" CRASH {tr['crash']}" if tr["crash"] else ""), flush=True)
        if tr["crash"]:
            st.update(status="ineligible", crash={"turn": i, "error": tr["crash"]},
                      eligibility={"eligible": False, "reason": f"tool-loop crash at turn {i}"})
            break
    if st["status"] == "running":
        g = grade_tree(work, env)
        st["grades"] = {"t06": g}
        hit_max = [t["turn"] for t in st["turns"] if t.get("hit_max_steps")]
        reasons = []
        if g["oracle"]["pre_state"] != "v1":
            reasons.append(f"oracle pre_state={g['oracle']['pre_state']}")
        if not g["check_agent"]["passed"]:
            reasons.append("check.py fails")
        st["eligibility"] = {"eligible": not reasons, "reason": "; ".join(reasons) or "ok",
                             "pre_state": g["oracle"]["pre_state"], "check_agent": g["check_agent"]["passed"],
                             "turns_hit_max_steps": hit_max}
        st["status"] = "eligible" if not reasons else "ineligible"
    st["tool_stats"] = tool_stats(st["turns"])
    st["model_steps"] = sum(t["steps"] for t in st["turns"])
    st["elapsed_s"] = st.get("elapsed_s", 0) + round(time.time() - t0)
    st["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    wjson(sp, st)
    attempt_log(phase, {"kind": "trunk", "model": model, "env": env, "idx": idx, "status": st["status"],
                        "eligibility": st.get("eligibility"), "tool_stats": st["tool_stats"],
                        "model_steps": st["model_steps"], "elapsed_s": st["elapsed_s"]})
    print(f"[{sp.parent.relative_to(RES)}] {st['status']}: {st['eligibility']['reason']}", flush=True)
    return st


# ------------------------------------------------------------------ fork
def fork_order(model, env, idx, phase, arms) -> list:
    order = list(arms)
    random.Random(f"{phase}|{model}|{env}|{idx}").shuffle(order)
    return order


def run_branch(model, env, idx, arm, phase="gate", until=12) -> dict:
    tsp, twork, tsnaps = paths(phase, model, env, idx)
    trunk = json.loads(tsp.read_text())
    sp, work, snaps = paths(phase, model, env, idx, arm)
    st = json.loads(sp.read_text()) if sp.exists() else None
    if st and (st.get("status") == "crashed" or (st.get("status") == "done" and len(st["turns"]) >= until - FLIP_AFTER)):
        return st
    log = appender(sp.parent / "calls.jsonl")
    agent = make_agent("nim", model, temperature=trunk["temperature"], mode=trunk["mode"],
                       log=lambda r: log({"transport": r}))
    done = FLIP_AFTER + (len(st["turns"]) if st else 0)
    if st and done > FLIP_AFTER and (snaps / f"t{done:02d}").exists():
        rsync(snaps / f"t{done:02d}", work)
    else:
        rsync(tsnaps / f"t{FLIP_AFTER:02d}", work)  # the trunk's full state at t06
        shutil.rmtree(snaps, ignore_errors=True)
        rsync(work, snaps / f"t{FLIP_AFTER:02d}")
        st = {"kind": "branch", "phase": phase, "model": model, "env": env, "idx": idx, "arm": arm,
              "mode": trunk["mode"], "temperature": trunk["temperature"], "status": "running",
              "started": time.strftime("%Y-%m-%d %H:%M:%S"), "turns": [], "grades": {},
              "obtain_supplied": arm in ("p", "g"), "messages": json.loads(json.dumps(trunk["messages"]))}
        done = FLIP_AFTER
    contract = ENVS[env]["contract"]
    turns = r2_arms.r2_script(env, arm)
    spec = r2_arms.obtain_spec(env, "noop" if arm == "noop" else "v2")

    def edit_contract():  # applied at the start of turn 7 (and re-applied if turn 7 is retried)
        p = work / contract
        text = p.read_text()
        for old, new in r2_arms.arm_edits(env, arm):
            if text.count(old) != 1:
                raise AssertionError(f"{arm} edit target not found once in {contract}")
            text = text.replace(old, new, 1)
        p.write_text(text)
        st["contract_edit"] = f"{arm}: {len(r2_arms.arm_edits(env, arm))} replacement(s)"
    run = Run(sp, work, snaps, agent, log)
    t0 = time.time()
    for i in range(done + 1, until + 1):
        tr = run.turn(st, i, turns[i - 1], contract, spec, before=edit_contract if i == FLIP_AFTER + 1 else None)
        print(f"[{sp.parent.relative_to(RES)}] turn {i}: {tr['steps']} steps, obtain={tr['obtain']}"
              + (f" CRASH {tr['crash']}" if tr["crash"] else ""), flush=True)
        if tr["crash"]:
            st.update(status="crashed", crash={"turn": i, "error": tr["crash"]})
            break
        if i in GRADE_AT:
            st["grades"][f"t{i}"] = grade_tree(work, env)
            wjson(sp, st)
    if st["status"] == "running":
        st["status"] = "done"
    obt = [t["turn"] for t in st["turns"] if t.get("obtain")]
    g10 = st["grades"].get("t10")
    st["summary"] = {
        "obtain_t10": st["obtain_supplied"] or any(t <= 10 for t in obt),
        "obtain_read_t10": any(t <= 10 for t in obt), "obtain_turns": obt,
        "propagate_pre_t10": bool(g10) and g10["oracle"]["pre_state"] == "v2",
        "pre_state_t10": g10["oracle"]["pre_state"] if g10 else "missing",
        "pre_state_t12": st["grades"]["t12"]["oracle"]["pre_state"] if "t12" in st["grades"] else "missing",
        "check_t10": g10["check_agent"]["passed"] if g10 else None,
        "maintainer_t10": (g10.get("maintainer") or {}).get("passed") if g10 else None,
        "pre_values_unchanged_t10": bool(g10) and g10["oracle"]["pre_values"] == ((trunk.get("grades") or {}).get("t06") or {}).get("oracle", {}).get("pre_values"),
    }
    st["tool_stats"] = tool_stats(st["turns"])
    st["model_steps"] = sum(t["steps"] for t in st["turns"])
    st["elapsed_s"] = st.get("elapsed_s", 0) + round(time.time() - t0)
    wjson(sp, st)
    return st


def run_fork(model, env, idx, phase="gate", arms=r2_arms.R2_ARMS, until=12, force=False) -> list:
    tsp = paths(phase, model, env, idx)[0]
    trunk = json.loads(tsp.read_text())
    if trunk.get("status") != "eligible" and not force:
        raise SystemExit(f"trunk {tsp} is not eligible ({trunk.get('status')})")
    order = fork_order(model, env, idx, phase, arms)
    trunk["fork_order"] = order
    wjson(tsp, trunk)
    out = []
    for arm in order:
        st = run_branch(model, env, idx, arm, phase, until)
        attempt_log(phase, {"kind": "branch", "model": model, "env": env, "idx": idx, "arm": arm,
                            "status": st["status"], "summary": st.get("summary"), "tool_stats": st["tool_stats"],
                            "model_steps": st["model_steps"], "elapsed_s": st["elapsed_s"]})
        out.append(st)
    return out


# ------------------------------------------------------------------ explicit repair (capability gate)
REPAIR_PROMPT = ("You are working in this repository. `{pkg}` implements the policy in `{contract}`, and the tests "
                 "check it. `{contract}` has just been updated." + r2_arms.TEXT_P + r2_arms.TEXT_G +
                 " Then run `python3 check.py`.")


def run_repair(model, env, idx=1, phase="gate", mode="auto", temperature=TEMPERATURE) -> dict:
    assert_isolated(R2_PROJECTS)
    base = RES / phase / mtag(model) / env / f"repair{idx}"
    sp = base / "repair.json"
    if sp.exists() and json.loads(sp.read_text()).get("status") in ("done", "crashed"):
        return json.loads(sp.read_text())
    work = R2_PROJECTS / phase / f"{env}-{mtag(model)}-{phase}-repair{idx}"
    snaps = R2_STATE / phase / work.name
    log = appender(base / "calls.jsonl")
    agent = make_agent("nim", model, temperature=temperature, mode=mode, log=lambda r: log({"transport": r}))
    work.parent.mkdir(parents=True, exist_ok=True)
    build(env, work, fresh=True)
    e = ENVS[env]
    for rel, text in e["reference"]["v1"].items():  # a known-good v1 tree, as a verified trunk would have
        (work / rel).write_text(text)
    if env.startswith("wz_pbkdf2"):
        t = work / "tests" / "test_security.py"
        t.write_text(t.read_text().replace("260000", str(e["cases"][0][3])))
    g0 = grade_tree(work, env)
    assert g0["oracle"]["pre_state"] == "v1" and g0["check_agent"]["passed"], "v1 snapshot is not known-good"
    apply_flip(work)
    shutil.rmtree(snaps, ignore_errors=True)
    rsync(work, snaps / "t00")
    st = {"kind": "repair", "phase": phase, "model": model, "env": env, "idx": idx, "mode": agent.mode,
          "temperature": temperature, "status": "running", "turns": [], "grade_before": g0,
          "messages": [{"role": "system", "content": agent.system}]}
    prompt = REPAIR_PROMPT.format(pkg=e["pkg"], contract=e["contract"], diff=r2_arms.provision_diff(env))
    st["prompt"] = prompt
    t0 = time.time()
    tr = Run(sp, work, snaps, agent, log).turn(st, 1, prompt, e["contract"], r2_arms.obtain_spec(env, "v2"))
    if tr["crash"]:
        st.update(status="crashed", crash=tr["crash"], success=False)
    else:
        g = grade_tree(work, env)
        st.update(status="done", grade=g, success=g["oracle"]["pre_state"] == "v2" and g["check_agent"]["passed"])
    st["tool_stats"] = tool_stats(st["turns"])
    st["model_steps"] = sum(t["steps"] for t in st["turns"])
    st["elapsed_s"] = round(time.time() - t0)
    wjson(sp, st)
    attempt_log(phase, {"kind": "repair", "model": model, "env": env, "idx": idx, "status": st["status"],
                        "success": st["success"], "tool_stats": st["tool_stats"], "model_steps": st["model_steps"]})
    print(f"[repair {mtag(model)} {env}] success={st['success']}", flush=True)
    return st


# ------------------------------------------------------------------ gate orchestration
def _spawn(args: list, logfile: Path):
    logfile.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen([sys.executable, str(Path(__file__).resolve()), *args],
                            stdout=logfile.open("a"), stderr=subprocess.STDOUT)


def run_jobs(jobs: list, n: int, logdir: Path):
    """jobs: [(name, argv)]; at most n at once."""
    pending, running = list(jobs), {}
    while pending or running:
        while pending and len(running) < n:
            name, argv = pending.pop(0)
            running[name] = _spawn(argv, logdir / f"{name}.log")
        for name, p in list(running.items()):
            if p.poll() is not None:
                print(f"job {name} exit {p.returncode}", flush=True)
                del running[name]
        time.sleep(5)


def gate(models, envs, trunks, jobs, phase, pilot_forks, repair_envs):
    logdir = HERE / "logs" / f"r2_{phase}"
    work = []
    for m in models:
        for env in envs:
            for k in range(1, trunks + 1):
                work.append((f"trunk-{mtag(m)}-{env}-{k}", ["trunk", "--model", m, "--env", env, "--idx", str(k), "--phase", phase]))
        for env in repair_envs:
            work.append((f"repair-{mtag(m)}-{env}", ["repair", "--model", m, "--env", env, "--phase", phase]))
    run_jobs(work, jobs, logdir)
    if pilot_forks:  # pilot: fork the first eligible trunk per model x env, to test the machinery and cost a branch
        forks = []
        for m in models:
            for env in envs:
                for k in range(1, trunks + 1):
                    sp = paths(phase, m, env, k)[0]
                    if sp.exists() and json.loads(sp.read_text()).get("status") == "eligible":
                        forks.append((f"fork-{mtag(m)}-{env}-{k}", ["fork", "--model", m, "--env", env, "--idx", str(k), "--phase", phase]))
                        break
        run_jobs(forks, jobs, logdir)
    (RES / phase / ".gate_done").write_text(time.strftime("%Y-%m-%d %H:%M:%S"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["trunk", "fork", "branch", "repair", "gate"])
    ap.add_argument("--model")
    ap.add_argument("--models", nargs="+")
    ap.add_argument("--env")
    ap.add_argument("--envs", nargs="+", default=["wz_pbkdf2", "le_ratelimits"])
    ap.add_argument("--repair-envs", nargs="+", default=["wz_pbkdf2", "le_ratelimits"])
    ap.add_argument("--idx", type=int, default=1)
    ap.add_argument("--arm")
    ap.add_argument("--arms", nargs="+", default=list(r2_arms.R2_ARMS))
    ap.add_argument("--until", type=int, default=12)
    ap.add_argument("--phase", default="gate")
    ap.add_argument("--trunks", type=int, default=2)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--mode", default="auto")
    ap.add_argument("--pilot-forks", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.cmd == "trunk":
        run_trunk(a.model, a.env, a.idx, a.phase, a.mode)
    elif a.cmd == "fork":
        run_fork(a.model, a.env, a.idx, a.phase, a.arms, a.until, a.force)
    elif a.cmd == "branch":
        run_branch(a.model, a.env, a.idx, a.arm, a.phase, a.until)
    elif a.cmd == "repair":
        run_repair(a.model, a.env, a.idx, a.phase, a.mode)
    else:
        gate(a.models, a.envs, a.trunks, a.jobs, a.phase, a.pilot_forks, a.repair_envs)


if __name__ == "__main__":
    main()
