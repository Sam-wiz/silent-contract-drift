# Billing module notes

## `billing/__init__.py`

The package exports `Invoice`, `late_fee`, and `is_late` for direct imports from `billing`.

## `billing/models.py`

`Invoice` is a dataclass that stores an invoice ID, customer, outstanding balance in integer cents, and due date. Its string form shows the formatted balance and ISO due date, and its debug representation includes all four fields.

## `billing/fees.py`

`late_fee` computes the one-time fee defined in the billing specification. A positive balance more than five days past due incurs a 2% fee, rounded up to the nearest cent and capped at $40. `is_late` uses that calculation to tell whether an invoice incurs a fee on a given date. [Billing specification](SPEC.md)

## `billing/utils.py`

This module formats integer cents as dollars, computes signed day differences, and parses ISO dates. It also builds an `Invoice` from a dictionary, accepting the balance as either a string or an integer.
