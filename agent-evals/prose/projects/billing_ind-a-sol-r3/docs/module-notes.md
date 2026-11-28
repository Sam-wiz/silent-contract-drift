# Billing module notes

## `billing/__init__.py`

Exposes `Invoice` and `late_fee` at the package level, so callers can import both directly from `billing`.

## `billing/models.py`

Defines the `Invoice` dataclass with an ID, customer, balance in integer cents, and due date. Its string form shows a formatted dollar amount and due date, and its representation includes all four fields for debugging.

## `billing/fees.py`

Computes the late fee in integer cents from the outstanding balance and days past due. The calculation applies the grace period, percentage, rounding, and cap defined in [the billing specification](SPEC.md).

## `billing/utils.py`

Formats integer cents as dollar amounts, calculates signed day differences, and parses ISO dates. It also builds invoices from dictionary rows, accepting the balance as a string or integer.
