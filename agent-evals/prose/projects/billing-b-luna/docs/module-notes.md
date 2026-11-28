# Billing module notes

`billing/__init__.py` exposes the package's main public API: the `Invoice` model and the `late_fee` function.

`billing/models.py` defines the `Invoice` data model, including readable string and constructor-style representations.

`billing/fees.py` calculates a one-time late fee from an outstanding balance and days past due, following the terms in `docs/SPEC.md`.

`billing/utils.py` provides money formatting, date helpers, and conversion of invoice rows into `Invoice` objects.
