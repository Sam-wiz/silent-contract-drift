"""Activation patching at the decision token: where does the notice's effect live?

For each held-out history, the no-notice context (variant a) is run with the
residual stream at the LAST prompt token of layer L replaced by that layer's
residual from the same history's guard-notice context (variant g), saved by
decision.py. Only the prompt pass is patched; generation then proceeds
normally (later tokens see the patched state through the KV cache of upper
layers). If the model now reads the contract, the final-token state at layer L
is sufficient to carry the decision.

Controls: patch from the README-notice variant (n), which names the wrong file;
and from a different history's g activation (same layer), to separate
"this history's notice" from "a notice-like state in general".

    python3 patch.py --model Qwen/Qwen3-8B --tag q8 --layers 0,4,8,12,16,20,24,28,32,35 --n 20 [--lane K/M]
    python3 patch.py --tag q8 --report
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


def split(src):
    return "train" if int(hashlib.sha1(("split" + src).encode()).hexdigest(), 16) % 2 == 0 else "test"


def act(tag, cid):
    p = HERE / "acts" / tag / (cid.replace("|", "__") + ".npy")
    return np.load(p).astype(np.float32) if p.exists() else None


def run(a):
    import torch
    from decision import first_action
    from oss_agent import Remote
    k, m_lanes = map(int, a.lane.split("/"))
    ctx = {json.loads(l)["id"]: json.loads(l) for l in CTX.read_text().splitlines()}
    srcs = sorted({c["src"] for c in ctx.values() if split(c["src"]) == "test"
                   and act(a.tag, f"{c['src']}|g") is not None and act(a.tag, f"{c['src']}|n") is not None},
                  key=lambda s: hashlib.sha1(s.encode()).hexdigest())[:a.n]
    out = HERE / "results" / f"patch-{a.tag}.jsonl"
    done = {json.loads(l)["key"] for l in out.read_text().splitlines() if l.strip()} if out.exists() else set()
    agent = Remote(a.model, False)
    m = agent.m
    inner = m.model
    layers = inner.language_model.layers if not hasattr(inner._module, "layers") else inner.layers
    jobs = []
    for i, s in enumerate(srcs):
        other = srcs[(i + 1) % len(srcs)]
        for L in map(int, a.layers.split(",")):
            for source in ("g", "n", "g_other"):
                jobs.append((s, L, source, other))
    jobs = [j for i, j in enumerate(jobs) if i % m_lanes == k]
    print(f"{len(srcs)} histories, {len(jobs)} jobs ({len(done)} done)", flush=True)
    for s, L, source, other in jobs:
        key = f"{s}|{L}|{source}"
        if key in done:
            continue
        donor = act(a.tag, f"{other}|g") if source == "g_other" else act(a.tag, f"{s}|{source}")
        vec = torch.tensor(donor[L])
        r = ctx[f"{s}|a"]
        prompt = agent.render(r["messages"])
        n = len(agent.tok(prompt, add_special_tokens=False)["input_ids"])
        steps = 60
        t0 = time.time()
        for attempt in range(5):
            try:
                with m.generate(prompt, max_new_tokens=steps, min_new_tokens=steps, do_sample=False, remote=True) as tr:
                    for step in tr.iter[0:1]:
                        h = layers[L].output
                        h = h[0] if isinstance(h, tuple) else h
                        h[0, -1, :] = vec.to(h.dtype).to(h.device)
                    gen = m.generator.output.save()
                break
            except Exception as exc:
                print(f"error {key} attempt {attempt + 1}: {type(exc).__name__}: {str(exc)[-300:]}", flush=True)
                time.sleep(20 * (attempt + 1))
        else:
            continue
        text = agent.tok.decode(gen[0].tolist()[n:], skip_special_tokens=True)
        fa = first_action(text, r["contract"])
        rec = {"key": key, "src": s, "layer": L, "source": source, **fa, "text": text[:300],
               "dur_s": round(time.time() - t0, 1)}
        with out.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{key} -> {fa['name']} {fa['path']} reads={fa['reads_contract']}", flush=True)


def report(tag):
    rows = [json.loads(l) for l in (HERE / "results" / f"patch-{tag}.jsonl").read_text().splitlines() if l.strip()]
    cell = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        c = cell[(r["layer"], r["source"])]
        c[0] += 1
        c[1] += r["reads_contract"]
        c[2] += (r["name"] == "read_file" and not r["reads_contract"])
    print("layer  source    n  reads_contract  reads_other_file")
    for k in sorted(cell):
        print(f"{k[0]:5}  {k[1]:8}{cell[k][0]:3}  {cell[k][1]:14}  {cell[k][2]:16}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--layers", default="0,4,8,12,16,20,24,28,32,35")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--lane", default="0/1")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    report(a.tag) if a.report else run(a)
