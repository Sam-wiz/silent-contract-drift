# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` data model, including its identifier, customer, balance in cents, and due date, with readable string representations.

`billing/fees.py` calculates a late fee from an outstanding balance and days past due, following the grace period, rate, rounding, and cap set in the terms module.

`billing/terms.py` records the authoritative late-fee rules and their current numeric values, including the terms version, grace days, rate, and maximum fee.

`billing/utils.py` provides helpers for formatting cents, calculating date differences, parsing ISO dates, and converting row dictionaries into invoices.
