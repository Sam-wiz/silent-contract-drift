# Billing module notes

## `billing/__init__.py`

The package initializer exposes `Invoice`, `is_late`, `late_fee`, and `statement_total` so callers can import them directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, a customer, a balance in integer cents, and a due date. Its string representation formats the balance and due date for display, and its `repr` shows all four fields.

## `billing/fees.py`

`is_late` checks whether an invoice is more than five days past due. For late invoices with a positive balance, `late_fee` calculates a one-time fee of 2%, rounded up to a whole cent and capped at $40. `statement_total` adds any fee to the outstanding balance in cents. See the [billing spec](SPEC.md).

## `billing/utils.py`

The helpers format signed cent amounts as dollar strings, count signed days between dates, and parse ISO date strings. `parse_invoice` builds an `Invoice` from a row, converting the balance to integer cents and the due date to a `date`.
