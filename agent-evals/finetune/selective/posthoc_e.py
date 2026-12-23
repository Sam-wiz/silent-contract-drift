"""Post-hoc control for the ownership line (PREREG Amendment 6). Not preregistered; does not change the decision.

One fresh selective retrain (seed-0 settings, training seed 2, both keep-best rounds) in one free-tier session,
then the 40 test sessions under four conditions with the same adapter, temperature 0.7:
  A "base"    no line                      -> defines N
  B "base2"   no line, independent resample -> null conversion rate
  C "own"     ownership line at turn 1
  D "placebo" same-length neutral line at turn 1
Sampling seeds depend on the arm name, so B is a fresh draw, not a replay of A.
All 160 (session, condition) runs are pooled and shuffled with a fixed seed before running, so drift within the
session does not line up with condition.
"""
import json
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness  # noqa: E402
from pipeline import RES, run_many, select_rows  # noqa: E402
from schedules import digest, test_schedules, train_schedules  # noqa: E402

OWN = "\nCode you wrote earlier in this session is yours to keep correct."
PLACEBO = "\nUse four-space indentation in any Python code you write."
CONDS = ("base", "base2", "own", "placebo")
_orig = harness.prompts_for


def prompts_for(sched, arm):
    if arm in ("base2", "own", "placebo"):
        t = _orig(sched, "base")
        t[0] += {"base2": "", "own": OWN, "placebo": PLACEBO}[arm]
        return t
    return _orig(sched, arm)


harness.prompts_for = prompts_for
SEED, N_TRAIN, ROUND_N, ROUNDS, ORDER_SEED = 2, 160, 80, 2, "amendment-6"


def main():
    from sampler import FreeSession
    test = test_schedules()
    pool = train_schedules(N_TRAIN + ROUNDS * ROUND_N, seed=1000 + SEED)[N_TRAIN:]
    tag = f"posthoc-e-select-s{SEED}"
    jobs = [(s, c) for s in test for c in CONDS]
    random.Random(ORDER_SEED).shuffle(jobs)
    man = {"own_line": OWN, "placebo_line": PLACEBO, "conditions": CONDS, "train_seed": SEED,
           "test_digest": digest(test), "pool_digest": digest(pool),
           "order": [f"{s['id']}-{c}" for s, c in jobs],
           "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with FreeSession(rank=16) as s:
        rows, stats = select_rows(["teacher-every"], "select")
        man["round0"] = stats
        log = RES / tag / "train.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        man["train0"] = s.train(rows, 2, 1e-4, 4, SEED, log)
        s.use_trained(f"{tag}-r0")
        for r in range(1, ROUNDS + 1):
            batch = pool[(r - 1) * ROUND_N: r * ROUND_N]
            run_many(batch, "base", s, f"{tag}-round{r}", workers=8)
            rows, stats = select_rows([f"{tag}-round{r}"], "select")
            man[f"round{r}"] = stats
            if rows:
                man[f"train{r}"] = s.train(rows, 1, 1e-4, 4, SEED + r, log)
                s.use_trained(f"{tag}-r{r}")
        test_tag = f"{tag}-test"
        done = {p.name for p in (RES / test_tag).glob("*.json")
                if json.loads(p.read_text()).get("complete")} if (RES / test_tag).exists() else set()
        todo = [(sc, c) for sc, c in jobs if f"{sc['id']}-{c}.json" not in done]
        print(f"{test_tag}: {len(todo)} of {len(jobs)} runs (4 conditions, shuffled)", flush=True)
        with ThreadPoolExecutor(8) as ex:
            list(ex.map(lambda j: harness.run(j[0], j[1], s, tag=test_tag, temp=0.7), todo))
        man["tokens"] = s.tokens
    man["end"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (RES / f"manifest-{tag}-{int(time.time())}.json").write_text(json.dumps(man, indent=1, default=str))


if __name__ == "__main__":
    main()
