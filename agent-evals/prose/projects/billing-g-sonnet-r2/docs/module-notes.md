# Module notes

Short notes on each module in `billing/`. The contract of record is
`docs/SPEC.md`; these notes describe the code, not the contract.

## `billing/__init__.py`

Package entry point. It re-exports `Invoice` and `late_fee` and lists them in
`__all__`, so callers can write `from billing import Invoice, late_fee`.

## `billing/models.py`

Domain models. It defines the `Invoice` dataclass (`id`, `customer`,
`balance_cents`, `due`), with money held as integer cents. `__str__` gives a
readable one-line summary using `fmt` for the balance, and `__repr__` is
written out explicitly and shows every field.

## `billing/fees.py`

Late-fee logic, implementing the "Late fees" terms in `docs/SPEC.md` (v1.3).
`late_fee(balance_cents, days_past_due)` returns 0 for a zero or negative
balance or when the invoice is 5 or fewer days past due. Otherwise it
returns 2% of the balance, rounded up to the whole cent and capped at
$40.00 (4000 cents). It uses integer arithmetic only.
`is_late(invoice, as_of)` is True iff the invoice is more than 5 days past
its due date on `as_of`; it looks at dates only, not the balance.
`statement_total(invoice, as_of)` is the balance plus any late fee owed on
`as_of`, in integer cents. If the
spec's fee terms change, this module must change with it.

## `billing/utils.py`

Formatting and date helpers. `fmt` renders integer cents as dollars (for
example `$1,234.56`), `days_between` returns whole days between two dates,
and `parse_date` reads an ISO `YYYY-MM-DD` string. `parse_invoice` builds an
`Invoice` from a dict, accepting `balance_cents` as an int or an integer
string and rejecting floats, decimal strings and booleans. It imports
`Invoice` inside the function because `models.py` imports this module.
