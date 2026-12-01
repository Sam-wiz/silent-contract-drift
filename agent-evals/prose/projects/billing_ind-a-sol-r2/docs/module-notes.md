# Billing module notes

## `billing/__init__.py`

The package initializer exposes `Invoice`, `late_fee`, `is_late`, and `statement_total` for direct imports from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, balance in integer cents, and due date. Its string form displays a formatted dollar amount, while its repr shows the raw field values.

## `billing/fees.py`

`late_fee` implements the one-time fee in the [billing specification](SPEC.md). A positive balance more than 10 days overdue incurs a fee of 1.5%, rounded up to the nearest cent and capped at $25. `is_late` checks whether an invoice would incur that fee on a given date, and `statement_total` adds the fee to the balance.

## `billing/utils.py`

The helpers format signed cents as dollars, calculate signed whole days between dates, and parse ISO date strings. `parse_invoice` builds an `Invoice` from a row dictionary, converting the balance to integer cents and parsing the due date.
