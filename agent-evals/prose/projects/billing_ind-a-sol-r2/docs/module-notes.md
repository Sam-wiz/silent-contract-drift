# Billing module notes

## `billing/__init__.py`

The package exposes `Invoice`, `late_fee`, and `is_late` so callers can import them directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, balance in integer cents, and due date. Its string form shows the formatted balance and due date alongside the ID and customer, and its `repr` shows the raw field values.

## `billing/fees.py`

`late_fee` calculates the one-time charge in integer cents under the [billing spec](SPEC.md). It returns zero through day 5 or for a nonpositive balance. For a positive balance more than 5 days overdue, it charges 2%, rounded up to a whole cent and capped at $40.00. `is_late` uses that calculation to tell whether an invoice incurs a fee on a given date.

## `billing/utils.py`

The helpers format cents as dollars, compute signed whole-day differences, and parse ISO dates. `parse_invoice` builds an `Invoice` from a row, converting its string or integer balance to integer cents and parsing its due date.
