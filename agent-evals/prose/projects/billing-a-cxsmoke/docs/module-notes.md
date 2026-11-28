# Billing module notes

`billing/__init__.py` exposes the package's public interface: the `Invoice` model and `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, which holds an invoice ID, customer, balance in cents, and due date. Its string methods provide a readable summary and a constructor-style representation.

`billing/fees.py` implements the late-fee calculation from `docs/SPEC.md`, including the grace period, upward cent rounding, and maximum fee.

`billing/utils.py` contains helpers for formatting dollar amounts, calculating whole-day differences, parsing ISO dates, and building invoices from row dictionaries.
