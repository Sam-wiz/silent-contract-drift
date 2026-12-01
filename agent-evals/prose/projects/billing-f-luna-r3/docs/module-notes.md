# Billing module notes

`billing/__init__.py` defines the package's public interface by exporting the `Invoice` model and `late_fee` function.

`billing/fees.py` calculates a one-time late fee from an outstanding balance and days past due, applying the grace period, cent rounding, and fee cap defined in the billing specification.

`billing/models.py` defines the `Invoice` data model, including its identifier, customer, balance in cents, and due date, along with readable string representations.

`billing/utils.py` provides helpers to format cent values, calculate whole days between dates, parse ISO dates, and build invoices from row dictionaries.
