# Billing module notes

## `billing/__init__.py`

The package initializer exposes `Invoice`, `is_late`, and `late_fee` for direct import from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores the invoice ID, customer, balance in integer cents, and due date. Its `str()` formats the balance as dollars and displays the due date in ISO format, while `repr()` shows all four fields.

## `billing/fees.py`

`is_late` checks whether an invoice is more than five days past its due date. For a positive balance past that grace period, `late_fee` calculates a one-time 2% fee, rounds up to the nearest cent, and caps it at $40. Otherwise, it returns zero. See the [billing spec](SPEC.md).

## `billing/utils.py`

The utility module formats integer cents as dollar amounts, parses ISO dates, and calculates signed whole-day differences. Its `parse_invoice` helper builds an `Invoice` from a dictionary, converting string or integer balances to integer cents and parsing the due date.
