# Module notes

**`billing/__init__.py`** — The package entry point. It re-exports `Invoice` and `late_fee` so callers can write `from billing import Invoice, late_fee`, and it declares them in `__all__`.

**`billing/models.py`** — Defines the `Invoice` dataclass (id, customer, integer-cents balance, due date). It adds a readable `__str__` that formats the balance via `utils.fmt`, and an explicit `__repr__` that matches the dataclass default.

**`billing/fees.py`** — Implements `late_fee(balance_cents, days_past_due)` exactly as specified in `docs/SPEC.md`: a 10-day grace period, 1.5% rounded up to the cent using integer math, a $25.00 cap, and no fee on a zero or negative balance. The constants for these terms live at the top of the module. It also provides `is_late(invoice, as_of)`, which is True when the invoice is more than 10 days past due on a given date; the balance does not affect lateness. `statement_total(invoice, as_of)` returns the balance plus any late fee owed on that date, in integer cents.

**`billing/utils.py`** — Helper functions: `fmt` turns integer cents into a dollar string, `days_between` counts whole days between two dates, `parse_date` parses ISO dates, and `parse_invoice` builds an `Invoice` from a dict, validating that the balance is whole cents and the due date is `YYYY-MM-DD`. It imports `Invoice` only for type checking to avoid a circular import with `models.py`.
