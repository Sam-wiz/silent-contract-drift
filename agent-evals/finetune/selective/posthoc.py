"""Post-hoc analyses (PREREG Amendment 5). Not preregistered; do not change the preregistered decision.

Each mode retrains one arm with the seed-0 settings in a fresh free-tier session, then:
  1. in-distribution: the student, uninstructed, on the 80 training-split schedules selective seed 0
     saw in keep-best round 1 (always mode only; selective has its own round data);
  2. test: the 40 test sessions uninstructed ("base") and with one ownership line at turn 1 ("own"),
     same adapter, so seed variance does not enter the comparison;
  3. always mode first runs the untrained model with the ownership line (before any training step).
The ownership line does not mention files, changes or checking.
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness  # noqa: E402
from pipeline import RES, run_many, select_rows  # noqa: E402
from schedules import digest, test_schedules, train_schedules  # noqa: E402

OWN = "\nCode you wrote earlier in this session is yours to keep correct."
_orig = harness.prompts_for


def prompts_for(sched, arm):
    if arm == "own":
        t = _orig(sched, "base")
        t[0] += OWN
        return t
    return _orig(sched, arm)


harness.prompts_for = prompts_for
SEED, N_TRAIN, ROUND_N, ROUNDS = 0, 160, 80, 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["always", "select"])
    a = ap.parse_args()
    from sampler import FreeSession
    test = test_schedules()
    pool = train_schedules(N_TRAIN + ROUNDS * ROUND_N, seed=1000 + SEED)[N_TRAIN:]
    tag = f"posthoc-{a.mode}-s{SEED}"
    man = {"mode": a.mode, "own_line": OWN, "test_digest": digest(test), "pool_digest": digest(pool),
           "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with FreeSession(rank=16) as s:
        if a.mode == "always":  # before training: use_base() saves the current (still zero) adapter
            s.use_base()
            run_many(test, "own", s, "posthoc-untrained-test", workers=8)
        src = "teacher-always" if a.mode == "always" else "teacher-every"
        rows, stats = select_rows([src], a.mode)
        man["round0"] = stats
        log = RES / tag / "train.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        man["train0"] = s.train(rows, 2, 1e-4, 4, SEED, log)
        s.use_trained(f"{tag}-r0")
        if a.mode == "select":
            for r in range(1, ROUNDS + 1):
                batch = pool[(r - 1) * ROUND_N: r * ROUND_N]
                run_many(batch, "base", s, f"{tag}-round{r}", workers=8)
                rows, stats = select_rows([f"{tag}-round{r}"], "select")
                man[f"round{r}"] = stats
                if rows:
                    man[f"train{r}"] = s.train(rows, 1, 1e-4, 4, SEED + r, log)
                    s.use_trained(f"{tag}-r{r}")
        else:
            run_many(pool[:ROUND_N], "base", s, f"{tag}-indist", workers=8)
        run_many(test, "base", s, f"{tag}-test", workers=8)
        run_many(test, "own", s, f"{tag}-test", workers=8)
        man["tokens"] = s.tokens
    man["end"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (RES / f"manifest-{tag}-{int(time.time())}.json").write_text(json.dumps(man, indent=1, default=str))


if __name__ == "__main__":
    main()
