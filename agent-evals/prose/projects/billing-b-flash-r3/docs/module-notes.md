# Module notes

## billing/models.py

Domain models. Defines `Invoice`, a dataclass with `id`, `customer`,
`balance_cents` (integer cents), and `due` (a `date`). Provides a
field-by-field `__repr__` and a human-readable `__str__` that formats the
balance via `billing.utils.fmt`.

## billing/fees.py

Late-fee logic. `is_late(invoice, as_of)` reports whether an invoice is
more than 5 days past its due date, and `late_fee(balance_cents,
days_past_due)` implements the late-fee terms in `docs/SPEC.md`: no fee
within the 5-day grace period or on zero/negative balances, otherwise 2%
of the balance rounded up to the cent and capped at $40.00 (4000 cents).
`statement_total(invoice, as_of)` returns the balance plus any fee owed.
All arithmetic is integer cents.

## billing/utils.py

Formatting and date helpers. `fmt` renders integer cents as a dollar
string, `days_between` and `parse_date` handle date math and ISO parsing,
and `parse_invoice` builds an `Invoice` from a dict row (importing
`Invoice` locally to avoid a circular import with `models.py`).

## billing/__init__.py

Package entry point. Re-exports `Invoice`, `is_late`, `late_fee`, and
`statement_total` as the public API via `__all__`.
