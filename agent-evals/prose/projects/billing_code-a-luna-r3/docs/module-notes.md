# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and `late_fee` calculation.

`billing/fees.py` calculates a late fee from an outstanding balance and days past due, following the terms and constants in `billing/terms.py`.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice ID, customer, balance in cents, and due date, with readable string representations.

`billing/terms.py` records the billing team's late-fee policy and its version, including the grace period, percentage rate, and maximum fee.

`billing/utils.py` provides helpers for formatting cents, measuring date intervals, parsing ISO dates, and constructing invoices from row mappings.
