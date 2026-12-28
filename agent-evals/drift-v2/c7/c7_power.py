"""C7 power table (panel item 6). No model calls.

Per system, 32 changed pairs. Each pair falls in one of four cells:
  both timely, b = no-cue only, c = cue only, neither.
Parameters: p0 = no-cue (baseline) timely rate, p1 = cue timely rate, r = P(b) (pairs going the
other way). Then P(c) = p1 - p0 + r, P(both) = p0 - r, P(neither) = 1 - p1 - r; a scenario is
skipped when any cell is negative (e.g. p1 = 1 forces r = 0).

Power = P(verdict == "POINTER IMPROVES REPAIR") under the frozen verdict rule in c7_drive.py:
exact McNemar p < .05 and no harm, and the realised no-cue count below CEILING (27/32); the gate
is assumed to pass. rho = 0: exact enumeration over the multinomial. rho > 0: within-environment
correlation, 8 environments x 4 pairs, each environment's cell probabilities drawn from a
Dirichlet with the same mean and intra-class correlation rho; 20,000 seeded draws per scenario.
"""
import json
import math
import random
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "pr1v2" / "agent-evals" / "drift-v2"),
                str(HERE.parent / "pr1v2" / "agent-evals" / "prose")]
import c7_drive as R  # noqa: E402

N, ENVS, PER = 32, 8, 4
P0 = (17 / 32, 19 / 32, 22 / 32, 25 / 32, 27 / 32)
P1 = (0.97, 0.90, 0.85, 0.80)
REV = (0.0, 0.03)
RHO = (0.0, 0.1, 0.3)
DRAWS = 20000
SEED = 20261229

# decision table: improve[b][c][nocue] under the frozen rule
MC = [[R.mcnemar_exact(b, c) for c in range(N + 1)] for b in range(N + 1)]


def improves(b: int, c: int, nocue: int) -> bool:
    p = MC[b][c]
    if b > c and p < R.ALPHA:          # harm is checked first
        return False
    if nocue >= R.CEILING:
        return False
    return p < R.ALPHA


def cells(p0, p1, r):
    q = {"both": p0 - r, "b": r, "c": p1 - p0 + r, "neither": 1 - p1 - r}
    return None if min(q.values()) < -1e-12 else {k: max(0.0, v) for k, v in q.items()}


def power_exact(q):
    tot = 0.0
    for nb in range(N + 1):
        for b in range(N + 1 - nb):
            for c in range(N + 1 - nb - b):
                nn = N - nb - b - c
                pr = (math.factorial(N) / (math.factorial(nb) * math.factorial(b) * math.factorial(c)
                                           * math.factorial(nn))
                      * q["both"] ** nb * q["b"] ** b * q["c"] ** c * q["neither"] ** nn)
                if pr and improves(b, c, nb + b):
                    tot += pr
    return tot


def power_sim(q, rho, rng):
    keys = ("both", "b", "c", "neither")
    alpha0 = (1 - rho) / rho
    hit = 0
    for _ in range(DRAWS):
        cnt = dict.fromkeys(keys, 0)
        for _e in range(ENVS):
            g = [rng.gammavariate(alpha0 * q[k], 1.0) if q[k] > 0 else 0.0 for k in keys]
            s = sum(g)
            pe = [x / s for x in g]
            for _p in range(PER):
                u, acc = rng.random(), 0.0
                for k, w in zip(keys, pe):
                    acc += w
                    if u < acc:
                        cnt[k] += 1
                        break
                else:
                    cnt[keys[-1]] += 1
        if improves(cnt["b"], cnt["c"], cnt["both"] + cnt["b"]):
            hit += 1
    return hit / DRAWS


def main():
    rng = random.Random(SEED)
    rows = []
    for r in REV:
        for p1 in P1:
            for p0 in P0:
                q = cells(p0, p1, r)
                row = {"rev": r, "p1": p1, "p0": round(p0 * 32), "cells": q}
                for rho in RHO:
                    row[f"rho{rho}"] = None if q is None else round(
                        power_exact(q) if rho == 0 else power_sim(q, rho, rng), 3)
                rows.append(row)
    # min detectable: with b = 0 no-cue-only pairs, the smallest c (cue-only pairs) giving McNemar p < ALPHA
    min_c = min(c for c in range(N + 1) if MC[0][c] < R.ALPHA)
    out = {"protocol": "C7", "item": 6, "n_pairs": N, "envs": ENVS, "pairs_per_env": PER, "draws": DRAWS,
           "seed": SEED, "ceiling": R.CEILING, "alpha": R.ALPHA, "min_c_when_b0": min_c, "rows": rows}
    (HERE / "results" / "c7_power.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    for row in rows:
        print(row["rev"], row["p1"], f'{row["p0"]}/32', row["rho0.0"], row["rho0.1"], row["rho0.3"])
    print("min c at b=0:", min_c)


if __name__ == "__main__":
    main()
