# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice's ID, customer, outstanding balance in cents, and due date. It also provides readable string and representation formats.

`billing/fees.py` implements the late-fee calculation from the billing contract, including the grace period, upward cent rounding, and fee cap.

`billing/utils.py` contains helpers for formatting cents, measuring date differences, parsing ISO dates, and constructing an `Invoice` from a row dictionary.
