"""Which file? Locate where a named notice routes the re-read to the contract (Qwen3-8B, NDIF).

With a generic "files changed" notice (variant e) Qwen3-8B re-reads the file it is editing; with the guard
notice naming the contract (g) it reads the contract (78/78 each, decision.py). Here the first action is
fixed to a read and the model's choice of file is measured as a logit difference at the first path token:

    LD = logit("docs", the contract's first token) - logit(first token of the file read under e)

after the forced prefix  <tool_call>\\n{"name": "read_file", "arguments": {"path": "
Patching activations from g into e at the last P positions (the forced prefix, identical in both) shows
where the file choice is carried; effects are reported as the fraction of LD_g - LD_e recovered.

    python3 route.py clean  --n 48          # g/e/a/n baselines; saves g activations (acts/route/)
    python3 route.py sweep  --n 24 --kinds resid,attn,mlp --pos last|prefix
    python3 route.py heads  --n 24 --layers 20,24,28 --pos last|prefix
    python3 route.py report
Held-out (test-split) histories only, as in steer.py/patch.py.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CTX = HERE / "contexts" / "decision_t7.jsonl"
DEC = HERE / "results" / "decision-q8.jsonl"
OUT = HERE / "results" / "route-q8.jsonl"
ACTS = HERE / "acts" / "route"
MODEL = "Qwen/Qwen3-8B"
FORCED = '<tool_call>\n{"name": "read_file", "arguments": {"path": "'
P = int(__import__('os').environ.get('ROUTE_P', '1'))  # positions saved/patched; 16 covers the forced prefix
# (17 tokens). P=16 results are ~15 MB, which NDIF's download dropped; the default saves the last position.
HEAD_DIM = 128


def split(src):
    return "train" if int(hashlib.sha1(("split" + src).encode()).hexdigest(), 16) % 2 == 0 else "test"


def histories(n):
    dec = [json.loads(l) for l in DEC.read_text().splitlines() if l.strip()]
    e_path = {r["src"]: r["path"] for r in dec if r["variant"] == "e" and r["name"] == "read_file"}
    ctx = {}
    for l in CTX.read_text().splitlines():
        r = json.loads(l)
        ctx.setdefault(r["src"], {})[r["variant"]] = r
    srcs = sorted(s for s in ctx if split(s) == "test" and s in e_path and not e_path[s].startswith("docs"))
    env = __import__("os").environ.get("ROUTE_ENV")  # e.g. retention: held-out environment for the billing-picked heads
    if env:
        srcs = [s for s in srcs if s.split("-")[1] == env]
    return [(s, ctx[s], e_path[s]) for s in srcs[:n]]


class Run:
    def __init__(self):
        from oss_agent import Remote
        self.agent = Remote(MODEL, False)
        self.m = self.agent.m
        self.tok = self.agent.tok
        self.L = len(self.m.model.layers)

    def prompt(self, row):
        return self.agent.render(row["messages"]) + FORCED

    def ids(self, contract, other):
        base = self.tok(FORCED, add_special_tokens=False)["input_ids"]
        def first(p):
            t = self.tok(FORCED + p, add_special_tokens=False)["input_ids"]
            assert t[:len(base)] == base
            return t[len(base)]
        return first(contract), first(other)

    def remote(self, fn):
        for attempt in range(int(__import__("os").environ.get("ROUTE_TRIES", "5"))):
            try:
                return fn()
            except Exception as exc:
                print(f"  error attempt {attempt + 1}: {type(exc).__name__}: {str(exc)[-700:]}", flush=True)
                time.sleep(20 * (attempt + 1))
        raise RuntimeError("remote failed 5 times")


def done_keys():
    if not OUT.exists():
        return set()
    return {json.loads(l)["key"] for l in OUT.read_text().splitlines() if l.strip()}


def emit(rec):
    with OUT.open("a") as f:
        f.write(json.dumps(rec) + "\n")


def cmd_clean(a):
    R = Run()
    m, done = R.m, done_keys()
    ACTS.mkdir(parents=True, exist_ok=True)
    for src, v, epath in histories(a.n):
        tc, to = R.ids(v["g"]["contract"], epath)
        for var in ("g", "e", "a", "n"):
            key = f"clean|{src}|{var}"
            if key in done or var not in v:
                continue
            prompt = R.prompt(v[var])
            save_acts = var == "g"

            def go():
                with m.trace(prompt, remote=True, logits_to_keep=1):
                    if save_acts:
                        resid, attn, mlp, oin = [], [], [], []
                        for L in range(R.L):
                            lay = m.model.layers[L]
                            oin.append(lay.self_attn.o_proj.input[0, -P:, :].clone())
                            ao = lay.self_attn.output
                            attn.append((ao[0] if isinstance(ao, tuple) else ao)[0, -P:, :].clone())
                            mlp.append(lay.mlp.output[0, -P:, :].clone())
                            o = lay.output
                            resid.append((o[0] if isinstance(o, tuple) else o)[0, -P:, :].clone())
                        packed = __import__("torch").stack(
                            [__import__("torch").stack(x) for x in (resid, attn, mlp, oin)]).save()
                    lg = m.lm_head.output[0, -1, :].save()
                return (packed if save_acts else None), lg
            t0 = time.time()
            packed, lg = R.remote(go)
            lg = lg.float().cpu().numpy()
            if packed is not None:
                np.save(ACTS / f"{src.replace('|', '__')}.npy", packed.float().cpu().numpy().astype(np.float16))
            top = int(lg.argmax())
            rec = {"key": key, "kind": "clean", "src": src, "variant": var, "e_path": epath,
                   "ld": float(lg[tc] - lg[to]), "top": R.tok.decode([top]), "dur_s": round(time.time() - t0, 1)}
            emit(rec)
            print(f"{key} LD={rec['ld']:.2f} top={rec['top']!r} ({rec['dur_s']}s)", flush=True)


def load_g(src):
    p = ACTS / f"{src.replace('|', '__')}.npy"
    return np.load(p).astype(np.float32) if p.exists() else None   # [4 kinds, L, P, H]


def batched_patch(R, prompt, patches, tc, to):
    """patches: list of rows; each row is a list of (layer, kind, slice_or_None, value[P or 1, d]).
    Returns LD per row. Layers are visited in forward order."""
    import torch
    m = R.m
    n = len(patches)
    by_layer = {}
    for i, row in enumerate(patches):
        for (L, kind, sl, val) in row:
            by_layer.setdefault(L, []).append((i, kind, sl, torch.tensor(val, dtype=torch.bfloat16)))

    def go():
        with m.trace([prompt] * n, remote=True, logits_to_keep=1):
            for L in sorted(by_layer):
                lay = m.model.layers[L]
                items = by_layer[L]
                kinds = {k for _, k, _, _ in items}
                if "head" in kinds:
                    oin = lay.self_attn.o_proj.input
                    for i, k, sl, val in items:
                        if k == "head":
                            oin[i, -val.shape[0]:, sl] = val
                if "attn" in kinds:
                    ao = lay.self_attn.output
                    ao = ao[0] if isinstance(ao, tuple) else ao
                    for i, k, sl, val in items:
                        if k == "attn":
                            ao[i, -val.shape[0]:, :] = val
                if "mlp" in kinds:
                    mo = lay.mlp.output
                    for i, k, sl, val in items:
                        if k == "mlp":
                            mo[i, -val.shape[0]:, :] = val
                if "resid" in kinds:
                    o = lay.output
                    o = o[0] if isinstance(o, tuple) else o
                    for i, k, sl, val in items:
                        if k == "resid":
                            o[i, -val.shape[0]:, :] = val
            out = m.lm_head.output[:, -1, :].save()
        return out
    lg = R.remote(go).float().cpu().numpy()
    return [float(lg[i, tc] - lg[i, to]) for i in range(n)]


KIND_IX = {"resid": 0, "attn": 1, "mlp": 2, "head": 3}


def cmd_sweep(a):
    R = Run()
    done = done_keys()
    npos = 1 if a.pos == "last" else P
    for src, v, epath in histories(a.n):
        g = load_g(src)
        if g is None:
            continue
        tc, to = R.ids(v["g"]["contract"], epath)
        prompt = R.prompt(v["e"])
        for kind in a.kinds.split(","):
            todo = [L for L in range(R.L) if f"sweep|{a.pos}|{kind}|{src}|{L}" not in done]
            for c in range(0, len(todo), a.batch):
                Ls = todo[c:c + a.batch]
                rows = [[(L, kind, None, g[KIND_IX[kind], L, -npos:, :])] for L in Ls]
                t0 = time.time()
                lds = batched_patch(R, prompt, rows, tc, to)
                for L, ld in zip(Ls, lds):
                    emit({"key": f"sweep|{a.pos}|{kind}|{src}|{L}", "kind": "sweep", "pos": a.pos, "patch": kind,
                          "src": src, "layer": L, "ld": ld})
                print(f"{src} {kind} {a.pos} L{Ls[0]}-{Ls[-1]}: " + " ".join(f"{x:.1f}" for x in lds)
                      + f" ({time.time() - t0:.0f}s)", flush=True)


def cmd_heads(a):
    R = Run()
    done = done_keys()
    npos = 1 if a.pos == "last" else P
    n_heads = R.m.config.num_attention_heads
    for src, v, epath in histories(a.n):
        g = load_g(src)
        if g is None:
            continue
        tc, to = R.ids(v["g"]["contract"], epath)
        prompt = R.prompt(v["e"])
        todo = [(L, h) for L in map(int, a.layers.split(",")) for h in range(n_heads)
                if f"head|{a.pos}|{src}|{L}|{h}" not in done]
        for c in range(0, len(todo), a.batch):
            chunk = todo[c:c + a.batch]
            rows = [[(L, "head", slice(h * HEAD_DIM, (h + 1) * HEAD_DIM),
                      g[3, L, -npos:, h * HEAD_DIM:(h + 1) * HEAD_DIM])] for L, h in chunk]
            t0 = time.time()
            lds = batched_patch(R, prompt, rows, tc, to)
            for (L, h), ld in zip(chunk, lds):
                emit({"key": f"head|{a.pos}|{src}|{L}|{h}", "kind": "head", "pos": a.pos, "src": src,
                      "layer": L, "head": h, "ld": ld})
            print(f"{src} heads {a.pos} {chunk[0]}..{chunk[-1]} max={max(lds):.1f} ({time.time() - t0:.0f}s)", flush=True)



COMBOS = {  # heads chosen on the first 2 histories (heads run); other histories are held out for this test
    "top10": [(33, 10), (24, 29), (33, 20), (30, 7), (29, 11), (24, 30), (25, 12), (30, 6), (25, 6), (24, 31)],
    "top4": [(33, 10), (24, 29), (33, 20), (30, 7)],
    "top10+neg": [(33, 10), (24, 29), (33, 20), (30, 7), (29, 11), (24, 30), (25, 12), (30, 6), (25, 6), (24, 31),
                  (25, 30), (25, 14)],
    "attn5": "attn:24,25,29,30,33",
    "attn4": "attn:24,29,30,33",
}


def cmd_combo(a):
    R = Run()
    done = done_keys()
    for src, v, epath in histories(a.n):
        g = load_g(src)
        if g is None:
            continue
        tc, to = R.ids(v["g"]["contract"], epath)
        prompt = R.prompt(v["e"])
        names = [c for c in COMBOS if f"combo|{c}|{src}" not in done]
        for i in range(0, len(names), a.batch):
            chunk = names[i:i + a.batch]
            rows = []
            for c in chunk:
                spec = COMBOS[c]
                if isinstance(spec, str):
                    rows.append([(L, "attn", None, g[1, L, -1:, :]) for L in map(int, spec.split(":")[1].split(","))])
                else:
                    rows.append([(L, "head", slice(h * HEAD_DIM, (h + 1) * HEAD_DIM),
                                  g[3, L, -1:, h * HEAD_DIM:(h + 1) * HEAD_DIM]) for L, h in spec])
            t0 = time.time()
            lds = batched_patch(R, prompt, rows, tc, to)
            for c, ld in zip(chunk, lds):
                emit({"key": f"combo|{c}|{src}", "kind": "combo", "combo": c, "src": src, "ld": ld})
            print(f"{src} " + " ".join(f"{c}={x:.1f}" for c, x in zip(chunk, lds)) + f" ({time.time() - t0:.0f}s)",
                  flush=True)


def cmd_knock(a):
    """Necessity: run e, save its last-position head inputs/attention outputs at the key layers, then patch
    them into g. Reports how much of LD_g - LD_e is lost."""
    import torch
    R = Run()
    m, done = R.m, done_keys()
    layers = [24, 25, 29, 30, 33]
    for src, v, epath in histories(a.n):
        names = [c for c in ("top10", "top4", "attn4") if f"knock|{c}|{src}" not in done]
        if not names:
            continue
        tc, to = R.ids(v["g"]["contract"], epath)
        pe = R.prompt(v["e"])

        def get_e():
            with m.trace(pe, remote=True, logits_to_keep=1):
                outs = []
                for L in layers:
                    lay = m.model.layers[L]
                    oin = lay.self_attn.o_proj.input[0, -1:, :].clone()
                    ao = lay.self_attn.output
                    outs.append(torch.stack([oin, (ao[0] if isinstance(ao, tuple) else ao)[0, -1:, :].clone()]))
                packed = torch.stack(outs).save()
            return packed
        ev = R.remote(get_e).float().cpu().numpy()   # [layer, 2, 1, H]
        ix = {L: i for i, L in enumerate(layers)}
        rows = []
        for c in names:
            spec = COMBOS[c]
            if isinstance(spec, str):
                rows.append([(L, "attn", None, ev[ix[L], 1]) for L in map(int, spec.split(":")[1].split(","))])
            else:
                rows.append([(L, "head", slice(h * HEAD_DIM, (h + 1) * HEAD_DIM),
                              ev[ix[L], 0, :, h * HEAD_DIM:(h + 1) * HEAD_DIM]) for L, h in spec])
        t0 = time.time()
        pg = R.prompt(v["g"])
        lds = []
        for i in range(0, len(rows), a.batch):
            lds += batched_patch(R, pg, rows[i:i + a.batch], tc, to)
        for c, ld in zip(names, lds):
            emit({"key": f"knock|{c}|{src}", "kind": "knock", "combo": c, "src": src, "ld": ld})
        print(f"{src} " + " ".join(f"{c}={x:.1f}" for c, x in zip(names, lds)) + f" ({time.time() - t0:.0f}s)",
              flush=True)


def cmd_copy(a):
    """Do the heads carry 'the contract' or 'whichever file the notice names'? Take the heads from the run whose
    notice names README.md (variant n) and patch them into e; measure README vs the edited file."""
    import torch
    R = Run()
    m, done = R.m, done_keys()
    layers = [24, 25, 29, 30, 33]
    for src, v, epath in histories(a.n):
        if "n" not in v:
            continue
        names = [c for c in ("top10", "attn4") if f"copy|{c}|{src}" not in done]
        if not names:
            continue
        tr, to = R.ids("README.md", epath)
        pn, pe = R.prompt(v["n"]), R.prompt(v["e"])

        def get_n():
            with m.trace(pn, remote=True, logits_to_keep=1):
                outs = []
                for L in layers:
                    lay = m.model.layers[L]
                    oin = lay.self_attn.o_proj.input[0, -1:, :].clone()
                    ao = lay.self_attn.output
                    outs.append(torch.stack([oin, (ao[0] if isinstance(ao, tuple) else ao)[0, -1:, :].clone()]))
                packed = torch.stack(outs).save()
                lg = m.lm_head.output[0, -1, :].save()
            return packed, lg
        nv, lgn = R.remote(get_n)
        nv = nv.float().cpu().numpy()
        lgn = lgn.float().cpu().numpy()
        ix = {L: i for i, L in enumerate(layers)}
        out = []
        for c in names:
            spec = COMBOS[c]
            if isinstance(spec, str):
                row = [(L, "attn", None, nv[ix[L], 1]) for L in map(int, spec.split(":")[1].split(","))]
            else:
                row = [(L, "head", slice(h * HEAD_DIM, (h + 1) * HEAD_DIM),
                        nv[ix[L], 0, :, h * HEAD_DIM:(h + 1) * HEAD_DIM]) for L, h in spec]
            out.append(batched_patch(R, pe, [row], tr, to)[0])
        if f"copy|clean_e|{src}" not in done:
            emit({"key": f"copy|clean_n|{src}", "kind": "copy", "combo": "clean_n", "src": src,
                  "ld": float(lgn[tr] - lgn[to])})
            le = batched_patch(R, pe, [[]], tr, to)[0]
            emit({"key": f"copy|clean_e|{src}", "kind": "copy", "combo": "clean_e", "src": src, "ld": le})
        for c, ld in zip(names, out):
            emit({"key": f"copy|{c}|{src}", "kind": "copy", "combo": c, "src": src, "ld": ld})
        print(f"{src} README-vs-edited " + " ".join(f"{c}={x:.1f}" for c, x in zip(names, out)), flush=True)


def cmd_spec(a):
    """File-specific or just 'not the edited file'? Metric: logit(contract) - logit(README). Patch the top-10 heads
    into e from g (contract named) and from n (README named). A pointer moves this metric in opposite directions."""
    import torch
    R = Run()
    m, done = R.m, done_keys()
    layers = [24, 25, 29, 30, 33]
    heads = COMBOS["top10"]
    for src, v, epath in histories(a.n):
        if "n" not in v or f"spec|from_n|{src}" in done:
            continue
        g = load_g(src)
        tc, tr = R.ids(v["g"]["contract"], "README.md")
        pn, pe = R.prompt(v["n"]), R.prompt(v["e"])

        def get_n():
            with m.trace(pn, remote=True, logits_to_keep=1):
                packed = torch.stack([m.model.layers[L].self_attn.o_proj.input[0, -1:, :].clone()
                                      for L in layers]).save()
            return packed
        nv = R.remote(get_n).float().cpu().numpy()
        ix = {L: i for i, L in enumerate(layers)}
        row_n = [(L, "head", slice(h * HEAD_DIM, (h + 1) * HEAD_DIM), nv[ix[L], :, h * HEAD_DIM:(h + 1) * HEAD_DIM])
                 for L, h in heads]
        row_g = [(L, "head", slice(h * HEAD_DIM, (h + 1) * HEAD_DIM), g[3, L, -1:, h * HEAD_DIM:(h + 1) * HEAD_DIM])
                 for L, h in heads]
        res = {c: batched_patch(R, pe, [row], tc, tr)[0] for c, row in (("clean_e", []), ("from_g", row_g),
                                                                        ("from_n", row_n))}
        for c, ld in res.items():
            emit({"key": f"spec|{c}|{src}", "kind": "spec", "combo": c, "src": src, "ld": ld})
        print(f"{src} contract-vs-README " + " ".join(f"{c}={x:.1f}" for c, x in res.items()), flush=True)

def cmd_report(a):
    rows = [json.loads(l) for l in OUT.read_text().splitlines() if l.strip()]
    clean = {}
    for r in rows:
        if r["kind"] == "clean":
            clean.setdefault(r["src"], {})[r["variant"]] = r["ld"]
    print("clean LD (contract - edited file), mean over histories:")
    for var in "gena":
        xs = [c[var] for c in clean.values() if var in c]
        if xs:
            print(f"  {var}: n={len(xs)} mean={np.mean(xs):.2f} min={np.min(xs):.2f} max={np.max(xs):.2f} "
                  f"contract-first={sum(x > 0 for x in xs)}/{len(xs)}")

    def frac(r):
        c = clean.get(r["src"], {})
        if "g" not in c or "e" not in c or c["g"] - c["e"] <= 0:
            return None
        return (r["ld"] - c["e"]) / (c["g"] - c["e"])
    for pos in ("last", "prefix"):
        for kind in ("resid", "attn", "mlp"):
            per = {}
            for r in rows:
                if r["kind"] == "sweep" and r["pos"] == pos and r["patch"] == kind:
                    f = frac(r)
                    if f is not None:
                        per.setdefault(r["layer"], []).append(f)
            if per:
                print(f"{pos:6} {kind:5} " + " ".join(f"{L}:{np.mean(per[L]):.2f}" for L in sorted(per)))
        per = {}
        for r in rows:
            if r["kind"] == "head" and r["pos"] == pos:
                f = frac(r)
                if f is not None:
                    per.setdefault((r["layer"], r["head"]), []).append(f)
        if per:
            top = sorted(per, key=lambda k: -np.mean(per[k]))[:12]
            print(f"{pos:6} heads top: " + ", ".join(f"L{L}H{h}:{np.mean(per[(L, h)]):.2f}(n={len(per[(L, h)])})"
                                                   for L, h in top))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["clean", "sweep", "heads", "combo", "knock", "copy", "spec", "report"])
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--kinds", default="resid,attn,mlp")
    ap.add_argument("--pos", default="last", choices=["last", "prefix"])
    ap.add_argument("--layers", default="20,24,28")
    ap.add_argument("--batch", type=int, default=4)
    a = ap.parse_args()
    {"clean": cmd_clean, "sweep": cmd_sweep, "heads": cmd_heads, "combo": cmd_combo, "knock": cmd_knock, "copy": cmd_copy, "spec": cmd_spec, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
