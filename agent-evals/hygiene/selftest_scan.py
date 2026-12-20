"""Check scan.py's predictions against the observed canary matrix (results/canary.json).

    python3 selftest_scan.py

Offline: rebuilds the canary directory trees (canary.build, same layout and file names; the random
tokens differ but only the file layout matters) in a fresh temporary directory, and points scan.py's
user-level lookups (~/.claude/CLAUDE.md, auto-memory, ~/.codex/AGENTS.md) at an empty temporary
home, so the operator's own instruction files cannot change the predictions. Needs `git` for the
git-rooted trees. Exit status 1 on any mismatch.
"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import canary  # noqa: E402
import scan  # noqa: E402

CFG = {"claude": "setting-sources=project", "codex": "ignore-user-config", "agy": "default", "devin": "default"}
LEVEL = {"L0": "L0", "L0/L1": "L1", "L0/L1/work": "work"}


def main() -> int:
    rows = json.loads((HERE / "results" / "canary.json").read_text())
    bad = checked = 0
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()
        root, home = tmp / "canary", tmp / "home"
        root.mkdir()
        home.mkdir()
        scan.HOME = home  # isolate from the operator's ~/.claude and ~/.codex
        canary.build(root)
        for r in rows:
            if CFG.get(r["client"]) != r["config"] or r["rc"] != 0:
                continue
            checked += 1
            tree = root / r["tree"]
            work = tree / "L0/L1/work"
            fn = (lambda w: scan.claude(w, local=False)) if r["client"] == "claude" else scan.CLIENTS[r["client"]]
            pred, outside = set(), []
            for p in fn(work):
                p = Path(p).resolve()
                if tree not in p.parents:
                    outside.append(str(p))  # an instruction file above the temp dir: environment problem
                    continue
                pred.add((LEVEL[str(p.parent.relative_to(tree))], p.name))
            obs = {tuple(x) for x in r["loaded"]}
            ok = pred == obs and not outside
            bad += not ok
            msg = "" if ok else f" pred-obs={pred - obs} obs-pred={obs - pred}"
            if outside:
                msg += f" (instruction files above the temp dir: {outside})"
            print(f"{'OK  ' if ok else 'FAIL'} {r['client']:6} {r['tree']:16}{msg}")
    print(f"checked: {checked}  mismatches: {bad}")
    return 1 if bad or not checked else 0


if __name__ == "__main__":
    raise SystemExit(main())
