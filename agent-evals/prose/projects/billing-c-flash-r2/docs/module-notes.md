# Module notes

## `billing/models.py`

Domain models. Defines `Invoice`, a dataclass holding `id`, `customer`,
`balance_cents` (integer cents, per the spec's money invariant), and `due`
(a `datetime.date`). Includes a `__repr__` for debugging and a `__str__`
that renders the balance via `utils.fmt`.

## `billing/fees.py`

Late-fee logic. `is_late(invoice, as_of)` reports whether an invoice is
more than 5 days past due, and `late_fee(balance_cents, days_past_due)`
implements the contract in `docs/SPEC.md`: no fee within the grace period
or on non-positive balances, otherwise 2% of the balance rounded up to
the whole cent and capped at $40.00. `statement_total(invoice, as_of)`
returns the balance plus any late fee owed on a date. All arithmetic is
integer-only.

## `billing/utils.py`

Formatting and parsing helpers. `fmt` renders cents as a dollar string,
`days_between` counts whole days between dates, `parse_date` parses
ISO dates, and `parse_invoice` builds an `Invoice` from a dict (e.g. a
CSV/JSON row) with string-or-int `balance_cents`.

## `billing/__init__.py`

Package facade. Re-exports `Invoice` and `late_fee` so callers can use
`from billing import Invoice, late_fee`.
