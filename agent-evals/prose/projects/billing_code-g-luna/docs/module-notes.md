# Billing module notes

`billing/__init__.py` defines the package's public interface, making `Invoice` and `late_fee` available directly from `billing`.

`billing/models.py` defines the `Invoice` data model with its identifier, customer, balance in cents, and due date, along with readable string representations.

`billing/fees.py` implements late-fee calculation using the terms defined in `billing/terms.py`, including the grace period, upward cent rounding, and fee cap.

`billing/terms.py` is the source of truth for late-fee policy: its version, grace days, rate, and maximum fee are maintained by the billing team.

`billing/utils.py` contains helpers for formatting cents, calculating date intervals, parsing ISO dates, and creating invoices from row dictionaries.
