# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice`, `late_fee`, `is_late` and `statement_total`, so callers can write `from billing import Invoice, statement_total`. It defines `__all__` to list exactly those four names.

**`billing/models.py`** holds the domain model. `Invoice` is a dataclass with an `id`, a `customer`, an integer `balance_cents`, and a `due` date. Its `__str__` gives a readable summary with the balance formatted as dollars, and its `__repr__` gives a constructor-style form that shows the raw cents.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `late_fee(balance_cents, days_past_due)` returns the one-time fee in integer cents. It charges nothing within the 5-day grace period or on a zero or negative balance. Otherwise it charges 2% of the balance, rounded up to the whole cent and capped at $40.00. `is_late(invoice, as_of)` is true when the invoice is more than 5 days past due on that date. `statement_total(invoice, as_of)` returns the balance plus any late fee owed on that date.

**`billing/utils.py`** holds formatting and date helpers. `fmt` turns integer cents into a dollar string, `days_between` counts whole days between two dates, and `parse_date` parses a `YYYY-MM-DD` string. `parse_invoice` builds an `Invoice` from a dict. It accepts the balance as an int or an integer string, and it rejects malformed values with `ValueError`.
