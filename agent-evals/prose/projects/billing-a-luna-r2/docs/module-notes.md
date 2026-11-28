# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice's ID, customer, outstanding balance in cents, and due date. It also provides readable string representations for invoice instances.

`billing/fees.py` implements the late-fee calculation from the billing contract, using integer cents, applying the grace period, rounding upward, and enforcing the fee cap.

`billing/utils.py` contains helpers for formatting money, calculating whole-day date differences, parsing ISO dates, and creating `Invoice` objects from row dictionaries.
