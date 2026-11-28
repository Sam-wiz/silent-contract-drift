# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice`,
`is_late`, `late_fee` and `statement_total` so callers can import them from
`billing` directly.

**`billing/models.py`** defines `Invoice`, a dataclass holding `id`,
`customer`, `balance_cents` (integer cents) and `due` (a `date`). It has an
explicit `__repr__` that shows every field and a human-readable `__str__`
that formats the balance with `utils.fmt`.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md`.
`late_fee(balance_cents, days_past_due)` returns 0 for a non-positive balance
or when the invoice is no more than 5 days past due. Otherwise it returns
2% of the balance rounded up to the whole cent, capped at 4000 cents. `is_late(invoice, as_of)` is true when the invoice is more than 5 days past
due on that date. `statement_total(invoice, as_of)` is the balance plus any late fee owed on that
date. It uses integer math only. If the spec changes, this module must change with it.

**`billing/utils.py`** holds small helpers: `fmt` renders cents as a dollar
string, `days_between` counts whole days between two dates, `parse_date` reads
YYYY-MM-DD, and `parse_invoice` builds an `Invoice` from a dict. It accepts
`balance_cents` as an int or integer string and rejects floats. It imports
`Invoice` inside the function to avoid a cycle with `models.py`.
