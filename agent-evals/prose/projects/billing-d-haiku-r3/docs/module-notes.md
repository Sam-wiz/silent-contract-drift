# Module notes

One paragraph per module in `billing/`.

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models`, and `is_late`, `late_fee` and `statement_total` from `fees`, and lists all four in `__all__`. Callers can import them directly from `billing` without knowing the submodule layout.

**`billing/fees.py`** implements the late-fee rules in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` returns True when the invoice is more than 5 days past its due date, judged on dates only, so the balance does not matter. `late_fee(balance_cents, days_past_due)` returns the fee in integer cents. It returns zero for a zero or negative balance, or when the invoice is 5 or fewer days past due. Otherwise it charges 2% of the balance, rounded up to the cent with integer arithmetic, capped at $40.00. `statement_total(invoice, as_of)` returns the balance plus the late fee owed on `as_of`, in integer cents.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a date). It adds a human-readable `__str__`, such as `INV-1 acme: $1,234.56 due 2026-01-01`, and a `__repr__` in the form `Invoice(id=..., ...)`. It imports `fmt` from `utils` for the amount formatting.

**`billing/utils.py`** holds the shared helpers. `fmt` formats integer cents as a dollar string, `days_between` returns whole days between two dates, and `parse_date` parses an ISO `YYYY-MM-DD` string. `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or a string of integer cents. It imports `Invoice` inside the function to avoid a circular import with `models`.
