# Billing module notes

`billing/__init__.py` exposes the package's public `Invoice` and `late_fee` APIs.

`billing/fees.py` calculates one-time late fees from the terms constants, applying the grace period, ceiling rounding, and maximum cap.

`billing/models.py` defines the `Invoice` dataclass with its identifier, customer, balance in cents, and due date, plus readable string representations.

`billing/terms.py` is the billing team's source of truth for the late-fee terms, including the grace period, fee rate, and cap.

`billing/utils.py` provides dollar formatting, date-difference and date-parsing helpers, and conversion of row dictionaries into `Invoice` instances.
