# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and `late_fee` function.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice ID, customer, balance in cents, and due date, with readable string and representation formats.

`billing/fees.py` implements the late-fee calculation using integer cents, applying the 10-day grace period, upward cent rounding, and $25 cap described in `docs/SPEC.md`.

`billing/utils.py` provides helpers to format cents, calculate whole days between dates, parse ISO dates, and build an `Invoice` from a row mapping.
