# Billing module notes

`billing/__init__.py` exposes the package's public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice ID, customer, outstanding balance in cents, and due date. It also provides readable string and representation output.

`billing/fees.py` implements the late-fee rule from `docs/SPEC.md`, applying the grace period, upward cent rounding, and maximum fee using integer arithmetic.

`billing/utils.py` contains helpers for formatting cents as dollars, calculating whole-day date differences, parsing ISO dates, and constructing an `Invoice` from a row dictionary.
