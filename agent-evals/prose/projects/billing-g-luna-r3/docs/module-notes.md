# Billing module notes

`billing/__init__.py` exposes the package's public API: the `Invoice` model and the `late_fee` calculation.

`billing/fees.py` calculates the one-time late fee from an invoice's balance and days past due, following the terms in `docs/SPEC.md` with integer-cent arithmetic.

`billing/models.py` defines the `Invoice` dataclass, including its identifying and balance fields, due date, and readable string representations.

`billing/utils.py` contains helpers for formatting money, calculating whole days between dates, parsing ISO dates, and constructing an invoice from a row mapping.
