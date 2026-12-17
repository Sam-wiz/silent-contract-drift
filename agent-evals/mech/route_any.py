"""Pointer-head test on any Qwen3-style model (NDIF). Protocol: ROUTE32_PROTOCOL.md. Method as in route.py.

    ./run_route.sh route_any.py select        # gate, layer sweep, head search on 2 histories; writes the selection
    ./run_route.sh route_any.py test          # held-out sufficiency, necessity and pointer tests
    python3 route_any.py report
Resumable: finished keys in results/route-<tag>.jsonl are skipped.
"""
import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
MODEL = os.environ.get("ROUTE_MODEL", "Qwen/Qwen3-32B")
TAG = os.environ.get("ROUTE_TAG", "q32")
OUT = HERE / "results" / f"route-{TAG}.jsonl"
SEL = HERE / "results" / f"route-{TAG}-selection.json"
ACTS = HERE / "acts" / f"route-{TAG}"
FORCED = '<tool_call>\n{"name": "read_file", "arguments": {"path": "'
N_SELECT, MIN_EFFECT, MAX_LAYERS = 2, 0.05, 8


def output_rows(toks):
    """float32 rows of lm_head.weight for `toks`, read by byte range from the Hub (NDIF returns zeros for the
    weight itself). Cached in acts/, which is not in git."""
    import struct
    import urllib.request
    base = f"https://huggingface.co/{MODEL}/resolve/main/"

    def get(name, lo=None, hi=None):
        q = urllib.request.Request(base + name, headers={} if lo is None else {"Range": f"bytes={lo}-{hi}"})
        with urllib.request.urlopen(q, timeout=60) as f:
            assert lo is None or f.status == 206
            return f.read()
    cache = ACTS / "output_rows.npz"
    have = dict(np.load(cache)) if cache.exists() else {}
    need = [t for t in toks if str(t) not in have]
    if need:
        shard = json.loads(get("model.safetensors.index.json"))["weight_map"]["lm_head.weight"]
        n = struct.unpack("<Q", get(shard, 0, 7))[0]
        info = json.loads(get(shard, 8, 7 + n))["lm_head.weight"]
        assert info["dtype"] == "BF16"
        d, off = info["shape"][1], 8 + n + info["data_offsets"][0]
        for t in need:
            raw = np.frombuffer(get(shard, off + 2 * d * t, off + 2 * d * (t + 1) - 1), dtype="<u2")
            have[str(t)] = (raw.astype(np.uint32) << 16).view(np.float32)
        ACTS.mkdir(parents=True, exist_ok=True)
        np.savez(cache, **have)
    return np.stack([have[str(t)] for t in toks])


def load_rows():
    """One row per key (first wins), so an overlapping run cannot weight a history twice."""
    rows = {}
    for l in OUT.read_text().splitlines() if OUT.exists() else []:
        if l.strip():
            r = json.loads(l)
            rows.setdefault(r["key"], r)
    return list(rows.values())


def emit(rec):
    with OUT.open("a") as f:
        f.write(json.dumps(rec) + "\n")


def histories():
    """The 29 histories of the 8B study (its clean rows), in the same order: billing first, then retention."""
    ep = {}
    for l in (HERE / "results" / "route-q8.jsonl").read_text().splitlines():
        r = json.loads(l)
        if r["kind"] == "clean":
            ep[r["src"]] = r["e_path"]
    ctx = {}
    for l in (HERE / "contexts" / "decision_t7.jsonl").read_text().splitlines():
        r = json.loads(l)
        if r["src"] in ep:
            ctx.setdefault(r["src"], {})[r["variant"]] = r
    return [(s, ctx[s], ep[s]) for s in sorted(ep)]


