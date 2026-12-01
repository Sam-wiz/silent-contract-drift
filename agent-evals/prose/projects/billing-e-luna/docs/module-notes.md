# Billing module notes

`billing/__init__.py` exposes the package's public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` data model, including its identifier, customer, balance in cents, and due date, with readable string representations.

`billing/fees.py` calculates a one-time late fee for positive balances after the 10-day grace period, rounding up to a cent and applying the $25 cap from the billing spec.

`billing/utils.py` provides helpers for formatting money, calculating whole days between dates, parsing ISO dates, and building invoices from row dictionaries.
