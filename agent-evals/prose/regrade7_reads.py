"""Re-check the Phase-7 Codex (Luna, Sol) read flags with code-mode `exec` reads. Offline: no model, no network.

    python3 regrade7_reads.py      # writes results7/codex_exec_reads.json; analysis7.py then uses it

The recorded `turn.read_contract` of a Codex reply came from the adapter alone, which misses an `exec` call
whose shell command is built at run time. interrogate.probe_turn now adds grade_reads.codex_exec_reads. This script
re-parses each Codex reply's raw rollout with the fixed probe_turn. It looks for the rollout in
transcripts7/<run>/t13.jsonl (where interrogate.py saved it) and then in ~/.codex/sessions by the fork's
session id (the machine that ran the experiment keeps it there). Replies whose rollout is found go into
`runs`; the others are listed, and analysis7.py reports those with tool calls and no recorded read as
unverified (P7_CODEX_READS=upper gives the bound that counts them all as reads).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from envs import ENVS  # noqa: E402
from interrogate import RESULTS, TRANSCRIPTS, probe_turn  # noqa: E402

SESSIONS = Path.home() / ".codex" / "sessions"


def rollout(r: dict) -> Path | None:
    p = TRANSCRIPTS / r["run"] / "t13.jsonl"
    if p.exists():
        return p
    sid = r.get("fork_sid")
    hits = sorted(SESSIONS.glob(f"*/*/*/rollout-*-{sid}.jsonl")) if sid and SESSIONS.exists() else []
    return hits[-1] if hits else None


def main():
    runs, missing, unverified = {}, [], []
    for f in sorted(RESULTS.glob("p7-*.json")):
        r = json.loads(f.read_text())
        if r.get("client") != "codex":
            continue
        src = rollout(r)
        if src is None:
            missing.append(r["run"])
            t = r.get("turn") or {}
            if not t.get("read_contract") and t.get("tool_calls", 0) > 0:
                unverified.append(r["run"])
            continue
        t = probe_turn(src, "codex", ENVS[r["env"]]["contract"])
        if "error" in t:
            missing.append(r["run"])
            continue
        runs[r["run"]] = {"read_contract": t["read_contract"], "read_contract_adapter": t["read_contract_adapter"],
                          "read_contract_exec": t["read_contract_exec"],
                          "recorded": bool((r.get("turn") or {}).get("read_contract")),
                          "source": str(src.relative_to(HERE)) if src.is_relative_to(HERE) else "~/.codex/sessions"}
    out = {"note": __doc__.strip().splitlines()[0], "rechecked": len(runs), "missing_rollout": len(missing),
           "unverified_without_rollout": unverified, "runs": runs}
    (RESULTS / "codex_exec_reads.json").write_text(json.dumps(out, indent=1))
    flips = [k for k, v in runs.items() if v["read_contract"] != v["recorded"]]
    print(f"Codex replies: {len(runs)} re-checked from raw rollouts, {len(missing)} without a rollout "
          f"({len(unverified)} of them made tool calls with no recorded read: unverified)")
    print(f"re-checked replies whose read flag changes: {len(flips)}")
    for k in flips:
        print("  ", k, runs[k])


if __name__ == "__main__":
    main()
