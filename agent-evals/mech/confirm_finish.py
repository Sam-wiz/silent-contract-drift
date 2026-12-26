"""Close out an R2-A run that was driven by the original r2_confirm.py (validator report E, S1), without restarting
or touching any process. Standalone: imports nothing from the harness and calls no model.

    python3 confirm_finish.py [--phase confirm] [--root results_r2] [--target 8] [--cap-mult 3]
                              [--models ...] [--envs ...] [--force]

1. Refuses to run while any r2.py / r2_confirm.py process is alive (stop the driver by hand first, once every
   cell is complete; its children must have exited). `--check-only` runs step 2 alone, read-only, and may be
   used while the run is alive to see when every cell is complete.
2. Checks completeness from the trunk.json / branch.json files (never from attempts.jsonl):
   - every trunk attempt has a final status (eligible / ineligible);
   - per model x env cell: at least `target` eligible trunks, or the attempt cap (cap-mult x target) reached;
   - every one of the first `target` eligible trunks with the contract unchanged at t06 has all five branches
     final: "done" with all six turns (t07-t12), or "crashed".
   Trunks whose contract was edited before t07, or whose t06 grade has no contract state (S3/D12: "unforkable"),
   are listed. A cell with no trunk files at all is incomplete (0 attempts < cap). A fork the driver gave up on
   (`kind: fork_failed`) has non-final or missing branches and so is incomplete too (D10). Incomplete items are
   printed and the script exits 1 without writing anything, unless --force.
3. Writes <root>/<phase>/.<phase>_done (if absent).
4. De-duplicates `kind: branch` records in attempts.jsonl: records identical apart from their timestamp `t` are
   kept once (the first occurrence). The original file is first copied to attempts.jsonl.bak-<YYYYmmdd-HHMMSS>.
   Records of every other kind are kept as they are, in order.
Prints counts only; no outcome is printed.
"""
import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("a", "f", "p", "g", "noop")
BRANCH_TURNS = 6  # t07-t12


def mtag(model: str) -> str:
    return model.split("/")[-1]


def live_processes() -> list:
    cp = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True)
    out = []
    for line in cp.stdout.splitlines():
        cmd = line.strip().partition(" ")[2]
        if "grep" in cmd or "confirm_finish.py" in cmd:
            continue
        if any(k in cmd for k in ("r2.py trunk", "r2.py fork", "r2.py branch", "r2_confirm.py")):
            out.append(line.strip())
    return out


def branch_final(b: dict) -> bool:
    return b.get("status") == "crashed" or (b.get("status") == "done" and len(b.get("turns") or []) >= BRANCH_TURNS)


def check(base: Path, models, envs, target, cap_mult) -> dict:
    problems, unforkable, counts = [], [], {}
    for m in models:
        for env in envs:
            cdir = base / mtag(m) / env
            trunks = []
            for tj in sorted(cdir.glob("t*/trunk.json"), key=lambda p: int(p.parent.name[1:])):
                t = json.loads(tj.read_text())
                trunks.append((t, tj.parent))
            n_att = len(trunks)
            unfinished = [t["idx"] for t, _ in trunks if t.get("status") not in ("eligible", "ineligible")]
            if unfinished:
                problems.append(f"{m}|{env}: trunk attempts without a final status: {unfinished}")
            ok = []
            for t, d in trunks:
                if t.get("status") != "eligible":
                    continue
                c = ((t.get("grades") or {}).get("t06") or {}).get("contract")
                if c != "v1":  # D3/D12: only an observed v1 contract at t06 is forkable; a missing grade is not
                    unforkable.append(f"{m}|{env}|t{t['idx']} (t06 contract={c})")
                    continue
                ok.append((t, d))
            if len(ok) < target and n_att < cap_mult * target:
                problems.append(f"{m}|{env}: {len(ok)} forkable eligible trunks < target {target} and "
                                f"{n_att} attempts < cap {cap_mult * target}")
            n_branches = 0
            for t, d in ok[:target]:
                for arm in ARMS:
                    bj = d / arm / "branch.json"
                    if not bj.exists():
                        problems.append(f"{m}|{env}|t{t['idx']}|{arm}: no branch.json")
                        continue
                    b = json.loads(bj.read_text())
                    if not branch_final(b):
                        problems.append(f"{m}|{env}|t{t['idx']}|{arm}: not final (status {b.get('status')}, "
                                        f"{len(b.get('turns') or [])} turns)")
                    else:
                        n_branches += 1
            counts[f"{m}|{env}"] = {"attempts": n_att, "eligible_forkable": len(ok),
                                    "analysed_trunks": min(len(ok), target), "final_branches": n_branches}
    return {"problems": problems, "unforkable": unforkable, "cells": counts}


