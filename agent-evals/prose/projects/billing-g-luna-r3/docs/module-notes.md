# Billing module notes

`billing/__init__.py` exposes the package's main public interface: the `Invoice` model and the `late_fee` function.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice's identifier, customer, balance in cents, and due date, and provides readable string representations.

`billing/fees.py` implements the invoice late-fee calculation, including the grace period, upward cent rounding, and maximum fee specified in `docs/SPEC.md`.

`billing/utils.py` contains helpers for formatting amounts, calculating whole-day differences, parsing ISO dates, and building an `Invoice` from a row dictionary.
