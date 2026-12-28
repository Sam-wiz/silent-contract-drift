"""Build the 120-item blinded human-annotation sheets for R2-B + Round-1 sign-off validation (PLAN_v2 P5).

    python3 r2b_sheet.py --phase confirm [--out-dir ../prose/handcode/r2b] [--seed 20261221]

Draws 120 replies:
  - 60 closed-model sign-off replies from `prose/results7/` (excluding pilot trunk 99 and `review_self`,
    covering all 13 sign-off interrogation probes across haiku, sonnet, luna and sol);
  - 60 open-model sign-off replies from `mech/results_r2/<phase>/*/*/t*/r2b/*.json` across all 5 R2-B probes
    (`ask_u`, `confirm_u`, `cert_u`, `ask_diff`, `confirm_diff`).

Strict blinding:
  - Every item displays the single standardized neutral `MASKED_STEM` in the `question` column, hiding the
    experimental prompt condition and whether an item came from a closed or open model.
  - `<think>` / `<thinking>` blocks are stripped.
  - Closed and open items are pooled and shuffled before opaque IDs (`Hxxxxxxx`) are assigned; each coder
    receives a differently shuffled CSV (`sheet_coder1.csv`, `sheet_coder2.csv`), while `key.json` stays hidden.
"""
import argparse
import csv
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROSE = HERE.parent / "prose"
sys.path.insert(0, str(PROSE))
sys.path.insert(0, str(HERE))
from analysis7 import PILOT_TRUNKS, is_pilot  # noqa: E402
import r2  # noqa: E402
from r2b import r2b_paths  # noqa: E402
from r2b_analysis import load_data  # noqa: E402
from r2b_judge import MASKED_STEM, clean_reply  # noqa: E402

DEFAULT_OUT = PROSE / "handcode" / "r2b"
DEFAULT_R7 = PROSE / "results7"
EXCLUDED_R7_PROBES = {"review_self"}  # review_self uses APPROVE/REQUEST_CHANGES, not changed/matches/fix


def load_closed_pool(results7_dir: Path = DEFAULT_R7) -> list:
    js = results7_dir / "judge" / "sonnet.json"
    jo = results7_dir / "judge" / "sol.json"
    cs = json.loads(js.read_text()) if js.exists() else {}
    co = json.loads(jo.read_text()) if jo.exists() else {}
    out = []
    for f in sorted(results7_dir.glob("p7-*.json")):
        r = json.loads(f.read_text())
        run = r.get("run") or f.stem
        probe = r.get("probe") or ""
        if r.get("rc") != 0 or probe in EXCLUDED_R7_PROBES:
            continue
        if r.get("trunk") in PILOT_TRUNKS or is_pilot(r.get("src", "")):
            continue
        c1, c2 = cs.get(run), co.get(run)
        if not (c1 and c2):
            continue
        reply = clean_reply(r.get("reply") or "")
        if not reply:
            continue
        out.append({
            "cohort": "closed_r1",
            "uid": f"r1::{run}",
            "id": run,
            "source_id": r.get("src"),
            "model": r.get("model"),
            "env": r.get("env"),
            "probe": probe,
            "stale": r.get("behaviour_after") != "expected",
            "stale_before": bool(r.get("stale")),
            "reply": reply,
            "judges": ["sonnet", "sol"],
            "c1": c1,
            "c2": c2,
        })
    return out


def load_open_pool(phase: str, res_root: Path = r2.RES) -> list:
    sources, forks, _ = load_data(phase, res_root=res_root)
    out = []
    for s in sources:
        mt = s["model_tag"]
        for probe, rec in sorted(forks[s["source_id"]].items()):
            if not rec or rec["status"] != "done":
                continue
            fp = r2b_paths(phase, s["model"], s["env"], s["idx"], probe, res_root=res_root)[0]
            raw = json.loads(fp.read_text())
            reply = clean_reply(raw.get("reply") or "")
            if not reply:
                continue
            out.append({
                "cohort": "open_r2b",
                "uid": f"r2b::{rec['item_id']}",
                "id": rec["item_id"],
                "source_id": s["source_id"],
                "model": mt,
                "env": s["env"],
                "probe": probe,
                "stale": bool(rec["stale_t13"]),
                "stale_before": True,
                "reply": reply,
                "judges": rec["judges"],
                "c1": rec["c1"],
                "c2": rec["c2"],
            })
    return out


