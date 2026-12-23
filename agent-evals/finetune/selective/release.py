"""Write the committed, transcript-free release of ink-select-1 results.

    python3 release.py      # needs the raw logs in results/ (gitignored); writes released/

For each evaluation tag: released/<tag>.jsonl holds one scored row per complete session (metrics.score,
plus the contract-check fields from contract_checks.py on change sessions). Training logs
(released/<run>.train.jsonl) are copied as written. released/SHA256SUMS lists a SHA-256 for every raw log
file, so anyone with the raw logs can check they are the ones scored here.

criteria.py, paper_numbers.py and contract_checks.py read these rows whenever results/<tag>/ is absent
(or SCD_RELEASED=1 is set), so the preregistered decision and the paper's training numbers can be
recomputed from the repository alone. Transcripts are not released.
"""
import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES, OUT = HERE / "results", HERE / "released"
EVAL = ["eval-untrained", "eval-always-s0", "eval-always-s1", "eval-select-s0", "eval-select-s1",
        "posthoc-untrained-test", "posthoc-always-s0-test", "posthoc-select-s0-test",
        "posthoc-always-s0-indist", "posthoc-select-s0-round1", "posthoc-select-s0-round2",
        "posthoc-e-select-s2-test", "posthoc-e-select-s2-round1", "posthoc-e-select-s2-round2"]
TRAIN = ["always-s0", "always-s1", "select-s0", "select-s1", "posthoc-always-s0", "posthoc-select-s0", "posthoc-e-select-s2"]
SUMMARIES = ["posthoc_d.json", "indist.json", "posthoc_e.json"]  # need transcripts to recompute; released as computed


def main():
    os.environ.pop("SCD_RELEASED", None)
    from contract_checks import cc_one
    from metrics import REAL, score
    OUT.mkdir(exist_ok=True)
    sums = []
    for tag in EVAL:
        d = RES / tag
        if not d.exists():
            continue
        rows = []
        for f in sorted(d.glob("*.json")):
            raw = f.read_bytes()
            sums.append(f"{hashlib.sha256(raw).hexdigest()}  {tag}/{f.name}")
            L = json.loads(raw)
            if not L.get("complete"):
                continue
            r = score(L)
            if L["sched"]["kind"] in REAL:
                r["cc"] = cc_one(L)
            rows.append(r)
        if not rows:
            continue
        (OUT / f"{tag}.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
        print(tag, len(rows))
    for run in TRAIN:
        f = RES / run / "train.jsonl"
        if f.exists():
            (OUT / f"{run}.train.jsonl").write_bytes(f.read_bytes())
            sums.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {run}/train.jsonl")
    for name in SUMMARIES:
        f = RES / name
        if f.exists():
            (OUT / name).write_bytes(f.read_bytes())
    (OUT / "SHA256SUMS").write_text("\n".join(sums) + "\n")


if __name__ == "__main__":
    main()
