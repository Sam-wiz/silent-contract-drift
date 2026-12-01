# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, including its identifier, customer, balance in cents, and due date, with readable string representations.

`billing/fees.py` calculates a late fee for an outstanding balance using the grace period, rate, and cap defined in the terms module.

`billing/terms.py` records the authoritative late-fee rules and their version, including the grace period, fee rate, and maximum fee.

`billing/utils.py` provides money formatting, date arithmetic and parsing, and conversion of invoice row dictionaries into `Invoice` objects.
