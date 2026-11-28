# Module notes

Short notes on each module in `billing/`. The billing contract itself lives in
`docs/SPEC.md`; these notes describe the code, not the contract.

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` and lists them in
`__all__`, so callers can write `from billing import Invoice, late_fee`.

## `billing/models.py`

Domain models. It defines the `Invoice` dataclass (id, customer, balance in
integer cents, due date). `__str__` gives a readable one-line summary with the
balance formatted as dollars, and `__repr__` gives an explicit, unambiguous
form. It imports `fmt` from `billing/utils.py`.

## `billing/fees.py`

Late-fee logic. `late_fee(balance_cents, days_past_due)` implements the
late-fee terms in `docs/SPEC.md`: a grace period, a percentage fee rounded up
to the whole cent, a cap, and no fee on a zero or negative balance. The rule
values are constants at the top of the file, and all arithmetic is in integer
cents. When the spec's late-fee terms change, this file must change with them.

## `billing/utils.py`

Formatting and date helpers: `fmt` (cents to a dollar string),
`days_between`, `parse_date` (YYYY-MM-DD), and `parse_invoice` (build an
`Invoice` from a dict). `parse_invoice` imports `Invoice` inside the function
because `models.py` already imports from this module, and a top-level import
would be circular.
