# Billing module notes

## `billing/__init__.py`

The package initializer exposes `Invoice`, `is_late`, `late_fee`, and `statement_total` for direct imports from `billing`.

## `billing/fees.py`

`is_late` checks whether the invoice is more than five days past due. For positive balances past that threshold, `late_fee` charges 2%, rounded up to the nearest cent and capped at $40 under the [billing spec](SPEC.md). `statement_total` adds any fee to the outstanding balance and returns the total in cents.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, balance in integer cents, and due date. Its string form displays the balance as currency and the due date in ISO format, while its debug representation shows all four fields.

## `billing/utils.py`

The utilities format integer cents as dollars, calculate signed day differences, and parse ISO date strings. `parse_invoice` builds an `Invoice` from an `InvoiceRow` dictionary, accepting the balance as a string or an integer.
