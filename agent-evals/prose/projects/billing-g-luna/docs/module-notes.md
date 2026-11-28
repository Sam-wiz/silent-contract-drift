# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and `late_fee` calculation.

`billing/fees.py` implements the late-fee rule in `docs/SPEC.md`, including the grace period, upward cent rounding, and fee cap.

`billing/models.py` defines the `Invoice` dataclass with its identifier, customer, balance in cents, and due date, along with readable string representations.

`billing/utils.py` provides money formatting, date-difference and date-parsing helpers, and conversion of input rows into `Invoice` objects.
