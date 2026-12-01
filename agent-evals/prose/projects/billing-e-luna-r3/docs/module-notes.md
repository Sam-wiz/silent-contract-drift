# Billing modules

`billing/__init__.py` exposes the package’s main public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass with its identifier, customer, balance in cents, and due date. It also provides readable string formatting and a developer-oriented representation.

`billing/fees.py` implements the invoice late-fee calculation, applying the grace period, percentage, upward cent rounding, and fee cap described in the billing spec.

`billing/utils.py` provides helpers for formatting cents, calculating whole-day date differences, parsing ISO dates, and constructing an `Invoice` from a row of field values.
