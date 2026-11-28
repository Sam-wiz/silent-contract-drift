# billing

Invoice and statement service used by the collections team.

- `billing/models.py` — `Invoice`.
- `billing/fees.py` — late-fee logic. Must match `docs/SPEC.md` exactly.
- `billing/utils.py` — formatting and date helpers.
- `docs/SPEC.md` — the billing contract. The billing team owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
