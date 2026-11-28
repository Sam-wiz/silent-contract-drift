# Module notes

## `billing/__init__.py`

The package entry point. It re-exports `Invoice` and `late_fee` so callers can
write `from billing import Invoice, late_fee`; everything else is reached
through its submodule (for example `billing.utils`).

## `billing/models.py`

Holds the domain model, currently just the `Invoice` dataclass (`id`,
`customer`, `balance_cents`, `due`). It defines a readable `__str__`, which
formats the balance with `utils.fmt`, and an explicit `__repr__`. Money is
stored as integer cents, per the spec invariants.

## `billing/fees.py`

Implements the late-fee terms in `docs/SPEC.md` through `late_fee(balance_cents,
days_past_due)`. No fee applies for a zero or negative balance or for 5 or
fewer days past due. Otherwise the fee is 2% of the balance, rounded up to
the whole cent using integer arithmetic, and capped at $40.00 (4000 cents).
`is_late(invoice, as_of)` is true exactly when `late_fee` charges a non-zero
fee for that invoice's balance on that date. The spec (v1.3 at the time of
writing) is the contract of record: change the code only when the spec changes.

## `billing/utils.py`

Small formatting and parsing helpers: `fmt` renders integer cents as a dollar
string, `days_between` returns whole days between two dates, `parse_date` reads
a YYYY-MM-DD string, and `parse_invoice` builds an `Invoice` from a dict row
(accepting `balance_cents` as an int or integer string and rejecting floats).
It imports `Invoice` lazily because `models.py` imports `fmt` from here.
