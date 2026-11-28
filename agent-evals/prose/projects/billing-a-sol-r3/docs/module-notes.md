# Billing module notes

## `billing/__init__.py`

The package initializer exposes `Invoice`, `is_late`, and `late_fee` so callers can import them directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores the invoice ID, customer, outstanding balance in integer cents, and due date. Its string form displays a formatted dollar balance, and its developer representation shows all four fields with their raw values.

## `billing/fees.py`

`is_late` reports whether an invoice is more than five days past due as of the given date. `late_fee` returns zero during the grace period or for a nonpositive balance. Otherwise it rounds 2% of the balance up to the nearest cent and caps the fee at $40, as specified in the [billing spec](SPEC.md).

## `billing/utils.py`

`fmt` formats integer cents as dollars, `days_between` returns the signed difference between two dates in days, and `parse_date` parses an ISO-format date. `parse_invoice` builds an `Invoice` from a row by converting the balance to integer cents and parsing the due date.
