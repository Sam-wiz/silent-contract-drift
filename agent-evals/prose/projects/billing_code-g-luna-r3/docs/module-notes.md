# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` function.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice's identifier, customer, outstanding balance in cents, and due date. It also provides readable string and representation forms.

`billing/fees.py` implements the late-fee calculation using the billing terms, including the grace period, percentage rate, rounding rule, and fee cap.

`billing/terms.py` is the source of truth for late-fee policy. It records the terms version and the numeric values used by the implementation.

`billing/utils.py` contains shared helpers for formatting cents, calculating date differences, parsing ISO dates, and constructing invoices from row dictionaries.
