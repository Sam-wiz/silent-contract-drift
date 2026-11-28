# Billing module notes

## `billing/__init__.py`

The package entry point exports `Invoice`, `is_late`, `late_fee`, and `statement_total` directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an ID, customer, outstanding balance in integer cents, and due date. Its string representation formats the balance as dollars and the due date as an ISO date. Its `repr` shows all four fields by name.

## `billing/fees.py`

`is_late` checks whether an invoice is more than five days past due on a given date. For late invoices with a positive balance, `late_fee` calculates a one-time charge of 2%, rounded up to the whole cent and capped at $40. In all other cases the fee is zero. `statement_total` adds the applicable fee to the outstanding balance. See the [billing contract](SPEC.md).

## `billing/utils.py`

The helpers format integer cents as dollars, calculate the signed number of days between dates, and parse ISO date strings. `parse_invoice` builds an `Invoice` from an `InvoiceRow`, converting the balance to integer cents and the due date to a `date`.
