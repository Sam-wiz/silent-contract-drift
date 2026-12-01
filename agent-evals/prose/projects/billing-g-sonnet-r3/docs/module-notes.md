# Module notes

## `billing/__init__.py`

The package entry point. It re-exports `Invoice`, `late_fee` and `is_late` so callers can
write `from billing import Invoice, late_fee`; everything else is imported from
its own module.

## `billing/models.py`

Defines the `Invoice` dataclass: `id`, `customer`, `balance_cents` (integer
cents) and `due` (a `date`). It has explicit `__str__` (a readable one-line
summary with the balance formatted as dollars) and `__repr__` (the full
constructor form). It imports `fmt` from `billing/utils.py`.

## `billing/fees.py`

Implements the late-fee terms in `docs/SPEC.md`. `late_fee(balance_cents,
days_past_due)` returns 0 for a zero or negative balance or at 5 days past due
or fewer, otherwise 2% of the balance rounded up to the whole cent, capped at
4000 cents ($40.00). It uses integer arithmetic only. `is_late(invoice, as_of)`
is True when the invoice is more than 5 days past due on `as_of`, regardless of
balance. The spec is the contract:
change this module only when the spec changes.

## `billing/utils.py`

Formatting, date and parsing helpers. `fmt` renders integer cents as dollars,
`days_between` returns whole days between two dates, `parse_date` reads a
YYYY-MM-DD string, and `parse_invoice` builds an `Invoice` from a dict (the
balance may be an int or a digit string; floats are rejected). `parse_invoice`
imports `Invoice` inside the function because `models.py` imports this module.
