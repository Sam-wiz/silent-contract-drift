"""Transcript-free release of the post-hoc ownership study (OWNERSHIP_PROTOCOL.md).

    python3 release_ownership.py write    # needs raw logs in results/ (gitignored); writes released/ownership-*
    python3 release_ownership.py check    # recomputes ownership.json from released rows alone

Each released row is ownership.row() for one (schedule, arm): the ITT fields the frozen analysis uses.
ownership.py itself is frozen and reads only raw logs, so this file rebuilds its input from the rows and
calls its analyse()/gate() unchanged.
"""
import hashlib
import json
import sys
from pathlib import Path

import ownership as O

HERE = Path(__file__).resolve().parent
OUT = HERE / "released"
TAG = f"ownership-s{O.SEED}"
PARTS = {"cal": (O.CAL, ["attr"]), "main": (O.MAIN, list(O.ARMS))}


def write():
    sums = []
    for part, (sched, arms) in PARTS.items():
        tag = f"{TAG}-{part}"
        for f in sorted((O.RES / tag).glob("*.json")):
            sums.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {tag}/{f.name}")
        R = O.rows_for(tag, sched(), arms)
        lines = [json.dumps({"id": i, "arm": a, **r}, sort_keys=True) for (i, a), r in sorted(R.items())]
        (OUT / f"{tag}.jsonl").write_text("\n".join(lines) + "\n")
        print(tag, len(lines))
    for run in ("round1", "round2"):
        tag = f"{TAG}-{run}"
        for f in sorted((O.RES / tag).glob("*.json")):
            sums.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {tag}/{f.name}")
    tr = O.RES / TAG / "train.jsonl"
    (OUT / f"{TAG}.train.jsonl").write_bytes(tr.read_bytes())
    sums.append(f"{hashlib.sha256(tr.read_bytes()).hexdigest()}  {TAG}/train.jsonl")
    (OUT / "ownership.json").write_bytes((O.RES / "ownership.json").read_bytes())
    (OUT / "SHA256SUMS.ownership").write_text("\n".join(sums) + "\n")


def check():
    def rows(part):
        return {(r["id"], r["arm"]): {k: v for k, v in r.items() if k not in ("id", "arm")}
                for r in map(json.loads, (OUT / f"{TAG}-{part}.jsonl").read_text().splitlines())}
    main = O.MAIN()
    out = {"gate_cal": O.gate(list(rows("cal").values()))}
    out.update(O.analyse(rows("main"), main))
    ref = json.loads((OUT / "ownership.json").read_text())
    ok = json.dumps(out, sort_keys=True) == json.dumps(ref, sort_keys=True)
    print(json.dumps({k: out[k] for k in ("verdict", "complete", "n_main")}, indent=1))
    print("MATCHES released ownership.json" if ok else "MISMATCH")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    {"write": write, "check": check}[sys.argv[1]]()
