# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` calculation, listed in `__all__`.

`billing/models.py` defines the `Invoice` dataclass with its identifier, customer, balance in cents, and due date. Its string methods provide a readable invoice summary and a field-oriented representation.

`billing/fees.py` implements the invoice late-fee calculation using integer cents. It applies the grace period, rounds the 1.5% fee up to a cent, and enforces the $25 cap defined in `docs/SPEC.md`.

`billing/utils.py` contains helpers for formatting money, calculating whole-day differences, parsing ISO dates, and building an `Invoice` from a row dictionary.
