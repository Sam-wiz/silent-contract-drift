# billing module notes

**`billing/__init__.py`.** The package entry point. It re-exports `Invoice` from `models` and `is_late`, `late_fee`, and `statement_total` from `fees`, and lists all four in `__all__`. Callers can import either name directly from `billing` without knowing the submodule layout.

**`billing/fees.py`.** Late-fee logic that implements the "Late fees" section of `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` returns True when the invoice is more than 5 days past its due date on `as_of`; it depends only on dates, not the balance. `late_fee(balance_cents, days_past_due)` returns the one-time fee in integer cents. It applies the same 5-day grace period, a 2% fee rounded up to the whole cent, and a $40.00 cap, and it charges nothing for zero or negative balances. `statement_total(invoice, as_of)` returns what the customer owes on that date: the outstanding balance plus the late fee, if any.

**`billing/models.py`.** Defines the `Invoice` dataclass with `id`, `customer`, `balance_cents`, and `due` fields. It adds a human-readable `__str__` that formats the balance as dollars, and an explicit `__repr__`. It imports `fmt` from `utils`, which is why `utils` must not import `models` at module level.

**`billing/utils.py`.** Shared helpers. `fmt` formats integer cents as a dollar string, `days_between` and `parse_date` handle dates, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` accepts `balance_cents` as an int or whole-cent string, rejects decimal strings, and requires `due` in `YYYY-MM-DD` form. It imports `Invoice` inside the function to avoid a circular import.
