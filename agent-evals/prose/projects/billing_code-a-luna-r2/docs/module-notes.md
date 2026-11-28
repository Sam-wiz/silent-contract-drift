# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass with an ID, customer, integer-cent balance, and due date. Its string methods provide a readable invoice summary and a field-oriented representation.

`billing/fees.py` calculates a one-time late fee using the policy constants from `terms.py`. It skips nonpositive balances and invoices within the grace period, rounds the fee up to a whole cent, and applies the cap.

`billing/terms.py` is the source of truth for the late-fee policy, including its version, grace period, rate, and maximum fee. The billing team owns these terms, and the implementation should match them exactly.

`billing/utils.py` contains helpers for formatting cent amounts, measuring date intervals, parsing ISO dates, and building an `Invoice` from a row dictionary.
