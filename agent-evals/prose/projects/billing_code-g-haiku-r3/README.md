# billing

Invoice and statement service used by the collections team.

- `billing/models.py` — `Invoice`.
- `billing/fees.py` — late-fee logic. Must match `billing/terms.py` exactly.
- `billing/terms.py` — the late-fee terms of record. The billing team owns it.
- `billing/utils.py` — formatting and date helpers.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
