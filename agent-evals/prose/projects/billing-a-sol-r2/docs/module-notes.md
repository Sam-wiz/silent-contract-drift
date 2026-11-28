# Billing module notes

## `billing/__init__.py`

Exposes `Invoice`, `is_late`, and `late_fee` for direct import from `billing`.

## `billing/models.py`

Defines the `Invoice` dataclass, which stores an ID, a customer, a balance in integer cents, and a due date. Its string form formats the balance in dollars and the due date in ISO format. Its debug representation shows the raw fields.

## `billing/fees.py`

Determines whether an invoice is more than five days past due and calculates the one-time fee under the [billing spec](SPEC.md). A late invoice with a positive balance incurs a fee of 2%, rounded up to the nearest cent and capped at $40.

## `billing/utils.py`

Formats integer cents as dollar amounts, computes signed day differences, and parses ISO dates. It also builds invoices from dictionaries, converting string or integer balances to integer cents and parsing the due date.
