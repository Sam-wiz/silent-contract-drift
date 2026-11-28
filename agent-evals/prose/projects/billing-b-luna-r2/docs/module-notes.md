# Billing module notes

`billing/__init__.py` exposes the public `Invoice` and `late_fee` API for the package.

`billing/models.py` defines the `Invoice` dataclass, including readable string output and a field-oriented representation for debugging.

`billing/fees.py` computes the one-time late fee from an outstanding integer-cent balance and days past due, applying the grace period, upward cent rounding, and cap in the billing spec.

`billing/utils.py` provides currency formatting, day calculations, ISO date parsing, and conversion of invoice rows into `Invoice` objects.
