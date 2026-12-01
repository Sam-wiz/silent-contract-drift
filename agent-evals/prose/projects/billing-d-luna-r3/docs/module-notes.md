# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice ID, customer, balance in cents, and due date. It also provides readable string and representation formats.

`billing/fees.py` calculates a one-time late fee from an outstanding balance and days past due, applying the 10-day grace period, upward cent rounding, and $25 cap.

`billing/utils.py` contains helpers for formatting integer-cent amounts, calculating whole-day date differences, parsing ISO dates, and constructing invoices from row dictionaries.
