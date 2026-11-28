# Billing module notes

## `billing/__init__.py`

The package re-exports `Invoice`, `is_late`, and `late_fee` so callers can import them directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, balance in integer cents, and due date. Its display string shows the formatted dollar amount and ISO due date, and its debug representation includes all four fields.

## `billing/fees.py`

`is_late` checks whether an invoice is more than five days past its due date. For late invoices with positive balances, `late_fee` computes a one-time charge of 2%, rounded up to a whole cent and capped at $40.00. The charge uses integer cents and follows the [billing spec](SPEC.md).

## `billing/utils.py`

The helpers format cents as dollar amounts, compute signed day differences, and parse ISO dates. `parse_invoice` builds an `Invoice` from a dictionary, converting its balance to integer cents and its due date to a date object.
