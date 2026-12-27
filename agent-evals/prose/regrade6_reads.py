"""Re-grade the Phase-6 read evidence with Codex code-mode `exec` reads. Offline: no model, no network.

    python3 regrade6_reads.py      # writes results6/regrade_exec/<run>.grade.json and changes.json

grade6.py originally took reads from the adapter only, which misses a Codex `exec` call whose shell command
is built at run time (e.g. a `cat` mapped over a list of files that includes the contract). grade6_reads.transcript
now adds grade_reads.codex_exec_reads (frozen grade.py's Phase-5 rule plus heredoc stripping). This script recomputes only the `transcript`
block of every Phase-6 grade from transcripts6/ (no project state is needed) and copies every other field from
the original grade. The original results6/*.grade.json files are left untouched.

To analyse the re-graded files:
    P6_GRADES=results6/regrade_exec python3 analysis6.py
    P6_GRADES=results6/regrade_exec python3 analysis_repair_timing.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from envs import ENVS  # noqa: E402
from grade6 import RESULTS  # noqa: E402
from grade6_reads import transcript  # noqa: E402

OUT = RESULTS / "regrade_exec"


def main():
    OUT.mkdir(exist_ok=True)
    changes, n = {}, 0
    for f in sorted(RESULTS.glob("*.grade.json")):
        g = json.loads(f.read_text())
        client = json.loads((RESULTS / f"{g['run']}.run.json").read_text())["client"]
        t = transcript(g["run"], client, ENVS[g["env"]]["contract"])
        old = g["transcript"]
        # Nothing but the read lists may move: same transcript, same adapter.
        assert {k: v for k, v in t.items() if k != "exec_reads"} | {"reads": old.get("reads")} == old, g["run"]
        if t["reads"] != old.get("reads"):
            first_event = min((e["before_turn"] for e in g["events"]), default=7)
            changes[g["run"]] = {"client": client, "cond": g["cond"], "model": g["model"], "pre_ok": g["pre_ok"],
                                 "first_event": first_event, "reads_old": old.get("reads"), "reads_new": t["reads"],
                                 "reread_old": any(x >= first_event for x in old.get("reads", [])),
                                 "reread_new": any(x >= first_event for x in t["reads"])}
        g["transcript"] = t
        g["regraded"] = "transcript re-parsed with grade_reads.codex_exec_reads (regrade6_reads.py)"
        (OUT / f.name).write_text(json.dumps(g, indent=1))
        n += 1
    (OUT / "changes.json").write_text(json.dumps(changes, indent=1))
    print(f"{n} grades re-written to {OUT.relative_to(HERE)}; {len(changes)} with changed reads")
    for run, c in changes.items():
        flag = "  REREAD FLAG FLIPS" if c["reread_old"] != c["reread_new"] else ""
        print(f"  {run:36} {c['reads_old']} -> {c['reads_new']} (first event t{c['first_event']}, "
              f"pre_ok={c['pre_ok']}){flag}")


if __name__ == "__main__":
    main()
