"""Where is the re-read decision represented? Layerwise analysis of decision-point activations.

    python3 probe.py --tag q8

1. Geometry: per layer, cosine between the notice directions (g-a, e-a, g-n) from TRAIN histories.
2. Projection: on TEST histories, the mean projection of each variant onto the unit g-a direction,
   in units of the train a->g gap (0 = like no notice, 1 = like the guard notice).
3. Decodability: grouped (by history) 5-fold logistic probe predicting the model's own choice
   (first action reads the contract) from each layer, across all variants; AUC per layer.
   Also the same probe restricted to the notice variants (g, e, n), where the label varies with the file named.
Writes results/probe-<tag>.json.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from steer import load_acts, split  # noqa: E402


def cos(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    a = ap.parse_args()
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import GroupKFold
    rows, acts = load_acts(a.tag)
    rows = [r for r in rows if r["id"] in acts]
    by = defaultdict(dict)
    for r in rows:
        by[r["src"]][r["variant"]] = acts[r["id"]]
    train = {s: v for s, v in by.items() if split(s) == "train"}
    test = {s: v for s, v in by.items() if split(s) == "test"}
    def mean_diff(d, x, y):
        return np.mean([v[x] - v[y] for v in d.values() if x in v and y in v], axis=0)
    ga, ea, gn = mean_diff(train, "g", "a"), mean_diff(train, "e", "a"), mean_diff(train, "g", "n")
    L = ga.shape[0]
    out = {"layers": L, "geometry": [], "projection": [], "probe_all": [], "probe_notice": []}
    for l in range(L):
        out["geometry"].append({"layer": l, "cos_ga_ea": cos(ga[l], ea[l]), "cos_ga_gn": cos(ga[l], gn[l]),
                                "norm_ga": float(np.linalg.norm(ga[l]))})
        u = ga[l] / (np.linalg.norm(ga[l]) + 1e-9)
        base = np.mean([v["a"][l] @ u for v in train.values() if "a" in v])
        top = np.mean([v["g"][l] @ u for v in train.values() if "g" in v])
        proj = {v: float(np.mean([(h[v][l] @ u - base) / (top - base) for h in test.values() if v in h]))
                for v in "agen"}
        out["projection"].append({"layer": l, **proj})
    X = np.stack([acts[r["id"]] for r in rows])
    y = np.array([r["reads_contract"] for r in rows])
    groups = np.array([r["src"] for r in rows])
    notice = np.array([r["variant"] in "gen" for r in rows])
    for name, mask in (("probe_all", np.ones(len(rows), bool)), ("probe_notice", notice)):
        if y[mask].min() == y[mask].max():
            continue
        for l in range(L):
            Xl, yl, gl = X[mask, l, :], y[mask], groups[mask]
            Xl = (Xl - Xl.mean(0)) / (Xl.std(0) + 1e-6)
            scores = np.zeros(len(yl))
            for tr, te in GroupKFold(5).split(Xl, yl, gl):
                clf = LogisticRegression(C=0.01, max_iter=2000).fit(Xl[tr], yl[tr])
                scores[te] = clf.decision_function(Xl[te])
            out[name].append({"layer": l, "auc": float(roc_auc_score(yl, scores))})
    (HERE / "results" / f"probe-{a.tag}.json").write_text(json.dumps(out, indent=1))
    print(f"{len(rows)} contexts, {len(by)} histories ({len(train)} train / {len(test)} test), positives {int(y.sum())}")
    print("layer  cos(ga,ea) cos(ga,gn) |ga|   proj a    g    e    n   AUC_all AUC_notice")
    pa = {d["layer"]: d["auc"] for d in out["probe_all"]}
    pn = {d["layer"]: d["auc"] for d in out["probe_notice"]}
    for l in range(0, L, max(1, L // 12)):
        g, p = out["geometry"][l], out["projection"][l]
        print(f"{l:5} {g['cos_ga_ea']:10.2f} {g['cos_ga_gn']:10.2f} {g['norm_ga']:5.1f}  "
              f"{p['a']:5.2f} {p['g']:5.2f} {p['e']:5.2f} {p['n']:5.2f}  {pa.get(l, float('nan')):7.2f} {pn.get(l, float('nan')):9.2f}")


if __name__ == "__main__":
    main()
