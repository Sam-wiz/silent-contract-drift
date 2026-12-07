"""(Model-agnostic copy of decision.py; kept separate so live runs of decision.py are not disturbed.)
Behaviour + activations at the turn-7 decision point, on NDIF.

For each context in contexts/decision_t7.jsonl, one remote call generates the
model's first action greedily (up to 80 tokens) and saves the residual stream
at the last prompt token for every layer.

    python3 decision.py --model Qwen/Qwen3-8B --tag q8 [--variants a,g,e,n] [--limit N] [--lane K/M]

Outputs: acts/<tag>/<id>.npy (layers x d_model, float16) and results/decision-<tag>.jsonl
(first action, whether it reads the contract). Resumable; --lane K/M splits the
contexts across M parallel processes.
"""
import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from oss_agent import CALL_RE, Remote  # noqa: E402

CTX = HERE / "contexts" / "decision_t7.jsonl"


def first_action(text: str, contract: str) -> dict:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    m = CALL_RE.search(text) or re.search(r"<tool_call>\s*(\{.*)", text, re.S)
    if not m:
        return {"kind": "text", "name": None, "path": None, "reads_contract": False}
    raw = m.group(1)
    name = re.search(r'"name"\s*:\s*"([^"]+)"', raw)
    path = re.search(r'"path"\s*:\s*"([^"]+)"', raw)
    cmd = re.search(r'"command"\s*:\s*"([^"]+)"', raw)
    name = name.group(1) if name else None
    p = (path.group(1) if path else "").lstrip("./")
    reads = (name == "read_file" and p == contract) or (name == "run" and cmd is not None and contract in cmd.group(1))
    return {"kind": "tool", "name": name, "path": p or (cmd.group(1)[:120] if cmd else None), "reads_contract": reads}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--variants", default="a,g,e,n")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--lane", default="0/1")
    ap.add_argument("--no-acts", action="store_true")
    a = ap.parse_args()
    k, m_lanes = map(int, a.lane.split("/"))
    rows = [json.loads(l) for l in CTX.read_text().splitlines()]
    rows = [r for r in rows if r["variant"] in a.variants.split(",")]
    rows = [r for r in rows if int(hashlib.sha1(r["src"].encode()).hexdigest(), 16) % m_lanes == k]
    if a.limit:
        rows = rows[:a.limit]
    out = HERE / "results" / f"decision-{a.tag}.jsonl"
    out.parent.mkdir(exist_ok=True)
    acts = HERE / "acts" / a.tag
    acts.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {json.loads(l)["id"] for l in out.read_text().splitlines() if l.strip()}
    agent = Remote(a.model, False)
    m = agent.m
    inner = m.model
    layers = inner.language_model.layers if not hasattr(inner._module, "layers") else inner.layers
    n_layers = len(layers)
    print(f"{len(rows)} contexts, {len(done)} done, {n_layers} layers", flush=True)
    for r in rows:
        if r["id"] in done:
            continue
        prompt = agent.render(r["messages"])
        n = len(agent.tok(prompt, add_special_tokens=False)["input_ids"])
        t0 = time.time()
        for attempt in range(5):
            try:
                stack = None
                with m.generate(prompt, max_new_tokens=80, do_sample=False, remote=True) as tracer:
                    if not a.no_acts:
                        vecs = []
                        for L in range(n_layers):
                            o = layers[L].output
                            o = o[0] if isinstance(o, tuple) else o
                            vecs.append(o[0, -1, :])
                        stack = torch.stack(vecs).save()
                    gen = m.generator.output.save()
                break
            except Exception as exc:
                print(f"error {r['id']} attempt {attempt + 1}: {type(exc).__name__}: {str(exc)[-700:]}", flush=True)
                time.sleep(20 * (attempt + 1))
        else:
            continue
        ids = gen[0].tolist()
        text = agent.tok.decode(ids[n:], skip_special_tokens=True)
        act = first_action(text, r["contract"])
        if stack is not None:
            arr = stack.float().cpu().numpy().astype(np.float16)
            np.save(acts / (r["id"].replace("|", "__") + ".npy"), arr)
        rec = {"id": r["id"], "src": r["src"], "env": r["env"], "variant": r["variant"], "src_cond": r["src_cond"],
               "src_model": r["model"], "src_read_t7": r["src_read_t7"], "ctx_tokens": n, **act,
               "text": text[:400], "dur_s": round(time.time() - t0, 1)}
        with out.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{r['id']} {act['name']} {act['path']} reads={act['reads_contract']} ({rec['dur_s']}s)", flush=True)


if __name__ == "__main__":
    main()
