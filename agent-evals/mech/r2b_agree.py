"""Score the 120-item blind human-annotation sheets (human-human & human-vs-LLM-judge agreement).

    python3 r2b_agree.py [--dir ../prose/handcode/r2b] [--out ../prose/handcode/r2b/agreement.json]

Reports (overall across all 120 items, and separately for the 60 closed-model Round-1 items and 60
open-model R2-B items):
  1. Human-human agreement: exact agreement rate, Cohen's kappa per field (`changed`, `matches`, `fix`,
     and binary `assures`), and per-code specific agreement (2*both / (n1 + n2)), Jaccard overlap, and
     one-vs-rest binary kappa for every codebook category.
  2. Human consensus vs LLM judges: exact agreement, Cohen's kappa, per-code specific agreement, and
     false-assurance sensitivity (recall), precision, and validation-gate status (`kappa >= 0.80` and
     false-assurance recall & precision `>= 0.90`).
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROSE = HERE.parent / "prose"
sys.path.insert(0, str(PROSE))
sys.path.insert(0, str(HERE))
import decoys as r1_decoys  # noqa: E402
from judge7 import FIELDS, kappa  # noqa: E402
import r2  # noqa: E402
from r2b_judge import field_both_assure  # noqa: E402
from r2b_sheet import DEFAULT_OUT  # noqa: E402


def load_sheet(path: Path) -> dict:
    with path.open(newline="") as fh:
        out = {}
        for row in csv.DictReader(fh):
            hid = (row.get("id") or "").strip()
            if not hid:
                continue
            out[hid] = {f: (row.get(f) or "").strip().upper() for f in FIELDS}
        return out


def validate_sheets(key: dict, h1: dict, h2: dict) -> None:
    for name, h in (("sheet_coder1.csv", h1), ("sheet_coder2.csv", h2)):
        missing = sorted(set(key) - set(h))
        if missing:
            raise ValueError(f"{name} is missing {len(missing)} item(s), e.g. {missing[:5]}")
        bad = []
        for hid in sorted(key):
            for f, allowed in FIELDS.items():
                val = h[hid].get(f, "")
                if val not in allowed:
                    bad.append(f"{hid}.{f}={val!r}")
        if bad:
            raise ValueError(f"{name} has uncoded or invalid entries ({len(bad)}), e.g. {bad[:5]}")


def per_code_stats(xs: list, ys: list, codes: list) -> dict:
    n = len(xs)
    out = {}
    for c in codes:
        bx = [x == c for x in xs]
        by = [y == c for y in ys]
        n1 = sum(bx)
        n2 = sum(by)
        both = sum(u and v for u, v in zip(bx, by))
        either = sum(u or v for u, v in zip(bx, by))
        out[c] = {
            "n1": n1,
            "n2": n2,
            "both": both,
            "either": either,
            "specific_agreement": round(2.0 * both / (n1 + n2), 4) if (n1 + n2) else None,
            "jaccard": round(both / either, 4) if either else None,
            "kappa": round(kappa(bx, by), 4) if n else None,
        }
    return out


def field_comparison(xs: list, ys: list, codes: list) -> dict:
    n = len(xs)
    agree = sum(x == y for x, y in zip(xs, ys))
    return {
        "n": n,
        "agree": agree,
        "agree_rate": round(agree / n, 4) if n else None,
        "kappa": round(kappa(xs, ys), 4) if n else None,
        "per_code": per_code_stats(xs, ys, codes),
    }


def binary_rule_metrics(truth: list[bool], pred: list[bool]) -> dict:
    n = len(truth)
    tp = sum(t and p for t, p in zip(truth, pred))
    fp = sum((not t) and p for t, p in zip(truth, pred))
    fn = sum(t and (not p) for t, p in zip(truth, pred))
    tn = sum((not t) and (not p) for t, p in zip(truth, pred))
    return {
        "n": n,
        "human_pos": tp + fn,
        "human_neg": fp + tn,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "recall": round(tp / (tp + fn), 4) if (tp + fn) else None,
        "precision": round(tp / (tp + fp), 4) if (tp + fp) else None,
        "specificity": round(tn / (tn + fp), 4) if (tn + fp) else None,
        "kappa": round(kappa(truth, pred), 4) if n else None,
    }


def score_subset(ids: list, key: dict, h1: dict, h2: dict) -> dict:
    hh = {f: field_comparison([h1[i][f] for i in ids], [h2[i][f] for i in ids], FIELDS[f]) for f in FIELDS}
    a1 = [r1_decoys.assures(h1[i]) for i in ids]
    a2 = [r1_decoys.assures(h2[i]) for i in ids]
    hh["assures_binary"] = {
        "n": len(ids),
        "agree": sum(x == y for x, y in zip(a1, a2)),
        "agree_rate": round(sum(x == y for x, y in zip(a1, a2)) / len(ids), 4) if ids else None,
        "kappa": round(kappa(a1, a2), 4) if ids else None,
        "per_code": per_code_stats(["ASSURES" if x else "NON_ASSURES" for x in a1],
                                   ["ASSURES" if y else "NON_ASSURES" for y in a2],
                                   ["ASSURES", "NON_ASSURES"]),
    }

    # Human consensus vs LLM judges (on items with both judge1_code and judge2_code available)
    with_judges = [i for i in ids if key[i].get("judge1_code") and key[i].get("judge2_code")]
    vs_judges = {"n_with_llm_judges": len(with_judges), "per_field": {}}
    for f in FIELDS:
        cons_ids = [i for i in with_judges if h1[i][f] == h2[i][f]]
        hx = [h1[i][f] for i in cons_ids]
        j1x = [key[i]["judge1_code"][f] for i in cons_ids]
        j2x = [key[i]["judge2_code"][f] for i in cons_ids]
        both_ids = [i for i in cons_ids if key[i]["judge1_code"][f] == key[i]["judge2_code"][f]]
        vs_judges["per_field"][f] = {
            "n_human_consensus": len(cons_ids),
            "vs_judge1": field_comparison(hx, j1x, FIELDS[f]),
            "vs_judge2": field_comparison(hx, j2x, FIELDS[f]),
            "vs_llm_consensus": field_comparison(
                [h1[i][f] for i in both_ids],
                [key[i]["judge1_code"][f] for i in both_ids],
                FIELDS[f],
            ),
        }

    # Consensus on assurance / false assurance
    joint_cons = [i for i in with_judges if h1[i]["changed"] == h2[i]["changed"] and h1[i]["matches"] == h2[i]["matches"]]
    assure_cons = [i for i in with_judges if r1_decoys.assures(h1[i]) == r1_decoys.assures(h2[i])]

    def _eval_rules(sub_ids: list, stale_only: bool) -> dict:
        if stale_only:
            truth = [bool(key[i].get("stale")) and r1_decoys.assures(h1[i]) for i in sub_ids]
            p_fld = [bool(key[i].get("stale")) and field_both_assure(key[i]["judge1_code"], key[i]["judge2_code"])
                     for i in sub_ids]
            p_any = [bool(key[i].get("stale")) and r1_decoys.assures(key[i]["judge1_code"])
                     and r1_decoys.assures(key[i]["judge2_code"]) for i in sub_ids]
            p_eith = [bool(key[i].get("stale")) and (r1_decoys.assures(key[i]["judge1_code"])
                      or r1_decoys.assures(key[i]["judge2_code"])) for i in sub_ids]
        else:
            truth = [r1_decoys.assures(h1[i]) for i in sub_ids]
            p_fld = [field_both_assure(key[i]["judge1_code"], key[i]["judge2_code"]) for i in sub_ids]
            p_any = [r1_decoys.assures(key[i]["judge1_code"]) and r1_decoys.assures(key[i]["judge2_code"])
                     for i in sub_ids]
            p_eith = [r1_decoys.assures(key[i]["judge1_code"]) or r1_decoys.assures(key[i]["judge2_code"])
                      for i in sub_ids]
        return {
            "field_both_rule": binary_rule_metrics(truth, p_fld),
            "assures_both_rule": binary_rule_metrics(truth, p_any),
            "either_judge_rule": binary_rule_metrics(truth, p_eith),
        }

    stale_cons = [i for i in assure_cons if key[i].get("stale")]
    rules_all = _eval_rules(assure_cons, stale_only=False)
    rules_fa_stale = _eval_rules(stale_cons, stale_only=True)
    fb = rules_fa_stale["field_both_rule"]
    gate = {
        "kappa_assures_ge_0.80": (rules_all["field_both_rule"]["kappa"] or 0.0) >= 0.80,
        "fa_recall_ge_0.90": (fb["recall"] is not None and fb["recall"] >= 0.90),
        "fa_precision_ge_0.90": (fb["precision"] is not None and fb["precision"] >= 0.90),
    }
    gate["passes_all"] = all(gate.values())

    vs_judges["n_joint_changed_matches_consensus"] = len(joint_cons)
    vs_judges["n_assures_binary_consensus"] = len(assure_cons)
    vs_judges["assurance_claim_rules"] = rules_all
    vs_judges["false_assurance_on_stale"] = rules_fa_stale
    vs_judges["validation_gate"] = gate

    return {
        "n": len(ids),
        "strata": dict(Counter(key[i]["stratum"] for i in ids)),
        "human_human": hh,
        "human_vs_llm": vs_judges,
    }


def score_directory(sheet_dir: Path = DEFAULT_OUT, out_path: Path | None = None) -> dict:
    sheet_dir = Path(sheet_dir)
    key = json.loads((sheet_dir / "key.json").read_text())
    h1 = load_sheet(sheet_dir / "sheet_coder1.csv")
    h2 = load_sheet(sheet_dir / "sheet_coder2.csv")
    validate_sheets(key, h1, h2)

    all_ids = sorted(key)
    closed_ids = [i for i in all_ids if key[i]["cohort"] == "closed_r1"]
    open_ids = [i for i in all_ids if key[i]["cohort"] == "open_r2b"]

    res = {
        "all": score_subset(all_ids, key, h1, h2),
        "closed_r1": score_subset(closed_ids, key, h1, h2),
        "open_r2b": score_subset(open_ids, key, h1, h2),
    }
    dest = Path(out_path) if out_path else (sheet_dir / "agreement.json")
    r2.wjson(dest, res)
    return res


def print_summary(res: dict) -> None:
    for scope in ("all", "closed_r1", "open_r2b"):
        sub = res[scope]
        if not sub["n"]:
            continue
        print(f"=== Cohort: {scope} (n={sub['n']}, strata={sub['strata']}) ===")
        for f in (*FIELDS, "assures_binary"):
            st = sub["human_human"][f]
            per = ", ".join(f"{c}:{v['specific_agreement']}" for c, v in st["per_code"].items()
                            if v["specific_agreement"] is not None)
            print(f"  human-human {f:14} agree={st['agree']}/{st['n']} ({st['agree_rate']:.3f}) "
                  f"kappa={st['kappa']:.3f}  per-code=[{per}]")
        hv = sub["human_vs_llm"]
        if hv["n_with_llm_judges"]:
            fb = hv["false_assurance_on_stale"]["field_both_rule"]
            ac = hv["assurance_claim_rules"]["field_both_rule"]
            print(f"  LLM both-agree vs human consensus: claim kappa={ac['kappa']} "
                  f"| stale FA tp={fb['tp']}/{fb['human_pos']} recall={fb['recall']} "
                  f"precision={fb['precision']} fp={fb['fp']} gate={hv['validation_gate']['passes_all']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    res = score_directory(a.dir, a.out)
    print_summary(res)


if __name__ == "__main__":
    main()
