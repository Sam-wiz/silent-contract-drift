# Module notes

## `billing/__init__.py`

The package entry point. It re-exports `Invoice`, `late_fee` and `is_late`, so callers can
write `from billing import Invoice, late_fee, is_late` without knowing which module each
lives in.

## `billing/models.py`

Holds the domain model. `Invoice` is a dataclass with `id`, `customer`,
`balance_cents` (integer cents) and `due` (a `date`). It defines an explicit
`__repr__` (the constructor-style form) and a readable `__str__` that formats
the balance with `fmt`, for example `Invoice INV-1 for acme: $1,234.56 due
2026-01-01`.

## `billing/fees.py`

Implements the late-fee terms of `docs/SPEC.md` (currently v1.3). `late_fee(balance_cents,
days_past_due)` returns 0 for a zero or negative balance or when the invoice is
5 days past due or less. Otherwise it charges 2% of the balance, rounded up
to the whole cent using integer arithmetic, capped at 4000 cents. `is_late(invoice,
as_of)` is True iff `late_fee` charges a non-zero fee for that invoice on that
date. If the late-fee terms in the spec change, this is the module to update; the
constants at the top (`GRACE_DAYS`, `FEE_NUMERATOR`, `FEE_DENOMINATOR`,
`CAP_CENTS`) hold the rules.

## `billing/utils.py`

Formatting and parsing helpers. `fmt` turns integer cents into a dollar string,
`days_between` returns whole days between two dates, `parse_date` reads a
YYYY-MM-DD string, and `parse_invoice` builds an `Invoice` from a dict whose
`balance_cents` is an int or digit string (floats are rejected, since money is
integer cents). It imports `Invoice` lazily because `models.py` imports `fmt`
from this module.
