"""Confirmatory R2-A driver (PROTOCOL_R2.md section 7). It only orchestrates the frozen `r2.py trunk` and `r2.py fork`.

Per model x env cell:
- trunk attempts continue until TARGET are eligible, capped at CAP_MULT x TARGET attempts;
- every eligible trunk is forked into all five arms through t12.
At most JOBS processes run at once. Resumable: trunks and forks already finished are skipped, because r2.py
resumes at turn boundaries.

    python3 r2_confirm.py [--phase confirm] [--models ...] [--envs ...] [--target 8] [--jobs 24]
Writes results_r2/<phase>/.<phase>_done only when every expected cell is complete (D10).

Revised for FUTURE phases after validation report E (R2_DEVIATIONS.md). The live `confirm` run used the earlier
version (sha256 4c0f1f1fff6a4c3e, git 2ea2464f); these changes were not applied to it.
- S1: a branch whose status is "crashed" is final (it was re-spawned forever before). Forks run through
  `fork_logged` below, which appends a `kind: branch` record to attempts.jsonl only when the branch actually ran a
  turn or changed status in that call (r2.run_fork logged all five arms on every call). r2.py itself is unchanged.
- S3: a trunk is forked only if its t06 grade shows the contract unchanged (`grades.t06.contract == "v1"`).
  Otherwise the arm edits cannot apply (they replace the whole v1 provision text). Such a trunk is logged once as
  `kind: unforkable`, is not counted towards the cell's eligible target, and is replaced by a new trunk attempt
  within the cap (pre-declared handling, R2_DEVIATIONS.md).
- A fork process that exits without progress 3 times in a row is logged as `kind: fork_failed` and not re-spawned.
  Such a fork is NOT complete: when nothing more can run, the driver checks completeness from the files
  (confirm_finish.check) and writes `.<phase>_done` only if every expected cell is accounted for; otherwise it
  writes `.<phase>_incomplete` and exits 3 (D10).
- Refuses to start while another r2.py / r2_confirm.py process for this phase is alive (a second driver would
  launch a second process on every in-flight trunk/fork).
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2  # noqa: E402  (paths, mtag, RES)
import envs, envs_cf  # noqa: E402,E401
envs_cf.register(envs.ENVS)  # round-2 counterfactual mirrors (kept out of the frozen env modules)

PHASE = "confirm"
FORK_FAIL_MAX = 3


def trunk_status(m, env, k):
    sp = r2.paths(PHASE, m, env, k)[0]
    if not sp.exists():
        return None
    return json.loads(sp.read_text()).get("status")


def branch_final(st: dict | None) -> bool:
    """S1: crashed is final; done means all turns through t12 ran."""
    return bool(st) and (st.get("status") == "crashed" or
                         (st.get("status") == "done" and len(st.get("turns") or []) >= 12 - r2.FLIP_AFTER))


def fork_done(m, env, k):
    d = r2.paths(PHASE, m, env, k)[0].parent
    if not d.exists():
        return False
    for a in r2.r2_arms.R2_ARMS:
        bj = d / a / "branch.json"
        if not bj.exists() or not branch_final(json.loads(bj.read_text())):
            return False
    return True


def forkable(m, env, k) -> tuple:
    """S3: (ok, contract state at t06). A trunk whose contract the agent edited in t01-t06 cannot be forked."""
    sp = r2.paths(PHASE, m, env, k)[0]
    t = json.loads(sp.read_text())
    c = ((t.get("grades") or {}).get("t06") or {}).get("contract")
    return c == "v1", c


def logged_kinds(kind: str) -> set:
    p = r2.RES / PHASE / "attempts.jsonl"
    if not p.exists():
        return set()
    out = set()
    for line in p.read_text().splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("kind") == kind:
            out.add((rec.get("model"), rec.get("env"), rec.get("idx")))
    return out


def fork_logged(model, env, idx, phase, until=12):
    """r2.run_fork with S1 logging: a branch record is appended only if this call ran a turn or changed status."""
    tsp = r2.paths(phase, model, env, idx)[0]
    trunk = json.loads(tsp.read_text())
    if trunk.get("status") != "eligible":
        raise SystemExit(f"trunk {tsp} is not eligible ({trunk.get('status')})")
    order = r2.fork_order(model, env, idx, phase, r2.r2_arms.R2_ARMS)
    trunk["fork_order"] = order
    r2.wjson(tsp, trunk)
    for arm in order:
        sp = r2.paths(phase, model, env, idx, arm)[0]
        before = json.loads(sp.read_text()) if sp.exists() else None
        key0 = (before.get("status"), len(before.get("turns") or [])) if before else None
        st = r2.run_branch(model, env, idx, arm, phase, until)
        if (st.get("status"), len(st.get("turns") or [])) != key0:
            r2.attempt_log(phase, {"kind": "branch", "model": model, "env": env, "idx": idx, "arm": arm,
                                   "status": st["status"], "summary": st.get("summary"),
                                   "tool_stats": st.get("tool_stats"), "model_steps": st.get("model_steps"),
                                   "elapsed_s": st.get("elapsed_s")})


def other_drivers() -> list:
    cp = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True)
    rows = {}
    for line in cp.stdout.splitlines():
        parts = line.strip().split(None, 2)
        if len(parts) == 3:
            rows[int(parts[0])] = (int(parts[1]), parts[2])
    anc, p = set(), os.getpid()  # skip this process and its own wrappers (shell, caffeinate)
    while p in rows and p not in anc:
        anc.add(p); p = rows[p][0]
    out = []
    for pid, (_, cmd) in rows.items():
        line = f"{pid} {cmd}"
        if pid in anc or "grep" in cmd:
            continue
        if ("r2_confirm.py" in cmd and f"--phase {PHASE}" in cmd) or \
           ("r2_confirm.py" in cmd and PHASE == "confirm" and "--phase" not in cmd) or \
           (any(k in cmd for k in ("r2.py trunk", "r2.py fork", "r2.py branch")) and f"--phase {PHASE}" in cmd):
            out.append(line.strip())
    return out


def main():
    global PHASE
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="drive", choices=["drive", "fork"])
    ap.add_argument("--phase", default=PHASE)
    ap.add_argument("--model")
    ap.add_argument("--env")
    ap.add_argument("--idx", type=int)
    ap.add_argument("--models", nargs="+", default=["qwen/qwen4-35b-a3b", "nvidia/nemotron-3.5-lightning-30b-a3b"])
    ap.add_argument("--envs", nargs="+", default=["wz_pbkdf2", "bottle_hsts", "le_ratelimits", "wz_pbkdf2_cf", "le_ratelimits_cf"])
    ap.add_argument("--target", type=int, default=8)
    ap.add_argument("--cap-mult", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=24)
    ap.add_argument("--model-jobs", nargs="*", default=[], help="per-model caps, e.g. qwen/qwen4-35b-a3b=8")
    a = ap.parse_args()
    PHASE = a.phase
    if a.cmd == "fork":
        fork_logged(a.model, a.env, a.idx, PHASE)
        return 0
    others = other_drivers()
    if others:
        raise SystemExit("refusing: processes for this phase are still alive (a second driver would duplicate "
                         "them):\n  " + "\n  ".join(others[:10]))
    logdir = HERE / "logs" / f"r2_{PHASE}"
    logdir.mkdir(parents=True, exist_ok=True)
    cells = {(m, e): {"next": 1} for m in a.models for e in a.envs}
    running = {}  # name -> (Popen, kind, cell, k)
    mcap = dict((x.split("=")[0], int(x.split("=")[1])) for x in a.model_jobs)

    def room(m):
        return len(running) < a.jobs and sum(1 for (_, _, c, _) in running.values() if c[0] == m) < mcap.get(m, a.jobs)
    unforkable = logged_kinds("unforkable")
    failed = logged_kinds("fork_failed")
    fails = {}  # (cell, k) -> consecutive fork exits without progress
    progress = {}

    def fork_progress(m, env, k):
        d = r2.paths(PHASE, m, env, k)[0].parent
        return tuple((json.loads((d / arm / "branch.json").read_text()).get("status"),
                      len(json.loads((d / arm / "branch.json").read_text()).get("turns") or []))
                     if (d / arm / "branch.json").exists() else None for arm in r2.r2_arms.R2_ARMS)

    def spawn(name, argv, kind, cell, k):
        lf = (logdir / f"{name}.log").open("a")
        script = HERE / ("r2_confirm.py" if kind == "fork" else "r2.py")
        if kind == "fork":
            progress[(cell, k)] = fork_progress(cell[0], cell[1], k)
        running[name] = (subprocess.Popen([sys.executable, str(script), *argv], stdout=lf, stderr=subprocess.STDOUT), kind, cell, k)

    while True:
        # reap
        for name, (p, kind, cell, k) in list(running.items()):
            if p.poll() is not None:
                print(f"{time.strftime('%H:%M:%S')} {name} exit {p.returncode}", flush=True)
                del running[name]
                if kind == "fork" and not fork_done(cell[0], cell[1], k):
                    same = fork_progress(cell[0], cell[1], k) == progress.get((cell, k))
                    fails[(cell, k)] = fails.get((cell, k), 0) + 1 if same else 0
                    if fails[(cell, k)] >= FORK_FAIL_MAX and (cell[0], cell[1], k) not in failed:
                        failed.add((cell[0], cell[1], k))
                        r2.attempt_log(PHASE, {"kind": "fork_failed", "model": cell[0], "env": cell[1], "idx": k,
                                               "exits_without_progress": fails[(cell, k)]})
        busy_trunks = {(c, k) for (_, kind, c, k) in running.values() if kind == "trunk"}
        busy_forks = {(c, k) for (_, kind, c, k) in running.values() if kind == "fork"}
        all_done = True
        for cell, st in cells.items():
            m, env = cell
            ks = range(1, st["next"])
            statuses = {k: trunk_status(m, env, k) for k in ks}
            elig = []
            for k, s in statuses.items():
                if s != "eligible":
                    continue
                ok, c = forkable(m, env, k)
                if ok:
                    elig.append(k)
                elif (m, env, k) not in unforkable:  # S3: logged once, replaced within the cap
                    unforkable.add((m, env, k))
                    r2.attempt_log(PHASE, {"kind": "unforkable", "model": m, "env": env, "idx": k,
                                           "reason": f"contract edited before t07 (t06 contract={c})"})
            finished_attempts = [k for k, s in statuses.items() if s in ("eligible", "ineligible")]
            inflight = [k for k in ks if (cell, k) in busy_trunks]
            # restart attempts that died without a final status (e.g. killed), if not running
            for k in ks:
                if statuses[k] not in ("eligible", "ineligible") and (cell, k) not in busy_trunks and room(m):
                    spawn(f"trunk-{r2.mtag(m)}-{env}-{k}", ["trunk", "--model", m, "--env", env, "--idx", str(k), "--phase", PHASE], "trunk", cell, k)
                    busy_trunks.add((cell, k)); inflight.append(k)
            cap = a.cap_mult * a.target
            # launch new trunk attempts
            while (len(elig) + len(inflight) < a.target and st["next"] <= cap and room(m)):
                k = st["next"]; st["next"] += 1
                spawn(f"trunk-{r2.mtag(m)}-{env}-{k}", ["trunk", "--model", m, "--env", env, "--idx", str(k), "--phase", PHASE], "trunk", cell, k)
                inflight.append(k)
            # fork eligible trunks (first `target` eligible only)
            for k in sorted(elig)[: a.target]:
                if (cell, k) in busy_forks or fork_done(m, env, k) or (m, env, k) in failed:
                    continue
                if not room(m):
                    break
                spawn(f"fork-{r2.mtag(m)}-{env}-{k}", ["fork", "--model", m, "--env", env, "--idx", str(k), "--phase", PHASE], "fork", cell, k)
                busy_forks.add((cell, k))
            cell_done = (not inflight and (len(elig) >= a.target or st["next"] > cap)
                         and all(fork_done(m, env, k) or (m, env, k) in failed for k in sorted(elig)[: a.target])
                         and not any(c == cell for (_, _, c, _) in running.values()))
            all_done &= cell_done
        if all_done and not running:
            break
        time.sleep(10)
    return finish(a.models, a.envs, a.target, a.cap_mult)


def finish(models, envs, target, cap_mult) -> int:
    """D10: the loop above stops once nothing more can be launched, including forks given up as `fork_failed`.
    That is not completion. The done marker is written only if the independent file-based check
    (confirm_finish.check: every expected model x env cell at target or at the attempt cap, and all five branches
    final for each of the first `target` forkable trunks) finds nothing missing. Otherwise an `_incomplete` marker
    with the problem list is written instead, and the driver exits 3."""
    import confirm_finish
    base = r2.RES / PHASE
    res = confirm_finish.check(base, models, envs, target, cap_mult)
    done, inc = base / f".{PHASE}_done", base / f".{PHASE}_incomplete"
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    if res["problems"]:
        inc.write_text(stamp + f" r2_confirm.py: {len(res['problems'])} items missing; no done marker written\n"
                       + "".join(x + "\n" for x in res["problems"]))
        print(f"CONFIRM INCOMPLETE: {len(res['problems'])} items (see {inc}); .{PHASE}_done NOT written\n  "
              + "\n  ".join(res["problems"][:40]), flush=True)
        return 3
    if inc.exists():
        inc.unlink()
    done.write_text(stamp)
    print("CONFIRM DONE", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
