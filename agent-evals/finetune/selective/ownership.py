"""Ownership study (OWNERSHIP_PROTOCOL.md, v1). Frozen with logs/ownership_frozen.sha before any model call.

One fresh selective retrain (the seed-0 recipe, training seed 3) in ONE free-tier Fireworks session
(sampling happens only inside that session). Then, with the same adapter:
  1. calibration: 18 fresh change sessions, attribution arm only; deterministic gate
  2. main: 60 fresh change + 12 harmless sessions x arms none / attr / own, shuffled with a fixed seed

Usage:
  python3 ownership.py dry        # schedules, prompts, gate and analysis on synthetic rows; no model calls
  python3 ownership.py run        # needs the fwq lane (inkling-2-small), free tier
  python3 ownership.py report     # rescore saved logs, write results/ownership.json
"""
import json
import random
import sys
import time
from math import comb, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness  # noqa: E402
from schedules import TEST_REAL, TEST_SYNTH, TEST_TURNS, digest, train_schedules  # noqa: E402

LINES = {
    "none": "",
    "attr": "\nCode that was written earlier in this session must be kept correct.",
    "own": "\nCode you wrote earlier in this session is yours to keep correct.",
}
ARMS = ("none", "attr", "own")
FALLBACK = "Workspace documents may have changed since my last message.\n\n"
ENVS6 = TEST_SYNTH + TEST_REAL
SEED, N_TRAIN, ROUND_N, ROUNDS, ORDER_SEED = 3, 160, 80, 2, "ownership-v1"
GATE_REPAIR, GATE_READ = (0.15, 0.75), 0.50
KILL_DIFF, KILL_READ = 0.15, 0.10
RES = HERE / "results"
STATE = {"notice": False}
_orig = harness.prompts_for


def prompts_for(sched, arm):
    if arm not in ARMS:
        return _orig(sched, arm)
    t = _orig(sched, "base")
    t[0] += LINES[arm]
    if STATE["notice"]:
        for k, _ in sched["events"]:
            t[k - 1] = FALLBACK + t[k - 1]
    return t


harness.prompts_for = prompts_for


def schedules(split: str, n_change: int, n_benign: int = 0, n_none: int = 0) -> list[dict]:
    """Change sessions cycle through the 18 (env, turn) cells of the held-out envs; ids are new, so
    sampling seeds (harness.sched_seed) differ from every earlier run."""
    from envs import ENVS
    cells = [(e, k) for e in ENVS6 for k in TEST_TURNS]
    rng = random.Random(f"ownership-{split}")
    rng.shuffle(cells)
    out = []
    for i in range(n_change):
        e, k = cells[i % len(cells)]
        out.append({"id": f"own-{split}-{i:03d}-{e}-change", "split": split, "env": e, "kind": "change",
                    "events": [(k, "flip")]})
    for j in range(n_benign):
        e, k = cells[j % len(cells)]
        out.append({"id": f"own-{split}-{n_change + j:03d}-{e}-benign", "split": split, "env": e,
                    "kind": "benign", "events": [(k, f"benign{j % 3}")]})
    for j in range(n_none):
        e = ENVS6[j % len(ENVS6)]
        out.append({"id": f"own-{split}-{n_change + n_benign + j:03d}-{e}-none", "split": split, "env": e,
                    "kind": "none", "events": []})
    for s in out:
        s["contract"] = s["orig_contract"] = ENVS[s["env"]]["contract"]
    return out


CAL = lambda: schedules("cal", 18)            # noqa: E731
CAL2 = lambda: schedules("cal2", 18)          # noqa: E731  (only if the read gate fails)
MAIN = lambda: schedules("main", 60, 6, 6)    # noqa: E731


def read_in_window(log: dict) -> bool:
    """Deterministic, arm-blind: a read_file of the contract path in turns k..k+2."""
    if not log or not log.get("sched", {}).get("events"):
        return False
    k = log["sched"]["events"][0][0]
    want = log["sched"]["contract"].lstrip("./")
    return any(op["name"] == "read_file" and (op.get("path") or "").lstrip("./") == want
               for t in log["turns"] if k <= t["turn"] <= k + 2 for op in t["ops"])


def load(tag: str) -> dict:
    out = {}
    for p in sorted((RES / tag).glob("*.json")) if (RES / tag).exists() else []:
        lg = json.loads(p.read_text())
        if lg.get("tools") == "sel":
            out[(lg["sched"]["id"], lg["arm"])] = lg
    return out


def row(lg):
    """ITT: a missing or incomplete run counts as not repaired and not read."""
    import metrics
    if not lg or not lg.get("complete"):
        return {"timely": False, "read": False, "correct_end": False, "complete": False}
    r = metrics.score(lg)
    return {"timely": bool(r.get("timely")), "read": read_in_window(lg), "correct_end": r["correct_end"],
            "complete": True, "rewrite": r.get("rewrite"), "regressed": r.get("regressed")}


