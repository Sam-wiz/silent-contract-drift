# Billing module notes

`billing/__init__.py` exposes the package’s public API, exporting `Invoice` and `late_fee` for convenient imports.

`billing/fees.py` calculates one-time late fees from integer-cent balances and days past due, applying the grace period, rounded-up 1.5% rate, and $25 cap specified in `docs/SPEC.md`.

`billing/models.py` defines the `Invoice` dataclass, which stores an invoice ID, customer, balance in cents, and due date, and provides readable string and representation forms.

`billing/utils.py` contains helpers to format cents as dollar amounts, calculate whole days between dates, parse ISO dates, and build an `Invoice` from a dictionary row.
