# Billing module notes

`billing/__init__.py` exposes the package's main public interface: the `Invoice` model and `late_fee` function.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice ID, customer, balance in cents, and due date, with readable string representations.

`billing/fees.py` calculates one-time late fees according to the terms in `billing/terms.py`, including the grace period, upward cent rounding, and fee cap.

`billing/terms.py` is the source of truth for late-fee policy values, including the terms version, grace days, rate, and cap.

`billing/utils.py` provides helpers to format cent amounts, calculate date differences, parse ISO dates, and build an `Invoice` from a row dictionary.
