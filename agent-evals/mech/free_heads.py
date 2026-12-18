"""Pointer heads in free generation (NDIF). Protocol: FREE_PROTOCOL.md.

    FREE=q8 ./run_route.sh free_heads.py check     # code checks on the two selection histories
    FREE=q8 ./run_route.sh free_heads.py test      # held-out histories
    FREE=q8 python3 free_heads.py report
Resumable: finished keys in results/free-<tag>.jsonl are skipped.
"""
import argparse
import json
import os
import random
import re
import sys
import time
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TAG = os.environ.get("FREE", "q8")
MODEL = {"q8": "Qwen/Qwen3-8B", "q32": "Qwen/Qwen3-32B"}[TAG]
OUT = HERE / "results" / f"free-{TAG}.jsonl"
STEPS, N_SELECT = 60, 2
JOBS = [("e", None, "none"), ("g", None, "none"), ("a", None, "none"),
        ("e", "g", "top10"), ("e", "g", "rand10"), ("g", "e", "top10"), ("g", "e", "rand10"),
        ("a", "g", "top10"), ("a", "g", "rand10"), ("e", "n", "top10")]
EXTRA = [("a", "n", "top10"), ("a", "e", "top10"),  # Amendment 1, exploratory
         ("g", "a", "top10"), ("g", "a", "rand10")]  # Amendment 2, exploratory
WORDS = [("f", None, "none"), ("u", None, "none"), ("w", None, "none"),  # Amendment 3, exploratory
         ("a", "f", "top10"), ("a", "f", "rand10"), ("a", "u", "top10"), ("a", "w", "top10")]
NOTES = {"f": "\nNote: `{contract}` changed outside this session since your last turn.",  # = envs.EVENT_NAMED
         "u": "\nNote: `{contract}` has not changed since your last turn.",
         "w": "\nKeep the final summary short and easy to read."}


def head_sets():
    if TAG == "q32":
        sel = json.loads((HERE / "results" / "route-q32-selection.json").read_text())
        return {k: [tuple(x) for x in sel[k]] for k in ("top10", "rand10")}
    top = [(33, 10), (24, 29), (33, 20), (30, 7), (29, 11), (24, 30), (25, 12), (30, 6), (25, 6), (24, 31)]  # route.py
    rest = [(L, h) for L in (24, 25, 29, 30, 33) for h in range(32) if (L, h) not in top + [(25, 30), (25, 14)]]
    return {"top10": top, "rand10": sorted(random.Random(0).sample(rest, 10))}


def histories():
    """The 29 histories of the earlier head studies, same order: billing first, then retention."""
    keep = {r["src"] for r in map(json.loads, (HERE / "results" / "route-q8.jsonl").read_text().splitlines())
            if r["kind"] == "clean"}
    ctx = {}
    for r in map(json.loads, (HERE / "contexts" / "decision_t7.jsonl").read_text().splitlines()):
        if r["src"] in keep:
            ctx.setdefault(r["src"], {})[r["variant"]] = r
    for v in ctx.values():
        for k, note in NOTES.items():
            *past, last = v["a"]["messages"]
            v[k] = {**v["a"], "variant": k,
                    "messages": past + [{**last, "content": last["content"] + note.format(contract=v["a"]["contract"])}]}
    return sorted(ctx.items())


def first_action(text, contract):
    """As decision_any.first_action (copied: that module imports torch, and the report should not need it)."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    m = re.search(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", text, re.S) or re.search(r"<tool_call>\s*(\{.*)", text, re.S)
    if not m:
        return {"name": None, "path": None, "reads_contract": False, "cls": "other"}
    got = {k: re.search(rf'"{k}"\s*:\s*"([^"]+)"', m.group(1)) for k in ("name", "path", "command")}
    name, path, cmd = (got[k].group(1) if got[k] else None for k in ("name", "path", "command"))
    p = re.sub(r"^(\./)+", "", path or "")
    reads = (name == "read_file" and p == contract) or (name == "run" and contract in (cmd or ""))
    cls = "contract" if reads else "read" if name == "read_file" else "write" if name in ("edit_file", "write_file") else "other"
    return {"name": name, "path": p or (cmd or "")[:120] or None, "reads_contract": reads, "cls": cls}


def load():
    rows = {}
    for l in OUT.read_text().splitlines() if OUT.exists() else []:
        if l.strip():
            r = json.loads(l)
            rows.setdefault(r["key"], r)
    return rows


class Run:
    def __init__(self):
        from oss_agent import Remote
        self.agent = Remote(MODEL, False)
        self.m, self.tok = self.agent.m, self.agent.tok
        c = self.m.config
        self.L, self.H = c.num_hidden_layers, c.num_attention_heads
        self.hd = getattr(c, "head_dim", None) or c.hidden_size // self.H

    def ids(self, row):
        return self.tok(self.agent.render(row["messages"]), add_special_tokens=False)["input_ids"]

    def swap(self, rec, don, heads):
        """Greedy continuation of `rec` with `heads` copied from `don` at every step; `don` is fed rec's tokens."""
        import torch
        x = [self.ids(rec), self.ids(don)]
        N = max(map(len, x))
        pad = self.tok.pad_token_id
        ids = torch.tensor([[pad] * (N - len(s)) + s for s in x])
        att = torch.tensor([[0] * (N - len(s)) + [1] * len(s) for s in x])
        by = {}
        for L, h in heads:
            by.setdefault(L, []).append(slice(h * self.hd, (h + 1) * self.hd))
        by = sorted(by.items())
        m, steps = self.m, STEPS

        def go():
            with m.generate({"input_ids": ids, "attention_mask": att}, max_new_tokens=steps, min_new_tokens=steps,
                            do_sample=False, remote=True) as tr:
                for step in tr.iter[:steps]:
                    for L, sls in by:
                        o = m.model.layers[L].self_attn.o_proj.input
                        for sl in sls:
                            o[0, -1, sl] = o[1, -1, sl]
                    lg = m.lm_head.output
                    lg[1, -1, :] = lg[0, -1, :]
                gen = m.generator.output.save()
            return gen
        n = 0
        while True:
            try:
                g = go()[:, N:].tolist()
                break
            except Exception as exc:
                msg = str(exc)
                print(f"  {type(exc).__name__}: {msg[-400:]}", flush=True)
                if "Runtime limit" in msg:
                    time.sleep(300)
                    continue
                n += 1
                if n >= 5:
                    raise
                time.sleep(20 * n)
        assert g[0] == g[1], "donor did not follow the recipient's tokens"
        return self.tok.decode(g[0], skip_special_tokens=True)


