# Billing module notes

## `billing/__init__.py`

The package exposes `Invoice`, `is_late`, and `late_fee` so callers can import them directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores the invoice ID, customer, outstanding balance in integer cents, and due date. Its string form shows the balance in dollars and the due date in ISO format, while its debug representation includes the raw field values.

## `billing/fees.py`

`late_fee` implements the billing contract using integer arithmetic. A positive balance more than 5 days past due incurs a 2% fee rounded up to the whole cent and capped at $40.00. `is_late` reports whether an invoice incurs a fee on a given date. See the [billing contract](SPEC.md).

## `billing/utils.py`

The helpers format integer cents as dollar amounts, calculate signed day differences, and parse ISO dates. `parse_invoice` builds an `Invoice` from a dictionary, converting the balance to integer cents and the due date to a `date` object.
