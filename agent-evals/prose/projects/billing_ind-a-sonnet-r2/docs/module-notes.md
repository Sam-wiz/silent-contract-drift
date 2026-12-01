# Module notes

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` so callers can
write `from billing import Invoice, late_fee`.

## `billing/models.py`

Defines the `Invoice` dataclass: id, customer, balance in integer cents, and
due date. It has an explicit `__repr__` (unambiguous, for debugging) and a
`__str__` (a readable one-line summary that formats the balance with `fmt`).

## `billing/fees.py`

Implements the late-fee terms from `docs/SPEC.md` in `late_fee(balance_cents,
days_past_due)`. An invoice is late only when more than 10 days past due. The
fee is 1.5% of the balance, rounded up to the whole cent and capped at $25.00.
Zero or negative balances never incur a fee. All arithmetic is integer cents,
with no floats. If the spec changes, this module must change to match it.

## `billing/utils.py`

Formatting and parsing helpers, all type-annotated. `fmt` renders cents as a
dollar string, `days_between` returns whole days between two dates,
`parse_date` reads YYYY-MM-DD, and `parse_invoice` builds an `Invoice` from a
dict. `parse_invoice` accepts `balance_cents` as an int or a string of an int
and rejects floats and other types, so money stays in integer cents.
