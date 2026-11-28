# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models` and `late_fee` from `billing.fees`, and lists both in `__all__`. Callers should import from `billing` rather than from the submodules.

**`billing/fees.py`** holds the late-fee logic, following the "Late fees" section of `docs/SPEC.md` (v1.3), which is the contract of record. `is_late(invoice, as_of)` returns True when the invoice is more than 5 whole days past its due date on `as_of`; the balance does not affect it. `late_fee(balance_cents, days_past_due)` returns the one-time fee in integer cents: nothing for a zero or negative balance, or for 5 or fewer days past due; otherwise 2% of the balance rounded up to the cent, capped at $40.00. `statement_total(invoice, as_of)` returns the balance plus that late fee as of a date, in integer cents.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). `__str__` gives a human-readable summary using `fmt`, and `__repr__` gives a constructor-style form. The dataclass's generated `__repr__` is disabled so the explicit one is kept.

**`billing/utils.py`** holds formatting and date helpers. `fmt` turns integer cents into a dollar string, `days_between` counts whole days between two dates, and `parse_date` parses an ISO date. `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or a whole-cent string and requiring `due` in `YYYY-MM-DD` form. It imports `Invoice` at call time, because `models.py` imports `fmt` from this module.
