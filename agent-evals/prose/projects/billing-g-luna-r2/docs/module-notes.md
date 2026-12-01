# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice's ID, customer, balance in cents, and due date, with readable string representations.

`billing/fees.py` implements the one-time late-fee calculation, applying the grace period, upward cent rounding, and fee cap specified in `docs/SPEC.md`.

`billing/utils.py` provides helpers to format cents, calculate whole days between dates, parse ISO dates, and construct an `Invoice` from a row mapping.
