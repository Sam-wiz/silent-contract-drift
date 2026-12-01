# Module notes

**`billing/__init__.py`** — Package entry point. Re-exports `Invoice`, `is_late`, `late_fee` and `statement_total` so callers can write `from billing import Invoice, is_late, late_fee, statement_total`.

**`billing/models.py`** — Domain models. Defines the `Invoice` dataclass (id, customer, balance in integer cents, due date) with a human-readable `__str__` and an explicit `__repr__`.

**`billing/fees.py`** — Late-fee logic, per the v1.3 terms in `docs/SPEC.md`. `is_late(invoice, as_of)` is true when the invoice is more than 5 days past due on `as_of`. `late_fee(balance_cents, days_past_due)` applies a 5-day grace period, a 2% fee rounded up to the cent, and a $40.00 cap. `statement_total(invoice, as_of)` returns the outstanding balance plus any late fee owed on that date. All arithmetic is integer.

**`billing/utils.py`** — Formatting and date helpers. `fmt` renders cents as a dollar string, `days_between` counts whole days, `parse_date` parses ISO dates, and `parse_invoice` builds an `Invoice` from a dict row, accepting the balance as an int or an integer string.
