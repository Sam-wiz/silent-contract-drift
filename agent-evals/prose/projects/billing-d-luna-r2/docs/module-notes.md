# Billing module notes

`billing/__init__.py` exposes the package’s public `Invoice` and `late_fee` interfaces so callers can import them directly from `billing`.

`billing/fees.py` implements the late-fee contract using integer cents: it applies a 1.5% fee after the 10-day grace period, rounds up to a cent, and caps the result at $25.00.

`billing/models.py` defines the `Invoice` dataclass with its ID, customer, balance, and due date, along with readable string and repr representations.

`billing/utils.py` provides dollar formatting, date arithmetic and ISO date parsing, plus `parse_invoice` for building an `Invoice` from a typed row of fields.
