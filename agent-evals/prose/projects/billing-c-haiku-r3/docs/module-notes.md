# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `is_late` and `late_fee` from `fees` and declares them in `__all__`, so callers can write `from billing import Invoice, is_late, late_fee`.

**`billing/models.py`** defines the `Invoice` dataclass, with fields `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It has a human-readable `__str__` that formats the balance as dollars, and an explicit `__repr__` that gives a constructor-style form.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` is true when the invoice is more than 5 days past due on `as_of`; it is a date-only rule and ignores the balance. `late_fee(balance_cents, days_past_due)` charges nothing within the grace period, otherwise 2% of the balance rounded up to the cent, capped at $40.00. All arithmetic is integer, and zero or negative balances incur no fee.

**`billing/utils.py`** contains helpers. `fmt` formats cents as a dollar string, `days_between` counts whole days between two dates, `parse_date` parses a `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a dict, validating the cent and date formats. It imports `Invoice` lazily inside `parse_invoice` because `models` already imports from this module.
