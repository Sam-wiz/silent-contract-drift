# Billing module notes

## `billing/__init__.py`

The package exposes `Invoice`, `late_fee`, and `is_late` for direct import from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, outstanding balance in integer cents, and due date. Its string form shows the formatted balance and ISO due date, and its developer representation shows all four fields.

## `billing/fees.py`

`is_late` checks whether an invoice is more than 5 days past due on a given date. `late_fee` applies the same grace period and charges 2% on positive balances, rounded up to a whole cent and capped at $40.00. See the [billing specification](SPEC.md).

## `billing/utils.py`

This module formats cents as dollar amounts, calculates signed day differences, and parses ISO dates. `parse_invoice` takes a row with a string or integer balance and builds an `Invoice` with integer cents and a `date`.
