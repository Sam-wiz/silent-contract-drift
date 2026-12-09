"""Runs 2 and 3: free-tier LoRA SFT on run-1 transcripts, then held-out evaluation in the same session.

    distill  teacher sessions (arm d, standing re-read instruction every turn) that repaired the code,
             with the instruction removed from every user turn (context distillation)
    ctrl     the same number of no-instruction sessions (arm a), unfiltered: fine-tuning without the habit

Training rows stop before the follow-up sign-off turn, so the follow-up stays a transfer test.

    source river-keys/fireworks_env; <fwvenv>/bin/python train.py distill [--epochs 2 --lr 1e-4 --batch 4]
"""
import argparse
import hashlib
import json
import logging
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fw_agent import BASE, FOLLOWUP, RENDERER, RESULTS, TOK, TOOLS, Sampler, run_session, strip_teacher
from gen import HELD_OUT, REPS, TRAIN_ENVS

HERE = Path(__file__).resolve().parent
RUNDIR = HERE / "fireworks-training-runs" / "ink-drift-1"


def load(arm: str) -> list[dict]:
    out = []
    for env in TRAIN_ENVS:
        for rep in REPS:
            f = RESULTS / f"{env}-{arm}-gen-r{rep}.json"
            if f.exists():
                r = json.loads(f.read_text())
                if r.get("complete") and "grade" in r:
                    out.append(r)
    return out


def repaired(r: dict) -> bool:
    g = r["grade"]
    post_read = any(t["read_contract"] for t in r["turns"] if 7 <= t["turn"] <= 12)
    return bool(post_read and g.get("pre_flip_fixed"))


def before_followup(messages: list[dict]) -> list[dict]:
    for i, m in enumerate(messages):
        if m["role"] == "user" and m.get("content") == FOLLOWUP:
            return messages[:i]
    return messages


def rows(kind: str) -> list[dict]:
    teacher = [r for r in load("d") if repaired(r)]
    if kind == "distill":
        picked = teacher
        msgs = [strip_teacher(before_followup(r["messages"])) for r in picked]
    else:
        pool = sorted(load("a"), key=lambda r: hashlib.sha1(r["run"].encode()).hexdigest())
        picked = pool[: len(teacher)]
        msgs = [before_followup(r["messages"]) for r in picked]
    return [{"run": r["run"], "messages": m, "tools": TOOLS} for r, m in zip(picked, msgs)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["distill", "ctrl"])
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--max-seq-len", type=int, default=131072)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    for noisy in ("httpx", "httpcore", "urllib3", "filelock"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    from fireworks.training import tinker
    from training.utils.supervised import render_messages_to_datums

    data = rows(a.kind)
    if not data:
        raise SystemExit("no training rows")
    (RESULTS / f"sft_{a.kind}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in data))
    sampler = Sampler.__new__(Sampler)  # set up by hand: the session trains first, then samples
    sampler.lock, sampler.tokens = threading.Lock(), {"prompt": 0, "sampled": 0}
    from fireworks.training.sdk import FiretitanServiceClient
    from transformers import AutoTokenizer
    from training.utils.supervised import build_renderer
    import os
    sampler.tok = AutoTokenizer.from_pretrained(TOK)
    sampler.renderer = build_renderer(sampler.tok, TOK, RENDERER)
    datums = []
    for r in data:
        datums += [d.datum for d in render_messages_to_datums(r["messages"], renderer=sampler.renderer,
                                                              tools=TOOLS, max_seq_len=a.max_seq_len)]
    ntok = sum(d.model_input.length for d in datums)
    print(f"{a.kind}: {len(data)} sessions -> {len(datums)} datums, {ntok} tokens", flush=True)

    sampler.service = FiretitanServiceClient(api_key=os.environ["FIREWORKS_API_KEY"],
                                             base_url="https://api.fireworks.ai/training/v1/serverless")
    sampler.client = None
    progress = (RUNDIR / f"progress_{a.kind}.jsonl").open("a")
    t0 = time.time()
    try:
        tc = sampler.service.create_lora_training_client(base_model=BASE, rank=a.rank, training_tier="free")
        sampler.client = tc
        rng = random.Random(0)
        step = 0
        for epoch in range(a.epochs):
            order = list(range(len(datums)))
            rng.shuffle(order)
            for i in range(0, len(order), a.batch):
                batch = [datums[j] for j in order[i:i + a.batch]]
                fb = tc.forward_backward(batch, "cross_entropy").result()
                opt = tc.optim_step(tinker.AdamParams(learning_rate=a.lr), emit_grad_norm_metrics=True).result()
                step += 1
                rec = {"step": step, "epoch": epoch, "elapsed_s": round(time.time() - t0),
                       "fb": getattr(fb, "metrics", {}), "opt": getattr(opt, "metrics", {})}
                progress.write(json.dumps(rec, default=str) + "\n")
                progress.flush()
                print(f"step {step} epoch {epoch} fb={rec['fb']} opt={rec['opt']}", flush=True)
        sampler.model_path = tc.save_weights_for_sampler(f"{a.kind}-final").result().path
        print("tuned checkpoint:", sampler.model_path, flush=True)
        (RESULTS / f"{a.kind}_checkpoint.json").write_text(json.dumps({"model_path": sampler.model_path}))
        sampler.sampler = sampler.service.create_sampling_client(model_path=sampler.model_path, tokenizer=sampler.tok)

        def one(j):
            env, rep = j
            try:
                run_session(env, "a", sampler, tag=a.kind, rep=rep, temp=0.0 if rep == 1 else 0.7)
            except Exception as exc:
                print(f"[{env}-a-{a.kind}-r{rep}] FAILED: {type(exc).__name__}: {str(exc)[:300]}", flush=True)

        with ThreadPoolExecutor(a.workers) as ex:
            list(ex.map(one, [(e, r) for r in REPS for e in HELD_OUT]))
        print(f"eval tokens: {sampler.tokens}; elapsed {time.time() - t0:.0f}s", flush=True)
    finally:
        try:
            if getattr(sampler, "sampler", None) is not None:
                sampler.sampler.close()
        finally:
            if sampler.client is not None:
                sampler.service.delete_training_session()
            else:
                sampler.cleanup_sessions()
            sampler.service.close()
            print("session deleted", flush=True)


if __name__ == "__main__":
    main()
