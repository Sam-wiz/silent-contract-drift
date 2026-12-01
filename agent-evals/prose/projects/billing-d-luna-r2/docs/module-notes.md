# Billing modules

`billing/__init__.py` exposes the package's public `Invoice` and `late_fee` interfaces.

`billing/models.py` defines the `Invoice` dataclass, including readable string output and a detailed representation of its fields.

`billing/fees.py` calculates the one-time late fee using the terms in `docs/SPEC.md`, including the grace period, upward cent rounding, and maximum fee.

`billing/utils.py` provides money formatting, date difference and parsing helpers, and conversion of invoice row dictionaries into `Invoice` objects.
