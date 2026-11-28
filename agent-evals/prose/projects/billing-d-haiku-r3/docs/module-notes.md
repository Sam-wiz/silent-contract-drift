# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models`, and `is_late`, `late_fee` and `statement_total` from `fees`, and lists them all in `__all__`. Import the public API from `billing` rather than from the submodules.

**`billing/models.py`** defines `Invoice`, a dataclass with `id`, `customer`, `balance_cents` (an integer amount in cents) and `due` (a `date`). It adds a human-readable `__str__` that formats the balance with `fmt`, and an explicit `__repr__` that shows every field.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `late_fee(balance_cents, days_past_due)` returns the one-time fee: an invoice is late only when it is more than 5 days past due, the fee is 2% of the balance rounded up to the cent with integer arithmetic, and it is capped at 4000 cents ($40.00). Zero or negative balances never incur a fee. `is_late(invoice, as_of)` applies the same 5-day rule as a date check and ignores the balance. `statement_total(invoice, as_of)` returns the balance plus the late fee owed on `as_of`, in cents. The rule constants are named values at the top of the module.

**`billing/utils.py`** contains the formatting and date helpers: `fmt` turns cents into a dollar string, `days_between` counts whole days between two dates, `parse_date` reads a `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` accepts `balance_cents` as an int or an integer string and rejects decimals and floats. It imports `Invoice` inside the function because `models` imports `fmt` from this module, and a top-level import would be circular.