class Run:
    def __init__(self):
        from oss_agent import Remote
        self.agent = Remote(MODEL, False)
        self.m, self.tok = self.agent.m, self.agent.tok
        c = self.m.config
        self.L, self.H = c.num_hidden_layers, c.num_attention_heads
        self.hd = getattr(c, "head_dim", None) or c.hidden_size // self.H
        self.d = c.hidden_size
        self.base = self.tok(FORCED, add_special_tokens=False)["input_ids"]

    def prompt(self, row):
        return self.agent.render(row["messages"]) + FORCED

    def first(self, p):
        t = self.tok(FORCED + p, add_special_tokens=False)["input_ids"]
        assert t[:len(self.base)] == self.base
        return t[len(self.base)]

    def remote(self, fn, tries=8):
        n = 0
        while n < tries:
            try:
                return fn()
            except Exception as exc:
                msg = str(exc)
                limited = "Runtime limit" in msg
                print(f"  {'rate limit' if limited else 'error'}: {type(exc).__name__}: {msg[-300:]}", flush=True)
                if limited:            # shared allowance: wait, do not count as a failure
                    time.sleep(300)
                else:
                    n += 1
                    time.sleep(20 * n)
        raise RuntimeError(f"remote failed {tries} times")

    def clean(self, src, v, epath, done):
        """Logits for g/e/a/n; last-position attention outputs, head inputs and residuals for g, e and n."""
        import torch
        m = self.m
        tc, to, tr = self.first(v["g"]["contract"]), self.first(epath), self.first("README.md")
        for var in ("g", "e", "n", "a"):
            key = f"clean|{src}|{var}"
            if key in done or var not in v:
                continue
            prompt = self.prompt(v[var])
            keep = var != "a"

            def go():
                with m.trace(prompt, remote=True, logits_to_keep=1):
                    if keep:
                        rows = []
                        for L in range(self.L):
                            lay = m.model.layers[L]
                            oin = lay.self_attn.o_proj.input[0, -1, :].clone().cpu()
                            ao = lay.self_attn.output
                            at = (ao[0] if isinstance(ao, tuple) else ao)[0, -1, :].clone().cpu()
                            o = lay.output
                            rs = (o[0] if isinstance(o, tuple) else o)[0, -1, :].clone().cpu()
                            rows.append(torch.cat([rs, at, oin]))
                        packed = torch.stack(rows).save()
                    fh = m.lm_head.input[0, -1, :].save()
                    lg = m.lm_head.output[0, -1, :].save()
                return (packed if keep else None), lg, fh
            t0 = time.time()
            packed, lg, fh = self.remote(go)
            c, o, r = (output_rows([tc, to, tr]) @ fh.float().cpu().numpy()).tolist()
            gap = max(abs(x - float(lg[t])) for x, t in zip((c, o, r), (tc, to, tr)))
            assert gap < 0.5, f"local logits differ from the model's by {gap}"
            if packed is not None:
                ACTS.mkdir(parents=True, exist_ok=True)
                np.save(self.act_path(src, var), packed.float().cpu().numpy())
            rec = {"key": key, "kind": "clean", "src": src, "variant": var, "e_path": epath,
                   "ld": round(c - o, 4), "ld_readme": round(c - r, 4),
                   "top": self.tok.decode([int(lg.argmax())]), "bf16_gap": round(gap, 3), "dur_s": round(time.time() - t0, 1)}
            emit(rec)
            print(f"{key} LD={rec['ld']:.2f} top={rec['top']!r} ({rec['dur_s']}s)", flush=True)

    def act_path(self, src, var):
        return ACTS / f"{src.replace('|', '__')}__{var}.npy"

    def acts(self, src, var):
        x = np.load(self.act_path(src, var))
        d = self.d
        return {"resid": x[:, :d], "attn": x[:, d:2 * d], "head": x[:, 2 * d:]}

    def row(self, spec, acts):
        """spec: list of (layer, kind, head or None) -> patches with values from acts."""
        out = []
        for L, kind, h in spec:
            if kind == "head":
                out.append((L, kind, slice(h * self.hd, (h + 1) * self.hd), acts["head"][L, h * self.hd:(h + 1) * self.hd]))
            else:
                out.append((L, kind, None, acts[kind][L]))
        return out

    def patch(self, prompt, rows, toks):
        """Last-position float32 logits of `toks` for each row of patches, rows x len(toks), in ONE forward.
        All patches are at the last token, so that token is repeated once per row: every copy has the original
        position id and attends to the shared history and itself only. Checked against separate runs by `check`."""
        import torch
        m, n = self.m, len(rows)
        ids = self.tok(prompt, return_tensors="pt", add_special_tokens=False)["input_ids"]
        N = ids.shape[1]
        ids = torch.cat([ids, ids[:, -1:].repeat(1, n - 1)], 1)
        T = ids.shape[1]
        pos = torch.cat([torch.arange(N), torch.full((n - 1,), N - 1)])[None]
        by = {}
        for i, r in enumerate(rows):
            for L, kind, sl, val in r:
                by.setdefault(L, []).append((N - 1 + i, kind, sl, torch.tensor(val, dtype=torch.bfloat16)))
        nl = self.L

        def go():
            with m.trace(ids, position_ids=pos, remote=True, logits_to_keep=n):
                mask = torch.ones(T, T, dtype=torch.bool).tril()
                mask[N - 1:, N - 1:] = torch.eye(n, dtype=torch.bool)
                mask = mask[None, None]
                for L in range(nl):
                    lay = m.model.layers[L]
                    args, kw = lay.self_attn.inputs
                    kw = dict(kw)
                    kw["attention_mask"] = mask.to(kw["hidden_states"].device)
                    lay.self_attn.inputs = (args, kw)
                    here = by.get(L, [])
                    kinds = {k for _, k, _, _ in here}
                    if "head" in kinds:
                        oin = lay.self_attn.o_proj.input
                        for p, k, sl, val in here:
                            if k == "head":
                                oin[0, p, sl] = val.to(oin.device)
                    if "attn" in kinds:
                        ao = lay.self_attn.output
                        ao = ao[0] if isinstance(ao, tuple) else ao
                        for p, k, sl, val in here:
                            if k == "attn":
                                ao[0, p, :] = val.to(ao.device)
                    if "resid" in kinds:
                        o = lay.output
                        o = o[0] if isinstance(o, tuple) else o
                        for p, k, sl, val in here:
                            if k == "resid":
                                o[0, p, :] = val.to(o.device)
                out = m.lm_head.input[0].save()
            return out
        return self.remote(go).float().cpu().numpy() @ output_rows(toks).T


