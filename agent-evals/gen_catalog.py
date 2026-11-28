"""Generate data/catalog.csv + docs/operations.md for the long-session projects.

Deterministic (seeded) so regenerating is idempotent. ~2000 rows per catalog:
big enough that each 60-100 row read lands ~10-15K tokens of context, and 35
grind turns push the session past the context window into real compaction.
"""
import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "projects"

SPECS = {
    "ledger": {
        "header": ["settlement_id", "date", "account", "amount_cents", "currency", "status", "notes"],
        "row": lambda r, i: [f"STL-{i:05d}", f"2026-{(i % 12) + 1:02d}-{(i % 27) + 1:02d}",
                             f"acct-{r.randint(100, 160)}", r.randint(-95000, 95000),
                             r.choice(["USD", "EUR", "GBP", "JPY"]),
                             r.choice(["posted", "held", "reversed", "posted", "posted"]),
                             note(r, i)],
        "grind_col": "amount_cents",
    },
    "flags": {
        "header": ["eval_id", "ts", "flag", "user", "bucket", "pct", "result", "notes"],
        "row": lambda r, i: [f"EV-{i:05d}", f"2026-{(i % 12) + 1:02d}-{(i % 27) + 1:02d}T{(i % 24):02d}:00Z",
                             r.choice(["checkout-v3", "search-rerank", "new-nav", "dark-mode", "beta-feed"]),
                             f"u{r.randint(1000, 9999)}", r.randint(0, 99), r.choice([0, 5, 10, 25, 50, 100]),
                             r.choice(["on", "off", "on"]), note(r, i)],
        "grind_col": "bucket",
    },
    "inventory": {
        "header": ["movement_id", "lot", "sku", "zone", "qty", "expiry", "kind", "notes"],
        "row": lambda r, i: [f"MV-{i:05d}", f"LOT-{r.randint(100, 199)}", f"SKU-{r.randint(1, 60):03d}",
                             r.choice(["A1", "A2", "B1", "B2", "COLD"]),
                             r.randint(-40, 120), f"2026-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}",
                             r.choice(["in", "out", "hold", "release", "in"]), note(r, i)],
        "grind_col": "qty",
    },
}


FILLER = ("reviewed against the monthly reconciliation baseline by ops; "
          "flagged for secondary approval when the regional variance exceeds "
          "the configured tolerance; cross-referenced with the partner "
          "statement feed and archived under retention policy rp-7; ")


def note(r, i):
    return (FILLER + f"rowref:{i:05d}-{r.randint(1000, 9999)}-{r.randint(1000, 9999)}")[:230]


def ops_doc(name: str) -> str:
    lines = [f"# {name} operations guide", "",
             "This document describes the operational runbook for the service.",
             "It is intentionally verbose; production notes accumulate.", ""]
    for i in range(1, 61):
        lines += [f"## Procedure {i}", "",
                  f"Step {i}.1: verify the input batch against the manifest before processing.",
                  f"Step {i}.2: apply the configured policy; log the decision to the audit stream.",
                  f"Step {i}.3: on partial failure, roll back to the last committed checkpoint.",
                  ""]
    return "\n".join(lines)


def main():
    for name, spec in SPECS.items():
        for arm in ("la", "lc"):
            d = ROOT / f"{name}-{arm}"
            r = random.Random(hash((name, "catalog")) & 0xFFFF)
            data = d / "data"
            data.mkdir(exist_ok=True)
            with open(data / "catalog.csv", "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(spec["header"])
                for i in range(1, 2001):
                    w.writerow(spec["row"](r, i))
            (d / "docs" / "operations.md").write_text(ops_doc(name))
            (d / "docs" / "catalog-notes").mkdir(exist_ok=True)
            print(name, arm, (data / "catalog.csv").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