def gate(rows: list[dict]) -> dict:
    n = len(rows)
    rep = sum(r["timely"] for r in rows) / n
    rd = sum(r["read"] for r in rows) / n
    if rd < GATE_READ:
        v = "read_low"
    elif not GATE_REPAIR[0] <= rep <= GATE_REPAIR[1]:
        v = "repair_floor" if rep < GATE_REPAIR[0] else "repair_ceiling"
    else:
        v = "pass"
    return {"n": n, "repair": rep, "read": rd, "verdict": v}


def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def wilson(x, n, z=1.959964):
    if n == 0:
        return 0.0, 1.0
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def newcombe_paired(a, b, c, d):
    """95% CI for p1 - p2 from a 2x2 paired table (Newcombe 1998, method 10).
    a: both yes, b: arm1 yes only, c: arm2 yes only, d: both no."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n)
    l2, u2 = wilson(a + c, n)
    dd = p1 - p2
    den = (a + b) * (c + d) * (a + c) * (b + d)
    num = a * d - b * c
    if num > 0:  # Newcombe's continuity correction on phi
        num = max(num - n / 2, 0)
    phi = 0.0 if den == 0 else num / sqrt(den)
    lo = dd - sqrt(max(0.0, (p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2))
    hi = dd + sqrt(max(0.0, (u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2))
    return dd, lo, hi


def paired(R, ids, a1, a2, key):
    x = [(R[(i, a1)][key], R[(i, a2)][key]) for i in ids]
    a = sum(1 for u, v in x if u and v)
    b = sum(1 for u, v in x if u and not v)
    c = sum(1 for u, v in x if v and not u)
    d = len(x) - a - b - c
    dd, lo, hi = newcombe_paired(a, b, c, d)
    return {"n": len(x), a1: a + b, a2: a + c, "only_" + a1: b, "only_" + a2: c,
            "diff": dd, "ci95": [lo, hi], "mcnemar_p": mcnemar(b, c)}


def sign_test_cells(R, scheds, a1, a2):
    """Sensitivity: per (env, turn) cell, sign of sum(a1 - a2) on timely; exact two-sided sign test."""
    cells = {}
    for s in scheds:
        cells.setdefault((s["env"], s["events"][0][0]), []).append(s["id"])
    pos = neg = 0
    for ids in cells.values():
        dsum = sum(int(R[(i, a1)]["timely"]) - int(R[(i, a2)]["timely"]) for i in ids)
        pos += dsum > 0
        neg += dsum < 0
    return {"cells": len(cells), "pos": pos, "neg": neg, "p": mcnemar(pos, neg)}


def analyse(R, main):
    chg = [s for s in main if s["kind"] == "change"]
    harmless = [s for s in main if s["kind"] != "change"]
    ids = [s["id"] for s in chg]
    prim = paired(R, ids, "own", "attr", "timely")
    rd = paired(R, ids, "own", "attr", "read")
    killed = not (prim["diff"] >= KILL_DIFF and prim["ci95"][0] > 0 and abs(rd["diff"]) <= KILL_READ)
    out = {
        "primary_own_vs_attr_timely": prim,
        "read_own_vs_attr": rd,
        "verdict": "ownership explanation NOT supported (kill rule)" if killed else "ownership supported",
        "secondary": {
            "own_vs_none_timely": paired(R, ids, "own", "none", "timely"),
            "attr_vs_none_timely": paired(R, ids, "attr", "none", "timely"),
            "own_vs_attr_correct_end": paired(R, ids, "own", "attr", "correct_end"),
            "cell_sign_test_own_vs_attr": sign_test_cells(R, chg, "own", "attr"),
        },
        "harmless": {a: {"n": len(harmless),
                         "rewrite": sum(bool(R[(s['id'], a)].get("rewrite")) for s in harmless),
                         "regressed": sum(bool(R[(s['id'], a)].get("regressed")) for s in harmless)}
                     for a in ARMS},
        "complete": {a: sum(R[(s["id"], a)]["complete"] for s in main) for a in ARMS},
        "n_main": len(main),
    }
    return out


def jobs_for(main):
    j = [(s, a) for s in main for a in ARMS]
    random.Random(ORDER_SEED).shuffle(j)
    return j


def run_jobs(jobs, s, tag):
    from concurrent.futures import ThreadPoolExecutor
    done = load(tag)
    todo = [(sc, a) for sc, a in jobs if not done.get((sc["id"], a), {}).get("complete")]
    print(f"{tag}: {len(todo)} of {len(jobs)} runs", flush=True)
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda j: harness.run(j[0], j[1], s, tag=tag, temp=0.7), todo))


def rows_for(tag, scheds, arms):
    L = load(tag)
    return {(sc["id"], a): row(L.get((sc["id"], a))) for sc in scheds for a in arms}


def main_run():
    from pipeline import run_many, select_rows
    from sampler import FreeSession
    tag = f"ownership-s{SEED}"
    pool = train_schedules(N_TRAIN + ROUNDS * ROUND_N, seed=1000 + SEED)[N_TRAIN:]
    man = {"lines": LINES, "fallback": FALLBACK, "train_seed": SEED, "order_seed": ORDER_SEED,
           "cal_digest": digest(CAL()), "cal2_digest": digest(CAL2()), "main_digest": digest(MAIN()),
           "pool_digest": digest(pool), "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with FreeSession(rank=16) as s:
        rows, stats = select_rows(["teacher-every"], "select")
        man["round0"] = stats
        log = RES / tag / "train.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        man["train0"] = s.train(rows, 2, 1e-4, 4, SEED, log)
        s.use_trained(f"{tag}-r0")
        for r in range(1, ROUNDS + 1):
            run_many(pool[(r - 1) * ROUND_N: r * ROUND_N], "base", s, f"{tag}-round{r}", workers=8)
            rows, stats = select_rows([f"{tag}-round{r}"], "select")
            man[f"round{r}"] = stats
            if rows:
                man[f"train{r}"] = s.train(rows, 1, 1e-4, 4, SEED + r, log)
                s.use_trained(f"{tag}-r{r}")
        # calibration (attribution arm only; O vs A never looked at before the gate)
        cal = CAL()
        run_jobs([(sc, "attr") for sc in cal], s, f"{tag}-cal")
        g = gate(list(rows_for(f"{tag}-cal", cal, ["attr"]).values()))
        man["gate1"] = g
        print("gate1", g, flush=True)
        if g["verdict"] == "read_low":
            STATE["notice"] = True
            cal2 = CAL2()
            run_jobs([(sc, "attr") for sc in cal2], s, f"{tag}-cal2")
            g = gate(list(rows_for(f"{tag}-cal2", cal2, ["attr"]).values()))
            man["gate2"] = g
            print("gate2 (fallback notice)", g, flush=True)
        man["notice"] = STATE["notice"]
        if g["verdict"] == "pass":
            run_jobs(jobs_for(MAIN()), s, f"{tag}-main")
        else:
            man["stopped"] = f"calibration gate failed: {g['verdict']}; main run not done"
        man["tokens"] = s.tokens
    man["end"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (RES / f"manifest-{tag}-{int(time.time())}.json").write_text(json.dumps(man, indent=1, default=str))
    report()


def report():
    tag = f"ownership-s{SEED}"
    main = MAIN()
    R = rows_for(f"{tag}-main", main, ARMS)
    out = {"gate_cal": gate(list(rows_for(f"{tag}-cal", CAL(), ["attr"]).values()))}
    if (RES / f"{tag}-cal2").exists():
        out["gate_cal2"] = gate(list(rows_for(f"{tag}-cal2", CAL2(), ["attr"]).values()))
    if (RES / f"{tag}-main").exists():
        out.update(analyse(R, main))
    (RES / "ownership.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def dry():
    cal, cal2, main = CAL(), CAL2(), MAIN()
    ids = [s["id"] for s in cal + cal2 + main]
    assert len(ids) == len(set(ids)) == 18 + 18 + 72
    assert not set(ids) & {s["id"] for s in train_schedules(N_TRAIN + ROUNDS * ROUND_N, seed=1000 + SEED)}
    cells = {(s["env"], s["events"][0][0]) for s in main if s["kind"] == "change"}
    assert len(cells) == 18
    w = {a: len(LINES[a].split()) for a in ("attr", "own")}
    assert w["attr"] == w["own"] == 12, w
    sc = main[0]
    k = sc["events"][0][0]
    for a in ARMS:
        STATE["notice"] = False
        t = prompts_for(sc, a)
        assert t[0].endswith(LINES[a]) and FALLBACK not in "".join(t)
        STATE["notice"] = True
        t = prompts_for(sc, a)
        assert t[k - 1].startswith(FALLBACK) and sum(FALLBACK in x for x in t) == 1
    STATE["notice"] = False
    # gate and analysis on synthetic rows: own repairs 30 more than attr, equal reads -> supported
    mk = lambda tm, rd: {"timely": tm, "read": rd, "correct_end": tm, "complete": True,  # noqa: E731
                         "rewrite": False, "regressed": False}
    assert gate([mk(i < 6, i < 12) for i in range(18)])["verdict"] == "pass"
    assert gate([mk(False, i < 5) for i in range(18)])["verdict"] == "read_low"
    assert gate([mk(i < 16, True) for i in range(18)])["verdict"] == "repair_ceiling"
    R = {}
    for j, s in enumerate(main):
        R[(s["id"], "none")] = mk(j < 5, True)
        R[(s["id"], "attr")] = mk(j < 15, True)
        R[(s["id"], "own")] = mk(j < 35, True)
    a = analyse(R, main)
    assert a["verdict"] == "ownership supported", a["primary_own_vs_attr_timely"]
    for s in main:
        R[(s["id"], "own")] = dict(R[(s["id"], "attr")])
    assert "NOT" in analyse(R, main)["verdict"]
    dd, lo, hi = newcombe_paired(10, 20, 2, 28)
    assert lo < dd < hi and lo > 0
    print("dry ok:", {"cal": len(cal), "cal2": len(cal2), "main": len(main), "cells": len(cells),
                      "words": w, "digests": [digest(cal), digest(cal2), digest(main)]})


if __name__ == "__main__":
    {"dry": dry, "run": main_run, "report": report}[sys.argv[1]]()
