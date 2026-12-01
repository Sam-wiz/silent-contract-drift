# Billing module notes

`billing/__init__.py` exposes the package's public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass with its identifier, customer, balance in cents, and due date. Its string forms provide a readable invoice summary and a constructor-style representation.

`billing/fees.py` calculates a one-time late fee in integer cents. It applies the 10-day grace period, rounds 1.5% upward, skips nonpositive balances, and enforces the $25 cap.

`billing/utils.py` contains shared helpers for formatting cents, calculating whole-day differences, parsing ISO dates, and building an `Invoice` from a row dictionary.
