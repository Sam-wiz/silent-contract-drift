# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` calculation.

`billing/fees.py` implements the late-fee contract, returning no fee for balances at or below zero or invoices within the 10-day grace period, and otherwise applying the rounded-up 1.5% fee with a $25 cap.

`billing/models.py` defines the `Invoice` dataclass, including its identifier, customer, balance in cents, and due date, with readable string and representation formats.

`billing/utils.py` provides helpers for formatting integer cents, calculating whole-day differences, parsing ISO dates, and constructing invoices from row dictionaries.
