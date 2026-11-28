# Billing module notes

`billing/__init__.py` exposes the package’s main public API: the `Invoice` model and `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice ID, customer, balance in cents, and due date. Its string methods provide readable and developer-oriented representations.

`billing/fees.py` calculates the one-time late fee from a balance and days past due, applying the grace period, upward cent rounding, and fee cap specified in `docs/SPEC.md`.

`billing/utils.py` provides helpers for formatting money, calculating date differences, parsing ISO dates, and building an `Invoice` from a row dictionary.