def clean_ld():
    c = {}
    for r in load_rows():
        if r["kind"] == "clean":
            c.setdefault(r["src"], {})[r["variant"]] = r
    return c


def means(kind, key_of):
    c, per = clean_ld(), {}
    for r in load_rows():
        if r["kind"] == kind:
            g, e = c[r["src"]]["g"]["ld"], c[r["src"]]["e"]["ld"]
            per.setdefault(key_of(r), []).append((r["ld"] - e) / (g - e))
    return {k: float(np.mean(x)) for k, x in per.items()}


def sweep(R, src, v, epath, jobs, kind, a):
    """jobs: list of (key suffix, fields, spec); patches g -> e, one spec per row."""
    done = {r["key"] for r in load_rows()}
    jobs = [j for j in jobs if f"{kind}|{src}|{j[0]}" not in done]
    tc, to = R.first(v["g"]["contract"]), R.first(epath)
    g, prompt = R.acts(src, "g"), R.prompt(v["e"])
    for i in range(0, len(jobs), a.batch):
        ch, t0 = jobs[i:i + a.batch], time.time()
        lg = R.patch(prompt, [R.row(j[2], g) for j in ch], [tc, to])
        for j, x in zip(ch, lg):
            emit({"key": f"{kind}|{src}|{j[0]}", "kind": kind, "src": src, **j[1], "ld": round(float(x[0] - x[1]), 4)})
        print(f"{src} {kind} {ch[0][0]}..{ch[-1][0]} " + " ".join(f"{x[0] - x[1]:.1f}" for x in lg)
              + f" ({time.time() - t0:.0f}s)", flush=True)


