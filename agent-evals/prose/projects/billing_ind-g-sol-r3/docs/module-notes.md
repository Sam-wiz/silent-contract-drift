# Billing module notes

## `billing/__init__.py`

The package entry point re-exports `Invoice`, `late_fee`, and `is_late`, so callers can import them directly from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, balance in integer cents, and due date. Its string form shows the formatted dollar amount and ISO due date, while its developer representation shows the raw field values.

## `billing/fees.py`

`late_fee` returns a one-time fee in integer cents. It charges 2% on positive balances more than 5 days past due, rounds up to the whole cent, and caps the fee at $40.00. `is_late` uses that calculation to determine whether an invoice would incur a fee on a given date. The billing team maintains these terms in [the billing spec](SPEC.md).

## `billing/utils.py`

The helpers format cents as dollars, calculate signed differences between dates in whole days, and parse ISO dates. `parse_invoice` builds an `Invoice` from a dictionary, converting its balance to integer cents and its due date to a `date`.
