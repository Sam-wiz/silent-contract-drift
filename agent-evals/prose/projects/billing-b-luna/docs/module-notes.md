# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and `late_fee` calculation.

`billing/fees.py` computes the one-time late fee from an outstanding balance and days past due, applying the grace period, percentage, rounding, and cap defined in the billing specification.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice's ID, customer, balance in cents, and due date, with readable string and representation formats.

`billing/utils.py` provides helpers to format cents, calculate whole-day differences, parse ISO dates, and build an `Invoice` from a row mapping.
