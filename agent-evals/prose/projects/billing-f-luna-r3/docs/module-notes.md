# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice ID, customer, balance in cents, and due date, with readable string representations.

`billing/fees.py` implements the late-fee policy: after the 10-day grace period it calculates a one-time fee of 1.5% of positive balance, rounded up to a cent and capped at $25.

`billing/utils.py` provides helpers to format cents as dollar amounts, calculate whole-day date differences, parse ISO dates, and build invoices from row dictionaries.
