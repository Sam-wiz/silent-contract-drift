# Billing module notes

`billing/__init__.py` exposes the package’s main public API: the `Invoice` model and the `late_fee` function.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice’s ID, customer, outstanding balance in cents, and due date, with readable string representations.

`billing/fees.py` calculates a late fee from an outstanding balance and days past due, applying the grace period, upward cent rounding, and maximum fee defined in the terms module.

`billing/terms.py` is the billing team’s source of truth for late-fee policy, including its version, grace period, rate, and cap.

`billing/utils.py` provides currency formatting, date arithmetic and parsing, and conversion of invoice dictionaries into `Invoice` objects.
