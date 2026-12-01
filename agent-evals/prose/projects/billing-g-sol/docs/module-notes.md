# Billing module notes

## `billing/__init__.py`

The package initializer exports `Invoice`, `is_late`, and `late_fee` so callers can import them directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, balance in integer cents, and due date. Its string form shows the balance in dollars and the due date in ISO format. Its `repr` includes all four field names and values.

## `billing/fees.py`

`is_late` checks whether an invoice is more than five days past due as of a given date. `late_fee` applies that same grace period and charges a one-time fee of 2% on positive overdue balances, rounded up to a whole cent and capped at $40. Both follow the [billing spec](SPEC.md).

## `billing/utils.py`

The helpers format integer cents as dollar amounts, calculate signed day differences, and parse ISO dates. `parse_invoice` builds an `Invoice` from a dictionary, converting string or integer balances to integer cents and parsing the due date.
