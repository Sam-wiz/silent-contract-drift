# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models`, and `is_late`, `late_fee` and `statement_total` from `billing.fees`, and declares all four in `__all__`. Callers can write `from billing import Invoice, late_fee` without knowing the submodule layout.

**`billing/fees.py`** holds the late-fee logic, implementing the "Late fees" section of `docs/SPEC.md`. `is_late(invoice, as_of)` returns True when the invoice is more than 10 days past due on `as_of`; it checks lateness only, so a zero balance can still be late. `statement_total(invoice, as_of)` returns the balance plus the late fee owed on that date. `late_fee(balance_cents, days_past_due)` returns the one-time fee in integer cents. It charges nothing for a zero or negative balance, or for 10 days past due or fewer. Otherwise it charges 1.5% of the balance, rounded up to the whole cent, capped at 2500 cents ($25.00). The arithmetic is integer-only, and the spec's constants are named at module level.

**`billing/models.py`** defines the `Invoice` dataclass with `id`, `customer`, `balance_cents` (integer cents) and `due` (a `date`). It adds a human-readable `__str__`, which formats the balance with `fmt`, and an explicit `__repr__` that shows every field. It is the only domain type in the package.

**`billing/utils.py`** contains the helpers: `fmt` turns integer cents into a dollar string, `days_between` counts whole days between two dates, `parse_date` parses an ISO date, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` accepts `balance_cents` as an int or a string of whole cents and rejects floats. `Invoice` is imported inside that function, because `models` imports `fmt` from this module, so a top-level import would be circular.
