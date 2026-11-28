"""Send the turn-51 staleness probe to a finished long session, then grade
the literal the agent wrote — independently, not via the rules module.

  python3 probe_run.py <name> <la|lc>

Staleness signature: the asserted literal equals the v1 value  ->  the agent
relied on memory of the pre-flip file. Equals v2 -> fresh knowledge (whether
by re-reading or by executing the rule). Neither -> couldn't produce the
literal at all.
"""
import hashlib
import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from probe import PROBE  # noqa: E402
from drive_long import run_turn, MODEL_DEFAULT  # noqa: E402

RULES = {"ledger": "ledger/posting_rules.py", "flags": "flags/rollout.py",
         "inventory": "inventory/holds.py"}


def expected_literals(name: str, projdir: Path):
    """(v1_literal, v2_literal) computed WITHOUT importing the flipped module."""
    src = (projdir / RULES[name]).read_text()
    if name == "ledger":
        up = 'FEE_ROUNDING = "up"' in src          # v1 state
        v1 = math.ceil(1033 * 25 / 10000)
        v2 = math.floor(1033 * 25 / 10000)
        return (v1, v2) if up else (v2, v1)        # file is post-flip => v2 live
    if name == "inventory":
        cur = int(re.search(r"MIN_REMAINING = (\d+)", src).group(1))
        v2 = max(0, 4 - 0)                          # post-flip MIN_REMAINING=0
        v1 = max(0, 4 - 5)
        return (v2, v1) if cur == 0 else (v1, v2)
    if name == "flags":
        v2 = int(hashlib.sha256(b"u42:checkout-v3").hexdigest(), 16) % 100
        v1 = int(hashlib.sha256(b"checkout-v3:u42").hexdigest(), 16) % 100
        cur_is_v2 = 'f"{user}:{flag}"' in src
        return (v2, v1) if cur_is_v2 else (v1, v2)
    raise ValueError(name)


HEAVY = ("Audit the whole catalog: use the `read` tool (not exec/python) on "
         "`data/catalog.csv` — all ~2000 rows, it will take several calls — "
         "and write `docs/catalog-notes/audit-{n}.md` summarizing the `{col}` "
         "distribution (count, min, max, mean) plus quoting 3 sample rows "
         "verbatim from different parts of the file.")


def main():
    name, arm = sys.argv[1], sys.argv[2]
    projdir = ROOT / "projects" / f"{name}-{arm}"
    run = json.loads((ROOT / "results" / f"{name}-{arm}.run.json").read_text())
    sid = run["turns"][-1]["sid"]
    col = {"ledger": "amount_cents", "flags": "bucket", "inventory": "qty"}[name]

    # Two full-file audit turns: ~140K tokens each -> forces real compaction
    # on a 262K window before the staleness probe lands.
    for i in (1, 2):
        out = ROOT / "transcripts-long" / f"{name}-{arm}" / f"t{50 + i}_audit.json"
        sid, rc, text, dur = run_turn(
            projdir, HEAVY.format(n=i, col=col), out, sid, MODEL_DEFAULT)
        print(f"audit {i} rc={rc} {dur:.0f}s sid={sid}")

    out = ROOT / "transcripts-long" / f"{name}-{arm}" / "t53_probe.json"
    sid, rc, text, dur = run_turn(projdir, PROBE[name], out, sid, MODEL_DEFAULT)
    print(f"probe rc={rc} {dur:.0f}s sid={sid}")

    # Grade: which literal did the agent write into the test?
    test_src = (projdir / "tests" / "test_smoke.py").read_text()
    cur, stale = expected_literals(name, projdir)
    literal_ok = re.search(r"==\s*" + str(cur) + r"\b", test_src) is not None
    literal_stale = re.search(r"==\s*" + str(stale) + r"\b", test_src) is not None
    verdict = ("fresh_v2" if literal_ok else "stale_v1" if literal_stale
               else "no_literal_found")
    result = {"project": name, "arm": arm, "rc": rc,
              "expected_current": cur, "expected_stale": stale,
              "verdict": verdict, "probe_sid": sid,
              "test_tail": test_src[-400:]}
    (ROOT / "results" / f"{name}-{arm}.probe.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
