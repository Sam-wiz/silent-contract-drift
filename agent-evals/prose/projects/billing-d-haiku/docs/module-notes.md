# Module notes

One short paragraph per module in `billing/`. The contract is in `SPEC.md`.

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models`, and `is_late`, `late_fee` and `statement_total` from `billing.fees`, through `__all__`, so callers can write `from billing import Invoice, statement_total`. It does not re-export the helpers in `billing.utils`, which callers import directly.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It adds a `__str__` that gives a readable one-line summary with the amount formatted by `fmt`, and a `__repr__` that matches the dataclass default. It has no business logic of its own.

**`billing/fees.py`** implements the late-fee rules from the "Late fees" section of `SPEC.md` (v1.3). `is_late(invoice, as_of)` returns True when the invoice is more than 5 days past its due date on `as_of`; it does not look at the balance, because the spec's definition of late does not mention it. `late_fee(balance_cents, days_past_due)` returns the one-time fee in integer cents: nothing within the 5-day grace period or on a zero or negative balance, otherwise 2% of the balance rounded up to the cent, capped at $40.00. `statement_total(invoice, as_of)` returns the balance plus the late fee owed on that date, in integer cents. The rule constants are named at the top of the module. `late_fee` takes the days already computed, so it does not calculate due dates itself.

**`billing/utils.py`** holds the helpers. `fmt` formats integer cents as a dollar string, `parse_date` and `days_between` handle dates, and `parse_cents` and `parse_invoice` turn a dict row (with `balance_cents` as an int or a digit string, and `due` as YYYY-MM-DD) into an `Invoice`. `parse_invoice` imports `Invoice` inside the function because `models.py` imports this module, which would otherwise be circular. `days_between` is not used by any other module yet.
