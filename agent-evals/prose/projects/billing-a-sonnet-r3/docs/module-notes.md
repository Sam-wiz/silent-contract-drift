# Module notes

Short notes on each module in `billing/`. The billing contract itself is
`docs/SPEC.md`; these notes describe the code, not the rules.

## `billing/__init__.py`

The package entry point. It re-exports `Invoice` and `late_fee` so callers can
write `from billing import Invoice, late_fee` without knowing which module each
lives in. Everything else is imported from its own module.

## `billing/models.py`

Holds the domain model, currently just the `Invoice` dataclass (`id`,
`customer`, `balance_cents`, `due`). The balance is integer cents, per the spec
invariant. `Invoice` has hand-written `__repr__` (all fields, unambiguous) and
`__str__` (a readable line using `fmt` for the amount). It imports `fmt` from
`billing/utils.py`.

## `billing/fees.py`

Implements the late-fee terms in `docs/SPEC.md` (v1.3) as `late_fee(balance_cents,
days_past_due)` and `is_late(invoice, as_of)`. An invoice is late only beyond a
5-day grace period; the fee is 2% of the balance, rounded up to the cent with
integer arithmetic, and capped at $40.00 (4000 cents). Zero or negative
balances never incur a fee. The constants at the top of the file mirror the spec; if the spec changes,
this module must change with it.

## `billing/utils.py`

Small formatting and parsing helpers: `fmt` (cents to a `$1,234.56` string),
`days_between` (whole days between two dates), `parse_date` (ISO `YYYY-MM-DD`
to `date`) and `parse_invoice` (a dict row to an `Invoice`, rejecting float
balances). It imports `Invoice` only for type checking and inside
`parse_invoice`, because `models.py` imports this module.
