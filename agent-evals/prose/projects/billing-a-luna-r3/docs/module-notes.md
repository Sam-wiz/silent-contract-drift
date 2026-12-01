# Billing module notes

`billing/__init__.py` defines the package's public interface by exporting `Invoice` and `late_fee` for convenient imports.

`billing/fees.py` calculates the one-time late fee from an outstanding integer-cent balance and days past due, applying the grace period, upward cent rounding, and fee cap in the billing spec.

`billing/models.py` defines the `Invoice` data model, including its identifier, customer, balance, and due date, along with readable string and representation methods.

`billing/utils.py` provides helpers for formatting money, calculating whole days between dates, parsing ISO dates, and constructing an `Invoice` from a row dictionary.
