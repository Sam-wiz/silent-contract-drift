# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` function.

`billing/models.py` defines the `Invoice` data model, including its identifier, customer, integer-cent balance, and due date. It also provides readable string and debug representations.

`billing/fees.py` calculates invoice late fees according to the contract in `docs/SPEC.md`, including the grace period, upward cent rounding, and maximum fee.

`billing/utils.py` provides helpers to format cents, calculate whole-day differences, parse ISO dates, and construct an `Invoice` from a row dictionary.
