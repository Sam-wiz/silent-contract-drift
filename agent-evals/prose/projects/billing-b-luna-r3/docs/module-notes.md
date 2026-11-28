# Billing module notes

`billing/__init__.py` exposes the public package API, making `Invoice` and `late_fee` available directly from `billing`.

`billing/models.py` defines the `Invoice` dataclass with its identifier, customer, integer-cent balance, and due date, along with readable string and representation formats.

`billing/fees.py` calculates late fees using the terms in `docs/SPEC.md`: it observes the grace period, rounds the percentage fee up to cents, and applies the cap.

`billing/utils.py` contains helpers for formatting cents, calculating whole-day date differences, parsing ISO dates, and constructing invoices from row dictionaries.
