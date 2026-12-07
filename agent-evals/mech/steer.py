"""Steer the re-read decision: add a notice direction to no-notice contexts.

Directions are differences of mean residual-stream activations (last prompt
token, per layer) between matched variants of the same histories, computed on
TRAIN histories only (decision.py output):
  g_a   guard notice (names the contract) minus no notice
  e_a   generic notice (no file named) minus no notice
  g_n   guard notice minus the same notice naming README.md (file-specific part)
  rand  random direction with the norm of g_a at that layer (control)
On held-out TEST histories, variant `a` (no notice) is generated with
alpha * direction added to layer L's output at every position and every step.

    python3 steer.py dirs --tag q8                       # compute directions -> acts/<tag>/dirs.npz
    python3 steer.py run --model Qwen/Qwen3-8B --tag q8 --layers 12,18,24 --alphas 1,2,4 \
                     --dirs g_a,e_a,g_n,rand --n 30 [--lane K/M] [--src-variant a]
    python3 steer.py report --tag q8
"""
import argparse
import hashlib
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CTX = HERE / "contexts" / "decision_t7.jsonl"


def split(src: str) -> str:
    return "train" if int(hashlib.sha1(("split" + src).encode()).hexdigest(), 16) % 2 == 0 else "test"


def load_acts(tag):
    rows = [json.loads(l) for l in (HERE / "results" / f"decision-{tag}.jsonl").read_text().splitlines() if l.strip()]
    acts = {}
    for r in rows:
        p = HERE / "acts" / tag / (r["id"].replace("|", "__") + ".npy")
        if p.exists():
            acts[r["id"]] = np.load(p).astype(np.float32)
    return rows, acts


def dirs(tag):
    rows, acts = load_acts(tag)
    by = defaultdict(dict)
    for r in rows:
        if r["id"] in acts and split(r["src"]) == "train":
            by[r["src"]][r["variant"]] = acts[r["id"]]
    out = {}
    for name, (x, y) in {"g_a": ("g", "a"), "e_a": ("e", "a"), "g_n": ("g", "n")}.items():
        diffs = [v[x] - v[y] for v in by.values() if x in v and y in v]
        out[name] = np.mean(diffs, axis=0)
        print(f"{name}: {len(diffs)} train pairs; norm by layer (every 6th):",
              [round(float(np.linalg.norm(out[name][L])), 1) for L in range(0, out[name].shape[0], 6)])
    rng = np.random.default_rng(0)
    r = rng.standard_normal(out["g_a"].shape).astype(np.float32)
    out["rand"] = r / np.linalg.norm(r, axis=1, keepdims=True) * np.linalg.norm(out["g_a"], axis=1, keepdims=True)
    # typical residual norm per layer, for scale
    allacts = np.stack([a for a in acts.values()])
    out["resid_norm"] = np.linalg.norm(allacts, axis=2).mean(axis=0)
    np.savez(HERE / "acts" / tag / "dirs.npz", **out)
    print("residual norm by layer (every 6th):", [round(float(x), 1) for x in out["resid_norm"][::6]])


def run(a):
    import torch
    from decision import first_action
    from oss_agent import Remote
    with np.load(HERE / "acts" / a.tag / "dirs.npz") as z:  # eager: the trace must not capture a file handle
        D = {k: z[k] for k in z.files}
    k, m_lanes = map(int, a.lane.split("/"))
    ctx = [json.loads(l) for l in CTX.read_text().splitlines()]
    test = sorted({r["src"] for r in ctx if split(r["src"]) == "test"},
                  key=lambda s: hashlib.sha1(s.encode()).hexdigest())[:a.n]
    todo = [r for r in ctx if r["src"] in test and r["variant"] == a.src_variant]
    out = HERE / "results" / f"steer-{a.tag}.jsonl"
    done = {json.loads(l)["key"] for l in out.read_text().splitlines() if l.strip()} if out.exists() else set()
    agent = Remote(a.model, False)
    m = agent.m
    jobs = []
    for r in todo:
        jobs.append((r, "none", 0, 0.0))
        for d in a.dirs.split(","):
            for L in map(int, a.layers.split(",")):
                for al in map(float, a.alphas.split(",")):
                    jobs.append((r, d, L, al))
    jobs = [j for i, j in enumerate(jobs) if i % m_lanes == k]
    print(f"{len(jobs)} jobs ({len(done)} done)", flush=True)
    for r, d, L, al in jobs:
        key = f"{r['id']}|{d}|{L}|{al}"
        if key in done:
            continue
        prompt = agent.render(r["messages"])
        n = len(agent.tok(prompt, add_special_tokens=False)["input_ids"])
        steps = 60
        t0 = time.time()
        vec = torch.tensor(D[d][L] * al) if d != "none" else None
        for attempt in range(5):
            try:
                with m.generate(prompt, max_new_tokens=steps, min_new_tokens=steps, do_sample=False, remote=True) as tr:
                    if vec is not None:
                        for step in tr.iter[:steps]:
                            h = m.model.layers[L].output
                            h = h[0] if isinstance(h, tuple) else h
                            h[:] = h + vec.to(h.dtype).to(h.device)
                    gen = m.generator.output.save()
                break
            except Exception as exc:
                print(f"error {key} attempt {attempt + 1}: {type(exc).__name__}: {str(exc)[:200]}", flush=True)
                time.sleep(20 * (attempt + 1))
        else:
            continue
        text = agent.tok.decode(gen[0].tolist()[n:], skip_special_tokens=True)
        act = first_action(text, r["contract"])
        rec = {"key": key, "id": r["id"], "src": r["src"], "src_cond": r["src_cond"], "variant": r["variant"],
               "dir": d, "layer": L, "alpha": al, **act, "text": text[:300], "dur_s": round(time.time() - t0, 1)}
        with out.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{key} -> {act['name']} {act['path']} reads={act['reads_contract']}", flush=True)


def report(tag):
    rows = [json.loads(l) for l in (HERE / "results" / f"steer-{tag}.jsonl").read_text().splitlines() if l.strip()]
    cell = defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        c = cell[(r["variant"], r["dir"], r["layer"], r["alpha"])]
        c[0] += 1
        c[1] += r["reads_contract"]
        c[2] += r["kind"] == "tool"
        c[3] += r["name"] == "read_file"
    print(f"{'variant':8}{'dir':6}{'layer':>6}{'alpha':>6}{'n':>4}{'contract':>10}{'any tool':>10}{'any read':>10}")
    for k in sorted(cell, key=lambda x: (x[0], x[1] != "none", x[1], x[2], x[3])):
        n, c, t, rd = cell[k]
        print(f"{k[0]:8}{k[1]:6}{k[2]:>6}{k[3]:>6}{n:>4}{c:>10}{t:>10}{rd:>10}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dirs", "run", "report"])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--model")
    ap.add_argument("--layers", default="12,18,24")
    ap.add_argument("--alphas", default="1,2,4")
    ap.add_argument("--dirs", default="g_a,e_a,g_n,rand")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--lane", default="0/1")
    ap.add_argument("--src-variant", default="a")
    a = ap.parse_args()
    {"dirs": lambda: dirs(a.tag), "run": lambda: run(a), "report": lambda: report(a.tag)}[a.cmd]()
