# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `is_late`, `late_fee` and `statement_total` from `fees`, and lists them all in `__all__`. Nothing else is exposed at the package level.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It adds a human-readable `__str__`, which formats the balance with `fmt`, and an explicit `__repr__` in the same shape as the generated one. It imports `fmt` from `utils`.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `late_fee(balance_cents, days_past_due)` gives no fee for 5 days or fewer past due, or for a zero or negative balance. Otherwise the fee is 2% of the balance, rounded up to the cent with integer arithmetic, and capped at $40.00. `is_late(invoice, as_of)` is true when the invoice is more than 5 days past due on `as_of`; balance does not affect it. `statement_total(invoice, as_of)` returns the balance plus any late fee owed on that date, in integer cents. The constants are named at module level.

**`billing/utils.py`** holds the helpers. `fmt` formats integer cents as dollars, `days_between` returns the whole-day difference between two dates, and `parse_date` parses YYYY-MM-DD. `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or an integer string and `due` as a strict YYYY-MM-DD string, and raises `ValueError` on malformed values. It imports `Invoice` inside the function to avoid a circular import with `models`.
