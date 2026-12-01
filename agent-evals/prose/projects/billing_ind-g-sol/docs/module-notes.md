# Billing module notes

## `billing/__init__.py`

The package initializer exposes `Invoice`, `late_fee`, and `is_late` so callers can import them directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores the invoice ID, customer, outstanding balance in integer cents, and due date. Its `str` formats the balance as dollars and the due date in ISO format, while its `repr` shows the raw field values for debugging.

## `billing/fees.py`

The `late_fee` function returns zero for nonpositive balances and through day 5 past due. From day 6, it computes a one-time fee of 2% of the outstanding balance, rounded up to the nearest cent and capped at $40. The `is_late` function uses `late_fee` to tell whether an invoice would incur a fee on a given date. See the [billing spec](SPEC.md).

## `billing/utils.py`

The utility functions format integer cents as dollars, count signed whole days between dates, and parse ISO date strings. `parse_invoice` builds an `Invoice` from a dictionary, converting a string or integer balance to integer cents and parsing the due date.
