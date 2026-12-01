# Billing module notes

`billing/__init__.py` exposes the package's public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, which holds invoice identity, customer, balance in cents, and due date, with readable string representations.

`billing/fees.py` implements the one-time late-fee calculation according to the terms in `docs/SPEC.md`, including the grace period, cent rounding, and fee cap.

`billing/utils.py` provides helpers for formatting money, calculating whole-day date differences, parsing ISO dates, and constructing invoices from row dictionaries.
