# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `late_fee` from `fees`, and declares them in `__all__`. Callers can import both names directly from `billing`.

**`billing/models.py`** defines `Invoice`, a dataclass holding an id, customer, integer-cent balance and due date. It adds a human-readable `__str__` that formats the balance with `utils.fmt`, and an explicit `__repr__` showing every field.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` returns True when the invoice is more than 5 days past due on `as_of`. `late_fee(balance_cents, days_past_due)` applies the 5-day grace period, a 2% fee rounded up to the cent using integer arithmetic, the $40.00 cap, and no fee on zero or negative balances. `statement_total(invoice, as_of)` returns the balance plus that late fee, in cents.

**`billing/utils.py`** holds the helpers: `fmt` for dollar formatting, `days_between` for whole-day differences, `parse_date` for ISO dates, and `parse_invoice` for building an `Invoice` from a dict. `parse_invoice` accepts an integer or integer-string balance and rejects decimals. It imports `Invoice` inside the function to avoid a circular import with `models`.
