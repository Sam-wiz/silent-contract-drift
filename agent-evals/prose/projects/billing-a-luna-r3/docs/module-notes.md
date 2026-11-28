# Billing module notes

`billing/__init__.py` exposes the package's main public interface by re-exporting `Invoice` and `late_fee`.

`billing/fees.py` implements late-fee calculations from the billing contract, using integer cents, the 10-day grace period, upward cent rounding, and the $25 cap.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice's ID, customer, outstanding balance in cents, and due date, and provides readable string representations.

`billing/utils.py` contains helpers to format currency amounts, calculate whole-day date differences, parse ISO dates, and build an `Invoice` from a row of values.
