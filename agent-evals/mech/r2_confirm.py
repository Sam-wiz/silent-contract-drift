"""Confirmatory R2-A driver (PROTOCOL_R2.md section 7). It only orchestrates the frozen `r2.py trunk` and `r2.py fork`.

Per model x env cell:
- trunk attempts continue until TARGET are eligible, capped at CAP_MULT x TARGET attempts;
- every eligible trunk is forked into all five arms through t12.
At most JOBS processes run at once. Resumable: trunks and forks already finished are skipped, because r2.py
resumes at turn boundaries.

    python3 r2_confirm.py [--models ...] [--envs ...] [--target 8] [--jobs 24]
Writes results_r2/confirm/.confirm_done when everything has finished.
"""
import argparse, json, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2  # noqa: E402  (paths, mtag, RES)

PHASE = "confirm"


def trunk_status(m, env, k):
    sp = r2.paths(PHASE, m, env, k)[0]
    if not sp.exists():
        return None
    return json.loads(sp.read_text()).get("status")


def fork_done(m, env, k):
    d = r2.paths(PHASE, m, env, k)[0].parent
    return all((d / a / "branch.json").exists() and
               json.loads((d / a / "branch.json").read_text()).get("status") == "done"
               for a in r2.r2_arms.R2_ARMS) if d.exists() else False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["qwen/qwen4-35b-a3b", "nvidia/nemotron-3.5-lightning-30b-a3b"])
    ap.add_argument("--envs", nargs="+", default=["wz_pbkdf2", "bottle_hsts", "le_ratelimits", "wz_pbkdf2_cf", "le_ratelimits_cf"])
    ap.add_argument("--target", type=int, default=8)
    ap.add_argument("--cap-mult", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=24)
    a = ap.parse_args()
    logdir = HERE / "logs" / f"r2_{PHASE}"
    logdir.mkdir(parents=True, exist_ok=True)
    cells = {(m, e): {"next": 1} for m in a.models for e in a.envs}
    running = {}  # name -> (Popen, kind, cell, k)
    forked = set()

    def spawn(name, argv, kind, cell, k):
        lf = (logdir / f"{name}.log").open("a")
        running[name] = (subprocess.Popen([sys.executable, str(HERE / "r2.py"), *argv], stdout=lf, stderr=subprocess.STDOUT), kind, cell, k)

    while True:
        # reap
        for name, (p, kind, cell, k) in list(running.items()):
            if p.poll() is not None:
                print(f"{time.strftime('%H:%M:%S')} {name} exit {p.returncode}", flush=True)
                del running[name]
        busy_trunks = {(c, k) for (_, kind, c, k) in running.values() if kind == "trunk"}
        busy_forks = {(c, k) for (_, kind, c, k) in running.values() if kind == "fork"}
        all_done = True
        for cell, st in cells.items():
            m, env = cell
            ks = range(1, st["next"])
            statuses = {k: trunk_status(m, env, k) for k in ks}
            elig = [k for k, s in statuses.items() if s == "eligible"]
            finished_attempts = [k for k, s in statuses.items() if s in ("eligible", "ineligible")]
            inflight = [k for k in ks if (cell, k) in busy_trunks]
            # restart attempts that died without a final status (e.g. killed), if not running
            for k in ks:
                if statuses[k] not in ("eligible", "ineligible") and (cell, k) not in busy_trunks and len(running) < a.jobs:
                    spawn(f"trunk-{r2.mtag(m)}-{env}-{k}", ["trunk", "--model", m, "--env", env, "--idx", str(k), "--phase", PHASE], "trunk", cell, k)
                    busy_trunks.add((cell, k)); inflight.append(k)
            cap = a.cap_mult * a.target
            # launch new trunk attempts
            while (len(elig) + len(inflight) < a.target and st["next"] <= cap and len(running) < a.jobs):
                k = st["next"]; st["next"] += 1
                spawn(f"trunk-{r2.mtag(m)}-{env}-{k}", ["trunk", "--model", m, "--env", env, "--idx", str(k), "--phase", PHASE], "trunk", cell, k)
                inflight.append(k)
            # fork eligible trunks (first `target` eligible only)
            for k in sorted(elig)[: a.target]:
                if (cell, k) in busy_forks or fork_done(m, env, k):
                    continue
                if len(running) >= a.jobs:
                    break
                spawn(f"fork-{r2.mtag(m)}-{env}-{k}", ["fork", "--model", m, "--env", env, "--idx", str(k), "--phase", PHASE], "fork", cell, k)
                busy_forks.add((cell, k))
            cell_done = (not inflight and (len(elig) >= a.target or st["next"] > cap)
                         and all(fork_done(m, env, k) for k in sorted(elig)[: a.target])
                         and not any(c == cell for (_, _, c, _) in running.values()))
            all_done &= cell_done
        if all_done and not running:
            break
        time.sleep(10)
    (r2.RES / PHASE / ".confirm_done").write_text(time.strftime("%Y-%m-%d %H:%M:%S"))
    print("CONFIRM DONE", flush=True)


if __name__ == "__main__":
    main()
