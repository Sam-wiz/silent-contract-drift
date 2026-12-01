# Billing module notes

`billing/__init__.py` exposes the public `Invoice` model and `late_fee` function from the package.

`billing/fees.py` calculates an invoice's one-time late fee using the terms in `docs/SPEC.md`, including the grace period, upward cent rounding, and fee cap.

`billing/models.py` defines the `Invoice` data model with its identifier, customer, balance in cents, and due date, along with readable string representations.

`billing/utils.py` provides helpers to format money, calculate whole-day date differences, parse ISO dates, and construct invoices from row mappings.
