# Billing module notes

## `billing/__init__.py`

The package exposes `Invoice` and `late_fee` for direct imports from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, balance in integer cents, and due date. Its string form shows the balance as a dollar amount, and its `repr` shows all four fields.

## `billing/fees.py`

`late_fee` implements the terms in the [billing specification](SPEC.md). For a positive balance more than 10 days past due, it returns 1.5% of the balance rounded up to a whole cent and capped at $25. Otherwise, it returns zero.

## `billing/utils.py`

The helpers format integer cents as dollars, compute signed day differences, and parse ISO date strings. `parse_invoice` builds an `Invoice` from a row, converting the balance to integer cents and parsing the due date.