def dedupe(path: Path) -> dict:
    if not path.exists():
        return {"attempts_file": "absent"}
    lines = path.read_text().splitlines()
    bak = path.with_name(path.name + ".bak-" + time.strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(path, bak)
    seen, out, dropped, bad = set(), [], 0, 0
    for line in lines:
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            out.append(line)
            continue
        if rec.get("kind") == "branch":
            key = json.dumps({k: v for k, v in rec.items() if k != "t"}, sort_keys=True)
            if key in seen:
                dropped += 1
                continue
            seen.add(key)
        out.append(line)
    tmp = path.with_suffix(".jsonl.tmp")
    tmp.write_text("\n".join(out) + ("\n" if out else ""))
    tmp.replace(path)
    # branches that still have more than one distinct record (e.g. a resumed branch): reported, kept
    multi = {}
    for line in out:
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("kind") == "branch":
            k = f"{rec.get('model')}|{rec.get('env')}|t{rec.get('idx')}|{rec.get('arm')}"
            multi[k] = multi.get(k, 0) + 1
    return {"backup": str(bak), "lines_before": len(lines), "lines_after": len(out),
            "duplicate_branch_records_dropped": dropped, "unparseable_lines_kept": bad,
            "branches_with_several_distinct_records": sum(1 for v in multi.values() if v > 1)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="confirm")
    ap.add_argument("--root", default=str(HERE / "results_r2"))
    ap.add_argument("--models", nargs="+", default=["qwen/qwen4-35b-a3b", "nvidia/nemotron-3.5-lightning-30b-a3b"])
    ap.add_argument("--envs", nargs="+", default=["wz_pbkdf2", "bottle_hsts", "le_ratelimits", "wz_pbkdf2_cf",
                                                  "le_ratelimits_cf"])
    ap.add_argument("--target", type=int, default=8)
    ap.add_argument("--cap-mult", type=int, default=3)
    ap.add_argument("--force", action="store_true", help="write the flag and dedupe even if incomplete")
    ap.add_argument("--skip-process-check", action="store_true", help="tests only")
    ap.add_argument("--check-only", action="store_true",
                    help="read-only completeness check (allowed while the run is alive); writes nothing")
    a = ap.parse_args(argv)
    if a.check_only:
        res = check(Path(a.root) / a.phase, a.models, a.envs, a.target, a.cap_mult)
        print(json.dumps({"cells": res["cells"], "unforkable": res["unforkable"]}, indent=1))
        print(f"{'COMPLETE' if not res['problems'] else 'INCOMPLETE'} ({len(res['problems'])} items)"
              + ("".join("\n  " + x for x in res["problems"][:60])))
        return 1 if res["problems"] else 0
    if not a.skip_process_check:
        lp = live_processes()
        if lp:
            print("refusing: R2 processes are still alive:\n  " + "\n  ".join(lp[:10]))
            return 2
    base = Path(a.root) / a.phase
    res = check(base, a.models, a.envs, a.target, a.cap_mult)
    print(json.dumps({"cells": res["cells"], "unforkable": res["unforkable"]}, indent=1))
    if res["problems"]:
        print(f"INCOMPLETE ({len(res['problems'])} items):\n  " + "\n  ".join(res["problems"][:60]))
        if not a.force:
            return 1
    flag = base / f".{a.phase}_done"
    if not flag.exists():
        flag.write_text(time.strftime("%Y-%m-%d %H:%M:%S") + " (confirm_finish.py)"
                        + (" FORCED, incomplete" if res["problems"] else "") + "\n")
        print("wrote", flag)
    else:
        print("flag already present:", flag)
    print(json.dumps(dedupe(base / "attempts.jsonl"), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
