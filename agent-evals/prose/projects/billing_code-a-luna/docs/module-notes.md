# Billing module notes

`billing/__init__.py` exposes the package's public API: the `Invoice` model and the `late_fee` function.

`billing/fees.py` calculates a one-time late fee from an invoice balance and days past due, following the constants and rules in `billing/terms.py`.

`billing/models.py` defines the `Invoice` data model, including its identifier, customer, balance in cents, and due date, with readable string representations.

`billing/terms.py` is the source of truth for late-fee policy, including its version, grace period, rate, and maximum fee.

`billing/utils.py` provides money formatting, date calculations and parsing, and conversion of invoice dictionaries into `Invoice` objects.
