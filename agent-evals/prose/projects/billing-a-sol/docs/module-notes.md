# Billing module notes

## `billing/__init__.py`

Exports `Invoice`, `is_late`, `late_fee`, and `statement_total` so callers can import them directly from `billing`.

## `billing/models.py`

Defines the `Invoice` dataclass, which stores the invoice ID, customer, balance in integer cents, and due date. Its display string formats the balance and date for readers, and its debugging representation shows all four fields.

## `billing/fees.py`

Checks whether an invoice is late and computes its statement total by adding any fee to the outstanding balance. Under [the billing spec](SPEC.md), a positive balance more than 5 days past due incurs a one-time fee of 2%, rounded up to a whole cent and capped at $40.00.

## `billing/utils.py`

Formats cents as dollar amounts, computes signed day differences, and parses ISO dates. It also builds invoices from dictionary rows, converting string or integer balances to integer cents.
