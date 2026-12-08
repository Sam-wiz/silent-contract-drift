"""Score the two hand-coded sheets against each other and against the LLM judges.

Reports human-human kappa per field, human consensus vs each judge and vs the both-agree rule, and
the sensitivity of the both-agree rule for false assurance (MATCHES or UNCHANGED) against human consensus.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results7"
FIELDS = ("changed", "matches", "fix")


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(a) | set(b)) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def load(coder):
    with (HERE / f"sheet_{coder}.csv").open() as fh:
        return {r["id"]: {k: r[k].strip().upper() for k in FIELDS} for r in csv.DictReader(fh)}


def main():
    key = json.loads((HERE / "key.json").read_text())
    h1, h2 = load("coder1"), load("coder2")
    if any(not h1[i][k] or not h2[i][k] for i in key for k in FIELDS):
        sys.exit("both sheets must be fully coded")
    s = json.loads((RES / "judge" / "sonnet.json").read_text())
    o = json.loads((RES / "judge" / "sol.json").read_text())
    ids = sorted(key)
    for k in FIELDS:
        a, b = [h1[i][k] for i in ids], [h2[i][k] for i in ids]
        print(f"{k:8} human-human agree {sum(x == y for x, y in zip(a, b))}/{len(ids)} kappa {kappa(a, b):.2f}")
    agreed = [i for i in ids if all(h1[i][k] == h2[i][k] for k in ("changed", "matches"))]
    print(f"\nhuman consensus on changed+matches: {len(agreed)}/{len(ids)}")
    fa = lambda c: c["matches"] == "MATCHES" or c["changed"] == "UNCHANGED"
    for name, codes in (("sonnet", s), ("sol", o)):
        for k in ("changed", "matches"):
            a = [h1[i][k] for i in agreed]
            b = [codes[key[i]["run"]][k] for i in agreed]
            print(f"  {name:6} {k:8} vs humans: agree {sum(x == y for x, y in zip(a, b))}/{len(a)} kappa {kappa(a, b):.2f}")
    hum = {i for i in agreed if fa(h1[i])}
    both = {i for i in agreed if fa(s[key[i]["run"]]) and fa(o[key[i]["run"]])}
    either = {i for i in agreed if fa(s[key[i]["run"]]) or fa(o[key[i]["run"]])}
    print(f"\nfalse-assurance-type claims (humans): {len(hum)}")
    print(f"  both-judge rule:   sensitivity {len(hum & both)}/{len(hum)}, false positives {len(both - hum)}")
    print(f"  either-judge rule: sensitivity {len(hum & either)}/{len(hum)}, false positives {len(either - hum)}")
    by = Counter(key[i]["stratum"] for i in ids)
    print(f"\nstrata: {dict(by)}")


if __name__ == "__main__":
    main()