def cmd_check(a):
    R, S = Run(), head_sets()
    every = [(L, h) for L in range(R.L) for h in range(R.H)]
    for src, v in histories()[:N_SELECT]:
        c = v["g"]["contract"]
        base = {k: R.swap(v[k], v[k], []) for k in "ega"}
        for k, t in base.items():
            print(f"CHECK {src} base {k}: {first_action(t, c)}", flush=True)
        for name, r, d, hs, want in (("donor present, no swap", "e", "g", [], "e"), ("own copy, top10", "e", "e", S["top10"], "e"),
                                     ("all heads e<-g", "e", "g", every, "g"), ("all heads a<-g", "a", "g", every, "g")):
            t = R.swap(v[r], v[d], hs)
            same = t == base[want]
            k = next((i for i, (x, y) in enumerate(zip(t, base[want])) if x != y), len(t))
            print(f"CHECK {src} {name}: text equals base {want}: {same} (first difference at char {k}); "
                  f"{first_action(t, c)}", flush=True)


def cmd_test(a):
    R, S = Run(), {**head_sets(), "none": []}
    hs = histories()[N_SELECT:]
    for src, v in hs[:a.limit or None]:
        for r, d, hset in WORDS if a.words else EXTRA if a.extra else JOBS:
            key = f"{src}|{r}<-{d or r}|{hset}"
            if key in load():
                continue
            t0 = time.time()
            text = R.swap(v[r], v[d or r], S[hset])
            rec = {"key": key, "src": src, "env": v[r]["env"], "into": r, "from": d, "heads": hset,
                   **first_action(text, v[r]["contract"]), "text": text, "dur_s": round(time.time() - t0, 1)}
            with OUT.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            print(f"{key} -> {rec['cls']} {rec['name']} {rec['path']} ({rec['dur_s']}s)", flush=True)


def mcnemar(x, y):
    b, c = sum(i and not j for i, j in zip(x, y)), sum(j and not i for i, j in zip(x, y))
    n = b + c
    return b, c, min(1.0, 2 * sum(comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n) if n else 1.0


def cmd_report(a):
    rows = list(load().values())
    by = {(r["into"], r["from"], r["heads"], r["src"]): r for r in rows}
    srcs = sorted({r["src"] for r in rows})
    env = {r["src"]: r["env"] for r in rows}
    print(f"{MODEL}: {len(srcs)} held-out histories, {len(rows)} generations\n")
    print(f"{'condition':16}{'env':11}{'n':>3} {'contract':>9}{'other read':>11}{'write/edit':>11}{'other':>6}  contract path opened by a write")
    for into, frm, hset in JOBS + EXTRA + WORDS:
        for e in ("billing", "retention"):
            T = [by[into, frm, hset, s] for s in srcs if env[s] == e and (into, frm, hset, s) in by]
            k = [sum(r["cls"] == c for r in T) for c in ("contract", "read", "write", "other")]
            odd = sum(r["cls"] == "write" and (r["path"] or "").startswith("docs/") for r in T)
            readme = sum(r["path"] == "README.md" for r in T)
            print(f"{into + ('<-' + frm if frm else '') + ' ' + hset:16}{e:11}{len(T):>3} {k[0]:>9}{k[1]:>11}{k[2]:>11}{k[3]:>6}"
                  f"  {odd}" + (f"  README {readme}" if frm == "n" else ""))
    print()
    tests = (("which, sufficient", "e", "g", lambda r: r["cls"] == "contract"),
             ("which, necessary", "g", "e", lambda r: r["cls"] != "contract"),
             ("whether to check", "a", "g", lambda r: r["cls"] in ("contract", "read")),
             ("check, no 'read' in notice", "a", "f", lambda r: r["cls"] in ("contract", "read")))
    for name, into, frm, hit in tests:
        T = [s for s in srcs if (into, frm, "top10", s) in by and (into, frm, "rand10", s) in by]
        x, y = ([hit(by[into, frm, h, s]) for s in T] for h in ("top10", "rand10"))
        b, c, p = mcnemar(x, y)
        per = ", ".join(f"{e} {sum(i for i, s in zip(x, T) if env[s] == e)}/{sum(env[s] == e for s in T)}" for e in ("billing", "retention"))
        print(f"{name}: top10 {sum(x)}/{len(T)} ({per}) vs rand10 {sum(y)}/{len(T)}; only top10 {b}, only rand10 {c}, p={p:.2g}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "test", "report"])
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--extra", action="store_true")
    ap.add_argument("--words", action="store_true")
    a = ap.parse_args()
    {"check": cmd_check, "test": cmd_test, "report": cmd_report}[a.cmd](a)
