# Billing module notes

## `billing/__init__.py`

The package initializer exposes `Invoice` and `late_fee` so callers can import both directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, balance in integer cents, and due date. Its string form displays the formatted balance and ISO due date, and its debug representation shows all four fields.

## `billing/fees.py`

`late_fee` implements the billing spec in integer cents. Starting on day 6 past due, it calculates a one-time fee of 2% on a positive balance, rounds up to the nearest cent, and caps the result at $40. It returns zero during the grace period and for zero or negative balances. [Billing spec](SPEC.md)

## `billing/utils.py`

The utility functions format cents as dollar amounts, calculate the signed number of whole days between dates, and parse ISO dates. `parse_invoice` builds an `Invoice` from a dictionary, converting a string or integer balance to integer cents and parsing the due date.
