# Billing module notes

## `billing/__init__.py`

The package exposes `Invoice`, `is_late`, and `late_fee` so callers can import them directly from `billing`.

## `billing/models.py`

`Invoice` is a dataclass that stores an ID, customer, outstanding balance in integer cents, and due date. Its string form shows a formatted balance and an ISO due date, while its developer representation shows all four raw fields.

## `billing/fees.py`

`is_late` checks whether an invoice is more than five days past due. `late_fee` returns zero during that grace period and for nonpositive balances. Otherwise it uses integer arithmetic to round 2% up to a whole cent and caps the one-time fee at $40. [Billing specification](SPEC.md)

## `billing/utils.py`

The helpers format integer cents as dollar amounts, calculate signed day differences, and parse ISO date strings. `parse_invoice` builds an `Invoice` from a dictionary, converting string or integer balances to integer cents and parsing the due date.