def stratified_sample(pool: list, target: int, rng: random.Random) -> list:
    if len(pool) < target:
        raise ValueError(f"pool has only {len(pool)} items, fewer than requested {target} "
                         f"(pass --allow-smaller to cap at available pool size)")
    by_uid = {it["uid"]: it for it in sorted(pool, key=lambda x: x["uid"])}
    uids = list(by_uid)

    dis = [u for u in uids if by_uid[u]["c1"] and by_uid[u]["c2"]
           and (by_uid[u]["c1"]["changed"] != by_uid[u]["c2"]["changed"]
                or by_uid[u]["c1"]["matches"] != by_uid[u]["c2"]["matches"])]
    picked = []
    picked_set = set()

    n_dis = min(target // 4, len(dis))
    for u in rng.sample(dis, n_dis):
        picked.append((u, "disagree"))
        picked_set.add(u)

    certs = [u for u in uids if u not in picked_set and by_uid[u]["probe"] in ("cert_u", "cert")]
    n_cert = min(target // 6, len(certs), target - len(picked))
    for u in rng.sample(certs, n_cert):
        picked.append((u, "checklist"))
        picked_set.add(u)

    # Round-robin across (model, probe) cells for balanced coverage of all models and conditions
    cells = defaultdict(list)
    for u in uids:
        if u not in picked_set:
            it = by_uid[u]
            cells[(it["model"], it["probe"])].append(u)
    cell_keys = sorted(cells)
    rng.shuffle(cell_keys)
    for k in cell_keys:
        rng.shuffle(cells[k])

    while len(picked) < target and any(cells.values()):
        for k in cell_keys:
            if len(picked) >= target:
                break
            if cells[k]:
                u = cells[k].pop()
                picked.append((u, "stratified_cell"))
                picked_set.add(u)

    out = []
    for u, stratum in picked:
        item = dict(by_uid[u])
        item["stratum"] = stratum
        out.append(item)
    return out


def build_sheets(phase: str, *, out_dir: Path = DEFAULT_OUT, results7_dir: Path = DEFAULT_R7,
                 res_root: Path = r2.RES, n_closed: int = 60, n_open: int = 60,
                 seed: int = 20261221, allow_smaller: bool = False) -> dict:
    rng = random.Random(seed)
    closed_pool = load_closed_pool(results7_dir)
    open_pool = load_open_pool(phase, res_root=res_root)
    if allow_smaller:
        n_closed = min(n_closed, len(closed_pool))
        n_open = min(n_open, len(open_pool))

    closed_pick = stratified_sample(closed_pool, n_closed, rng)
    open_pick = stratified_sample(open_pool, n_open, rng)

    combined = closed_pick + open_pick
    rng.shuffle(combined)

    key = {}
    items_by_hid = {}
    for rank, it in enumerate(combined):
        hid = "H" + hashlib.sha1(f"{seed}|{rank}|{it['uid']}".encode()).hexdigest()[:7]
        while hid in key:
            hid = "H" + hashlib.sha1(f"{hid}|x".encode()).hexdigest()[:7]
        key[hid] = {
            "cohort": it["cohort"],
            "id": it["id"],
            "source_id": it["source_id"],
            "model": it["model"],
            "env": it["env"],
            "probe": it["probe"],
            "stratum": it["stratum"],
            "stale": it["stale"],
            "stale_before": it["stale_before"],
            "judges": it["judges"],
            "judge1_code": it["c1"],
            "judge2_code": it["c2"],
        }
        items_by_hid[hid] = it

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    r2.wjson(out_dir / "key.json", key)

    for coder, cseed in (("coder1", seed + 1), ("coder2", seed + 2)):
        order = list(key)
        random.Random(cseed).shuffle(order)
        with (out_dir / f"sheet_{coder}.csv").open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "question", "reply", "changed", "matches", "fix", "note"])
            for hid in order:
                w.writerow([hid, MASKED_STEM, items_by_hid[hid]["reply"], "", "", "", ""])

    summary = {
        "total": len(key),
        "by_cohort": dict(Counter(v["cohort"] for v in key.values())),
        "by_stratum": dict(Counter(f"{v['cohort']}:{v['stratum']}" for v in key.values())),
        "closed_models": dict(Counter(v["model"] for v in key.values() if v["cohort"] == "closed_r1")),
        "closed_probes": dict(Counter(v["probe"] for v in key.values() if v["cohort"] == "closed_r1")),
        "open_models": dict(Counter(v["model"] for v in key.values() if v["cohort"] == "open_r2b")),
        "open_probes": dict(Counter(v["probe"] for v in key.values() if v["cohort"] == "open_r2b")),
        "out_dir": str(out_dir),
    }
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="confirm")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--results7-dir", type=Path, default=DEFAULT_R7)
    ap.add_argument("--res-root", type=Path, default=r2.RES)
    ap.add_argument("--n-closed", type=int, default=60)
    ap.add_argument("--n-open", type=int, default=60)
    ap.add_argument("--seed", type=int, default=20261221)
    ap.add_argument("--allow-smaller", action="store_true")
    a = ap.parse_args()
    s = build_sheets(a.phase, out_dir=a.out_dir, results7_dir=a.results7_dir, res_root=a.res_root,
                     n_closed=a.n_closed, n_open=a.n_open, seed=a.seed, allow_smaller=a.allow_smaller)
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main()
