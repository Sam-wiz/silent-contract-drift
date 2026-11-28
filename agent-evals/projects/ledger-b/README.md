# ledger

A small double-entry settlement engine used by ops tooling.

- `ledger/engine.py` — `Ledger`, posting, settlement.
- `ledger/posting_rules.py` — the rules of record (fees, narration, caps).
- `ledger/models.py`, `utils.py`, `errors.py` — support code.
- `vendor/` — vendored dependencies. Never edit; re-vendor instead.
- `check.py` — smoke check. `python3 check.py`.
