"""Run 1: teacher/control data and the held-out baseline, sampled from a free session's step-0 checkpoint.

    source river-keys/fireworks_env; <fwvenv>/bin/python gen.py [--workers 8] [--only envs] [--limit N]
"""
import argparse
import logging
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fw_agent import Sampler, run_session

HERE = Path(__file__).resolve().parent
TRAIN_ENVS = ["billing", "shipping", "orders", "billing_code", "shipping_code"]
HELD_OUT = ["retention", "bottle_limits"]
REPS = [1, 2, 3, 4]


def jobs():
    out = []
    for rep in REPS:  # interleave so partial runs still cover every cell
        for env in HELD_OUT:
            out += [(env, "a", "base", rep), (env, "d", "base", rep)]
        for env in TRAIN_ENVS:
            out += [(env, "d", "gen", rep), (env, "a", "gen", rep)]
    return out


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(name)s %(message)s')
    for noisy in ('httpx', 'httpcore', 'urllib3', 'filelock'):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--reuse", action="store_true", help="PAID: samples a saved checkpoint outside its training session (billed as inference); needs FW_PAID_APPROVED")
    a = ap.parse_args()
    js = jobs()[: a.limit or None]
    t0 = time.time()
    ck = HERE / "results" / "run1_checkpoint.json"
    with (Sampler(json.loads(ck.read_text())["model_path"]) if a.reuse else Sampler()) as s:
        (HERE / "results").mkdir(exist_ok=True)
        if not a.reuse:
            ck.write_text(json.dumps({"model_path": s.model_path}))
        print(f"step-0 checkpoint ready ({time.time() - t0:.0f}s); {len(js)} sessions", flush=True)

        def one(j):
            env, arm, tag, rep = j
            try:
                run_session(env, arm, s, tag=tag, rep=rep, temp=0.0 if rep == 1 else 0.7)
            except Exception as exc:
                import traceback
                tb = "".join(traceback.format_exc().splitlines(True)[-14:])
                print(f"[{env}-{arm}-{tag}-r{rep}] FAILED: {type(exc).__name__}: {str(exc)[:300]}\n{tb}", flush=True)

        with ThreadPoolExecutor(a.workers) as ex:
            list(ex.map(one, js))
        print(f"tokens: {s.tokens}; elapsed {time.time() - t0:.0f}s", flush=True)
    # with --reuse the step-0 session predates this process: run under fwq, whose release deletes it
    print("session deleted", flush=True)


if __name__ == "__main__":
    main()
