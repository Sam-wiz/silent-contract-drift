# Billing module notes

## `billing/__init__.py`

The package initializer exposes `Invoice`, `is_late`, and `late_fee` for direct import from `billing`.

## `billing/models.py`

The `Invoice` dataclass stores an invoice ID, customer, balance in integer cents, and due date. Its string form displays the balance as dollars and the due date in ISO format. Its debug representation shows the raw field values.

## `billing/fees.py`

`late_fee` calculates a one-time charge using integer arithmetic. A positive balance more than five days overdue incurs a 2% fee, rounded up to a whole cent and capped at $40. `is_late` checks whether that calculation produces a charge for an invoice on a given date. [Billing contract](SPEC.md)

## `billing/utils.py`

The helpers format cents as dollars, calculate signed whole-day differences, and parse ISO dates. `parse_invoice` builds an `Invoice` from a dictionary, converting the balance to integer cents and the due date to a `date`.
