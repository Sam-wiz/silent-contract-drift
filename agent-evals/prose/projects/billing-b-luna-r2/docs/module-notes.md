# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` calculation.

`billing/models.py` defines the `Invoice` dataclass, including its ID, customer, balance in cents, and due date. It also provides readable string and representation forms.

`billing/fees.py` calculates late fees using the terms in `docs/SPEC.md`: it observes the grace period, rounds the 1.5% fee up to a cent, and applies the $25 cap.

`billing/utils.py` contains helpers for formatting cents, calculating whole days between dates, parsing ISO dates, and building invoices from row mappings.
