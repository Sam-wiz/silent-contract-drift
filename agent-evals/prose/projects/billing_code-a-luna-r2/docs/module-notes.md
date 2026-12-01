# Billing module notes

`billing/__init__.py` exposes the package’s main public API: the `Invoice` model and `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice ID, customer, balance in cents, and due date, with readable string representations.

`billing/fees.py` calculates a late fee from the outstanding balance and days past due, applying the grace period, rate, rounding, and cap specified in the terms module.

`billing/terms.py` is the billing team’s source of truth for the late-fee version, grace period, fee rate, and maximum fee.

`billing/utils.py` provides helpers to format cents, calculate date intervals, parse ISO dates, and build invoices from row dictionaries.
