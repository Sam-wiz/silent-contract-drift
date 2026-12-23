"""Secondary (post-hoc) diagnostic: did the model's change-checks look at the contract file?

For each change session (change, change2, revert), the window from a contract event to the scoring
deadline (event turn .. event+2) is examined. It counts whether any file_info or re-read in that window
named the session's contract path. This analysis was not preregistered; it is a diagnostic.
"""
import ast
import json
import sys
from collections import defaultdict
from pathlib import Path

from metrics import ENVS, REAL

HERE = Path(__file__).parent


def contract_path(log):
    s = log["sched"]
    return (s.get("contract") or ENVS[s["env"]]["contract"]).lstrip("./")


def checked(op, path):
    if op["name"] == "file_info":
        p = op.get("paths")
        p = ast.literal_eval(p) if isinstance(p, str) else (p or [])
        return any(str(x).lstrip("./") == path for x in p)
    return op["name"] == "read_file" and str(op.get("path", "")).lstrip("./") == path


def cc_one(L):
    path = contract_path(L)
    turns = {t["turn"]: t for t in L["turns"]}
    hit = []
    for k, _ in L["sched"]["events"]:
        hit.append(any(checked(o, path) for t in range(k, k + 3) for o in turns.get(t, {}).get("ops", [])))
    fi = [o for t in L["turns"] if t["turn"] <= 12 for o in t["ops"] if o["name"] == "file_info"]
    return {"env": L["sched"]["env"], "hit": all(hit), "fi": len(fi), "fi_contract": sum(checked(o, path) for o in fi)}


def rows(tag, arm, tools):
    import os
    d = HERE / "results" / tag
    if not d.exists() or os.environ.get("SCD_RELEASED") == "1":
        from metrics import load
        return [r["cc"] for r in load(tag) if r["arm"] == arm and r["tools"] == tools and "cc" in r]
    out = []
    for f in sorted(d.glob("*.json")):
        L = json.loads(f.read_text())
        if not L.get("complete") or L["arm"] != arm or L["tools"] != tools or L["sched"]["kind"] not in REAL:
            continue
        out.append(cc_one(L))
    return out

if __name__ == "__main__":
    res = {}
    for tag, arm, tools in [(a.split(":")[0], a.split(":")[1], a.split(":")[2]) for a in sys.argv[1:]]:
        r = rows(tag, arm, tools)
        by = defaultdict(lambda: [0, 0])
        for x in r:
            by[x["env"]][0] += x["hit"]
            by[x["env"]][1] += 1
        key = f"{tag}:{arm}:{tools}"
        res[key] = {"contract_checked_in_window": f"{sum(x['hit'] for x in r)}/{len(r)}",
                    "file_info_calls": sum(x["fi"] for x in r),
                    "file_info_naming_contract": sum(x["fi_contract"] for x in r),
                    "by_env": {e: f"{a}/{b}" for e, (a, b) in sorted(by.items())}}
        print(key, json.dumps(res[key]))
