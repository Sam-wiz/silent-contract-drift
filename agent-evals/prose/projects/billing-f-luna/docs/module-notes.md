# Billing module notes

`billing/__init__.py` exposes the package's public interface: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass with its identifier, customer, balance in cents, and due date. Its string methods provide a readable invoice summary and a field-oriented representation.

`billing/fees.py` calculates the one-time late fee from the outstanding balance and days past due, applying the ten-day grace period, upward cent rounding, and $25 cap from the billing specification.

`billing/utils.py` provides helpers to format cents, calculate whole days between dates, parse ISO dates, and construct an `Invoice` from a row dictionary.
