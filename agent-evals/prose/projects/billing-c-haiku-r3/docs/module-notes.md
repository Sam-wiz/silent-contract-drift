# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models` and `is_late`, `late_fee`, and `statement_total` from `billing.fees`, and sets `__all__` to those four names so `from billing import ...` is the public surface.

**`billing/models.py`** defines `Invoice`, a dataclass holding an id, customer, integer-cent balance, and due date. It has a human-readable `__str__` that formats the balance with `fmt`, and an explicit `__repr__` that shows every field.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` returns True when the invoice is more than 5 days past due. `late_fee(balance_cents, days_past_due)` applies the same 5-day grace, charges 2% of the balance rounded up to the cent, caps the fee at $40.00, and never charges on zero or negative balances. `statement_total(invoice, as_of)` returns the balance plus that late fee as of a date. All arithmetic is in integer cents.

**`billing/utils.py`** holds the helpers: `fmt` turns integer cents into a dollar string, `days_between` returns the whole-day difference between two dates, `parse_date` parses `YYYY-MM-DD`, and `parse_invoice` builds an `Invoice` from a dict, accepting the balance as an int or integer string and rejecting floats.
