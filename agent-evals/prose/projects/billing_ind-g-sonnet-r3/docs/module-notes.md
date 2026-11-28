# Module notes

## `billing/__init__.py`

The package entry point. It re-exports `Invoice`, `is_late`, `late_fee` and `statement_total` and lists them
in `__all__`, so callers can write `from billing import Invoice, late_fee`.
Helpers in `billing/utils.py` are not re-exported and are imported from their
own module.

## `billing/models.py`

Holds the `Invoice` dataclass: `id`, `customer`, `balance_cents` (integer
cents) and `due` (a `date`). It defines `__str__`, a readable one-line summary
that formats the balance with `fmt`, and an explicit `__repr__` in constructor
form. It imports `fmt` from `billing/utils.py`.

## `billing/fees.py`

Implements the late-fee terms of `docs/SPEC.md` (as of v1.3) in
`late_fee(balance_cents, days_past_due)`. An invoice is late only after a 5-day
grace period. A late invoice pays 2% of the balance, rounded up to the whole
cent and capped at $40.00. A zero or negative balance never pays a fee. All
arithmetic is integer only. `is_late(invoice, as_of)` is True exactly when
`late_fee` charges a non-zero fee for the invoice's balance on that date, and
`statement_total(invoice, as_of)` is the balance plus that fee. The
spec is the contract of record: the billing team owns it and this module must
match it exactly.

## `billing/utils.py`

Formatting and parsing helpers, all fully annotated. `fmt` renders integer
cents as a dollar string, `days_between` returns whole days between two dates,
`parse_date` reads an ISO date, and `parse_invoice` builds an `Invoice` from a
dict. `parse_invoice` rejects float and non-integer balances, in keeping with
the spec's integer-cents rule. It imports `Invoice` inside the function to avoid
a circular import with `models.py`.
