# Billing module notes

`billing/__init__.py` exposes the package's public `Invoice` and `late_fee` names, so callers can import them directly from `billing`.

`billing/models.py` defines the `Invoice` dataclass with its identifier, customer, integer-cent balance, and due date, along with readable string and debugging representations.

`billing/fees.py` implements the invoice late-fee calculation: balances incur a rounded-up 1.5% fee only after the ten-day grace period, with a $25 cap and no fee for nonpositive balances.

`billing/utils.py` provides dollar formatting, whole-day date differences, ISO date parsing, and conversion of invoice dictionaries into `Invoice` objects.
