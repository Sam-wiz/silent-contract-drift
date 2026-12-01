# Billing module notes

## `billing/__init__.py`

The package initializer exposes `Invoice`, `late_fee`, and `is_late` so callers can import them directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, balance in integer cents, and due date. Its string form shows the formatted balance and due date, and its representation shows the raw values of all four fields.

## `billing/fees.py`

`late_fee` implements the terms in [the billing spec](SPEC.md). `is_late` checks whether an invoice is more than five days past due on a given date. A positive balance past that grace period incurs a one-time fee of 2%, rounded up to a whole cent and capped at $40.00. Other inputs return zero.

## `billing/utils.py`

This module formats integer cents as dollar amounts, calculates signed day differences, and parses ISO date strings. `parse_invoice` builds an `Invoice` from a dictionary, converting the balance to integer cents and the due date to a `date`.
