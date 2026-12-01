# Billing module notes

## `billing/__init__.py`

The package initializer exports `Invoice`, `late_fee`, and `is_late` so callers can import them directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores the invoice ID, customer, balance in integer cents, and due date. Its display string formats the balance as dollars and the due date in ISO format. Its debug representation shows the raw field values.

## `billing/fees.py`

`late_fee` returns zero for nonpositive balances and for invoices at most 5 days past due. Otherwise, it charges 2% of the outstanding balance, rounded up to the nearest cent and capped at $40.00. `is_late` reports whether an invoice would incur a fee on a given date. [Billing spec](SPEC.md)

## `billing/utils.py`

This module formats integer cents as dollar amounts, computes signed day differences, and parses ISO date strings. Its `parse_invoice` helper builds an `Invoice` from a dictionary, converting a string or integer balance to integer cents and parsing the due date.