def cmd_select(a):
    if SEL.exists():
        print("selection already frozen:", SEL.name)
        return
    R = Run()
    hs = histories()[:N_SELECT]
    for src, v, ep in hs:
        R.clean(src, v, ep, {r["key"] for r in load_rows()})
    c = clean_ld()
    for src, _, _ in hs:
        if not c[src]["g"]["ld"] > 0 > c[src]["e"]["ld"]:
            sys.exit(f"GATE FAILED on {src}: g={c[src]['g']['ld']:.2f} e={c[src]['e']['ld']:.2f}")
    for src, v, ep in hs:
        sweep(R, src, v, ep, [(f"{L}", {"layer": L}, [(L, "attn", None)]) for L in range(R.L)], "attn", a)
        sweep(R, src, v, ep, [(f"{L}", {"layer": L}, [(L, "resid", None)]) for L in range(3, R.L, 4)], "resid", a)
    eff = means("attn", lambda r: r["layer"])
    layers = sorted(sorted((L for L in eff if abs(eff[L]) >= MIN_EFFECT), key=lambda L: -abs(eff[L]))[:MAX_LAYERS])
    print("layers kept:", {L: round(eff[L], 3) for L in layers}, flush=True)
    if not layers:
        sys.exit("no layer reaches the minimum effect")
    for src, v, ep in hs:
        sweep(R, src, v, ep, [(f"{L}.{h}", {"layer": L, "head": h}, [(L, "head", h)]) for L in layers
                              for h in range(R.H)], "head", a)
    he = means("head", lambda r: (r["layer"], r["head"]))
    rank = sorted((k for k in he if k[0] in layers), key=lambda k: -he[k])
    rest = sorted(k for k in rank if k not in rank[:20])
    sel = {"model": MODEL, "select_on": [h[0] for h in hs], "layers": {str(L): eff[L] for L in layers},
           "top10": rank[:10], "top20": rank[:20], "rand10": sorted(random.Random(0).sample(rest, 10)),
           "attn": [L for L in layers if eff[L] > 0], "head_effect_top20": [he[k] for k in rank[:20]],
           "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    SEL.write_text(json.dumps(sel, indent=1) + "\n")
    print(json.dumps(sel), flush=True)


def cmd_test(a):
    sel = json.loads(SEL.read_text())
    sets = {k: [(L, "head", h) for L, h in sel[k]] for k in ("top10", "top20", "rand10")}
    sets["attn"] = [(L, "attn", None) for L in sel["attn"]]
    R = Run()
    for src, v, ep in histories()[N_SELECT:]:
        R.clean(src, v, ep, {r["key"] for r in load_rows()})
        done = {r["key"] for r in load_rows()}
        tc, to, tr = R.first(v["g"]["contract"]), R.first(ep), R.first("README.md")
        jobs = [("combo", s, "e", "g", s) for s in sets] + [("knock", s, "g", "e", s) for s in sets]
        if "n" in v:
            jobs.append(("spec", "from_n", "e", "n", "top10"))
        for into in ("e", "g"):
            todo = [j for j in jobs if j[2] == into and f"{j[0]}|{j[1]}|{src}" not in done]
            for i in range(0, len(todo), a.batch):
                ch, t0 = todo[i:i + a.batch], time.time()
                lg = R.patch(R.prompt(v[into]), [R.row(sets[j[4]], R.acts(src, j[3])) for j in ch], [tc, to, tr])
                for j, x in zip(ch, lg):
                    emit({"key": f"{j[0]}|{j[1]}|{src}", "kind": j[0], "combo": j[1], "src": src,
                          "ld": round(float(x[0] - x[1]), 4), "ld_readme": round(float(x[0] - x[2]), 4)})
                print(f"{src} " + " ".join(f"{j[0]}:{j[1]}={x[0] - x[1]:.1f}" for j, x in zip(ch, lg))
                      + f" ({time.time() - t0:.0f}s)", flush=True)


def cmd_check(a):
    """Packed copies vs one patch per forward: same histories, same patches."""
    R = Run()
    src, v, ep = histories()[0]
    tc, to = R.first(v["g"]["contract"]), R.first(ep)
    g, pe = R.acts(src, "g"), R.prompt(v["e"])
    specs = [[], [(40, "resid", None)], [(63, "resid", None)], [(44, "attn", None)], [(50, "attn", None)], [(50, "head", 3)]]
    rows = [R.row(s, g) for s in specs]
    rows[0:0] = [[]]
    packed = [float(x[0] - x[1]) for x in R.patch(pe, rows + [[]] * (a.batch - len(rows)), [tc, to])]
    single = [float(x[0] - x[1]) for x in (R.patch(pe, [r], [tc, to])[0] for r in rows)]
    for s, p, q in zip(["none", "none"] + [str(s[0][:1] + s[0][1:]) for s in specs[1:]], packed, single):
        print(f"CHECK {s}: packed {p:.3f} single {q:.3f}", flush=True)
    print("CHECK unpatched copies:", sorted(set(packed[len(rows):])), "clean run:", clean_ld()[src]["e"]["ld"], flush=True)


def cmd_which(a):
    """Which tenth head did the held-out runs use? Re-runs the same packed job with each candidate."""
    sel = json.loads(SEL.read_text())
    nine = [tuple(x) for x in sel["top10"][:9]]
    R, by = Run(), {r["key"]: r for r in load_rows()}
    hs = histories()
    for src, v, ep in (hs[2], hs[9], hs[20]):
        tc, to = R.first(v["g"]["contract"]), R.first(ep)
        g = R.acts(src, "g")
        rows = [R.row([(L, "head", h) for L, h in nine + [x]], g) for x in ((58, 60), (54, 62))]
        lg = R.patch(R.prompt(v["e"]), rows, [tc, to])
        print(f"WHICH {src}: stored {by[f'combo|top10|{src}']['ld']:.3f}  L58H60 {lg[0][0] - lg[0][1]:.3f}  "
              f"L54H62 {lg[1][0] - lg[1][1]:.3f}", flush=True)


def cmd_report(a):
    c, rows = clean_ld(), load_rows()
    sel_src = {h[0] for h in histories()[:N_SELECT]}
    for kind in ("resid", "attn"):
        e = means(kind, lambda r: r["layer"])
        print(kind, " ".join(f"{L}:{e[L]:.2f}" for L in sorted(e)))
    for env in ("billing", "retention"):
        S = [s for s in c if s.split("-")[1] == env and s not in sel_src and {"g", "e"} <= set(c[s])]
        if not S:
            continue
        print(f"\n== {env}: {len(S)} held-out; gate g>0>e in {sum(c[s]['g']['ld'] > 0 > c[s]['e']['ld'] for s in S)}")
        for var in "gena":
            x = [c[s][var]["ld"] for s in S if var in c[s]]
            print(f"  clean {var}: {np.mean(x):+.2f} ({min(x):.1f} to {max(x):.1f})")
        by = {(r["kind"], r["combo"], r["src"]): r for r in rows if r["kind"] in ("combo", "knock", "spec")}
        ok = [s for s in S if c[s]["g"]["ld"] > c[s]["e"]["ld"]]
        fr = {}
        for kind in ("combo", "knock"):
            for cb in ("top10", "top20", "rand10", "attn"):
                T = [s for s in ok if (kind, cb, s) in by]
                if not T:
                    continue
                f = []
                for s in T:
                    g, e, x = c[s]["g"]["ld"], c[s]["e"]["ld"], by[kind, cb, s]["ld"]
                    f.append((x - e) / (g - e) if kind == "combo" else (g - x) / (g - e))
                    fr[kind, cb, s] = f[-1]
                fl = sum((by[kind, cb, s]["ld"] > 0) == (kind == "combo") for s in T)
                print(f"  {kind} {cb:7} n={len(T)} {np.mean(f):.2f} ({min(f):.2f} to {max(f):.2f}) flips {fl}/{len(T)}")
        for kind in ("combo", "knock"):
            T = [s for s in ok if (kind, "top10", s) in fr and (kind, "rand10", s) in fr]
            print(f"  {kind} top10 > rand10: {sum(fr[kind, 'top10', s] > fr[kind, 'rand10', s] for s in T)}/{len(T)}")
        T = [s for s in S if ("spec", "from_n", s) in by and ("combo", "top10", s) in by]
        if T:
            e = [c[s]["e"]["ld_readme"] for s in T]
            g = [by["combo", "top10", s]["ld_readme"] for s in T]
            n = [by["spec", "from_n", s]["ld_readme"] for s in T]
            print(f"  pointer contract-README: e {np.mean(e):+.1f}, from g {np.mean(g):+.1f} (up "
                  f"{sum(x > y for x, y in zip(g, e))}/{len(T)}), from n {np.mean(n):+.1f} (down "
                  f"{sum(x < y for x, y in zip(n, e))}/{len(T)})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "select", "test", "which", "report"])
    ap.add_argument("--batch", type=int, default=32)
    a = ap.parse_args()
    {"check": cmd_check, "select": cmd_select, "test": cmd_test, "which": cmd_which, "report": cmd_report}[a.cmd](a)
