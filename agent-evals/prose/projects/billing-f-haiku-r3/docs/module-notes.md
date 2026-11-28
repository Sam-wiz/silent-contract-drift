# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `is_late`, `late_fee` and `statement_total` from `fees`, listing all four in `__all__`, so callers can write `from billing import Invoice, is_late, late_fee, statement_total`.

**`billing/models.py`** defines `Invoice`, a dataclass with an id, customer, integer `balance_cents` and `due` date. It adds a human-readable `__str__` that uses `fmt` for the amount, and an unambiguous `__repr__` that shows every field.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` is True when the invoice is more than 5 days past due on `as_of`. `late_fee(balance_cents, days_past_due)` returns 0 for a zero or negative balance and for invoices 5 days past due or fewer. Otherwise it charges 2% rounded up to the whole cent, capped at $40.00, using integer arithmetic only. `statement_total(invoice, as_of)` returns the balance plus that late fee, computed from the whole days between the due date and `as_of`.

**`billing/utils.py`** holds shared helpers: `fmt` formats integer cents as dollars, `days_between` and `parse_date` handle dates, and `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or integer string and `due` as `YYYY-MM-DD`. It imports `Invoice` lazily, because `models.py` imports this module and a top-level import would be circular.
