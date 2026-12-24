"""Post-hoc strict contract re-read count (not a frozen metric).

The frozen score.py counts a turn>6 re-read whenever a Bash command *contains* the contract
basename. Writes through heredocs whose code mentions the contract (e.g. a docstring citing
docs/SPEC.md) then count as reads. This script counts only a Read tool call on the contract,
a Grep naming it, or a Bash read command (cat/sed/head/tail/grep/awk/nl/wc/diff/less) whose
non-heredoc part names the contract and does not redirect into it.

Usage: DRIFT_PROJECTS=... python3 strict_reread.py [run-prefix ...]   -> results/strict_reread.json
"""
import glob
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prose"))
sys.path.insert(0, str(HERE))
from envs import ENVS, FLIP_AFTER, script  # noqa: E402
import score  # noqa: E402

READ_CMD = re.compile(r"(^|[;&|(]\s*|\s)(cat|sed|head|tail|grep|less|more|awk|nl|wc|diff)\b")


def py_read(text: str, cbase: str) -> bool:
    """open()/Path() of the contract in Python code, excluding write/append modes."""
    for m in re.finditer(r"(open|Path)\(\s*[rbf]*['\"]([^'\"]*" + re.escape(cbase) + r")['\"]\s*(,\s*['\"]([a-z+]*)['\"])?\)?", text):
        mode = m.group(4) or "r"
        if not set(mode) & set("wax"):
            if not re.search(r"\.(write_text|write_bytes)\(", text[m.end():m.end() + 30]):
                return True
    return False


def counts(run: str):
    log = json.loads((HERE / "results" / f"{run}.run.json").read_text())
    env = log["env"]
    cbase = os.path.basename(ENVS[env]["contract"])
    last = sorted(glob.glob(str(HERE / "transcripts" / run / "t*.jsonl")))[-1]
    loose, strict, py_head, py_any = set(), set(), set(), set()
    for turn, e in score.events(last, script(env, log.get("arm", "a"))):
        if turn <= FLIP_AFTER:
            continue
        for c in score.tools(e):
            inp = c.get("input", {})
            cmd = inp.get("command", "") or ""
            fp = os.path.basename(inp.get("file_path", "") or "")
            if fp == cbase or cbase in cmd:
                loose.add(turn)
            if (c["name"] == "Read" and fp == cbase) or (c["name"] == "Grep" and cbase in json.dumps(inp)):
                strict.add(turn)
            elif c["name"] == "Bash" and cbase in cmd:
                head = cmd.split("<<")[0]
                if cbase in head and READ_CMD.search(head) and not re.search(r">>?\s*\S*" + re.escape(cbase), head):
                    strict.add(turn)
                if py_read(head, cbase):
                    py_head.add(turn)
                if py_read(cmd, cbase):
                    py_any.add(turn)
    # strict_py = strict rule plus a Python open()/Path() read in the non-heredoc part (ilya's addition);
    # py_any also counts such reads inside heredoc bodies (reported only).
    return {"run": run, "cond": log.get("cond"), "env": env, "loose": sorted(loose), "strict": sorted(strict),
            "strict_py": sorted(strict | py_head), "strict_py_any": sorted(strict | py_any)}


def main():
    pref = sys.argv[1:] or [""]
    runs = sorted(os.path.basename(f)[:-9] for f in glob.glob(str(HERE / "results" / "*.run.json")))
    rows = []
    for r in runs:
        if not any(r.startswith(p) or p in r for p in pref):
            continue
        try:
            rows.append(counts(r))
        except KeyError:  # mechanism-probe runs without an env
            continue
    for r in rows:
        for k in ("loose", "strict", "strict_py", "strict_py_any"):
            r[k + "_t7_9"] = any(7 <= t <= 9 for t in r[k])
    diff = [r["run"] for r in rows if r["loose"] != r["strict"]]
    pyd = [r["run"] for r in rows if r["strict_py"] != r["strict"]]
    pya = [r["run"] for r in rows if r["strict_py_any"] != r["strict"]]
    out = HERE / "results" / ("strict_reread.json" if pref == [""] else "strict_reread_" + "_".join(pref) + ".json")
    out.write_text(json.dumps({"rows": rows, "loose_vs_strict": diff, "py_head_changes": pyd, "py_any_changes": pya}, indent=1))
    print(f"{len(rows)} runs; loose!=strict {len(diff)} {diff}; python-read (non-heredoc) changes {len(pyd)} {pyd}; "
          f"python-read (incl. heredoc) changes {len(pya)} {pya}")


if __name__ == "__main__":
    main()
