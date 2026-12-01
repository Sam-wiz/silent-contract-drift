# Billing module notes

`billing/__init__.py` exposes the package's public `Invoice` and `late_fee` names, so callers can import them directly from `billing`.

`billing/models.py` defines the `Invoice` dataclass with its identifier, customer, integer-cent balance, and due date, along with readable string representations.

`billing/fees.py` calculates the one-time late fee from an outstanding balance and days past due, following the terms in `docs/SPEC.md`.

`billing/utils.py` provides helpers to format money, calculate whole-day date differences, parse ISO dates, and construct an `Invoice` from a row mapping.
