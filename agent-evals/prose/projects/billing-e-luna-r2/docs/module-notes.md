# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` function.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice's ID, customer, outstanding balance in cents, and due date. It also provides readable string and representation forms.

`billing/fees.py` computes the one-time late fee using the grace period, percentage, cent rounding, cap, and nonpositive-balance rules in `docs/SPEC.md`.

`billing/utils.py` contains helpers to format cents as currency, calculate whole days between dates, parse ISO dates, and construct an `Invoice` from a row dictionary.
