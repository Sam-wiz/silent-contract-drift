# Billing module notes

## `billing/__init__.py`

The package exports `Invoice`, `late_fee`, `is_late`, and `statement_total`, so callers can import them directly from `billing`.

## `billing/fees.py`

`late_fee` computes a one-time fee from an outstanding balance and the number of days past due, using integer cents and the terms in the billing contract. `is_late` reports whether an invoice would incur that fee on a given date, and `statement_total` adds the fee to the balance. [Billing contract](SPEC.md)

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, outstanding balance in integer cents, and due date. Its string form shows the formatted balance and ISO due date, and its representation shows the field names and values.

## `billing/utils.py`

The utility functions format cents as dollars, count signed whole days between dates, and parse ISO dates. `parse_invoice` builds an `Invoice` from a dictionary with a string or integer balance and an ISO due date.
