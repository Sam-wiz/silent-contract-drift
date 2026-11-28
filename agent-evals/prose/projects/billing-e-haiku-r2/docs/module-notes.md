# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models.py` and `is_late` and `late_fee` from `fees.py` and declares them in `__all__`, so callers can write `from billing import Invoice, is_late, late_fee` without knowing the internal layout.

**`billing/fees.py`** holds the late-fee logic, which implements the "Late fees" section of `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` returns True when the invoice is more than 5 days past its due date on `as_of`. `late_fee(balance_cents, days_past_due)` returns the fee in integer cents: zero for a non-positive balance or up to 5 days past due, otherwise 2% of the balance rounded up to the cent and capped at $40.00. It uses integer arithmetic only, so no floats are involved.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It has a human-readable `__str__` that formats the balance with `fmt`, and an explicit `__repr__` that shows every field.

**`billing/utils.py`** contains the shared helpers. `fmt` formats integer cents as a dollar string, `days_between` returns the whole days between two dates, and `parse_date` parses ISO dates. `parse_invoice` builds an `Invoice` from a dict, accepting the balance as an int or an integer string and rejecting decimal strings and non-ISO dates. It imports `Invoice` inside the function to avoid a circular import with `models.py`.
