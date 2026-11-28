# Billing module notes

## `billing/__init__.py`

The package initializer exposes `Invoice`, `is_late`, and `late_fee` as the billing package's public imports, so callers can access the core model and fee calculations directly from `billing`.

## `billing/fees.py`

This module determines whether an invoice is more than five days past due, calculates the current late fee, and adds any fee owed to an invoice balance for a statement total. Fees follow `docs/SPEC.md`: a one-time 2% charge rounded upward to whole cents, capped at $40, with no fee for nonpositive balances.

## `billing/models.py`

This module defines the `Invoice` dataclass, which holds an invoice ID, customer, balance in cents, and due date. Its string methods provide a readable summary and a field-oriented representation.

## `billing/utils.py`

This module contains helpers for formatting integer-cent amounts, calculating whole days between dates, parsing ISO dates, and constructing an `Invoice` from a mapping of row values.
