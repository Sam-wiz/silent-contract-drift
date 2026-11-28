# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `models` and `is_late` and `late_fee` from `fees`, so callers can write `from billing import Invoice, is_late, late_fee`. It contains no logic of its own.

**`billing/models.py`** defines `Invoice`, a dataclass with an id, customer, integer-cent balance and due date. It adds a human-readable `__str__` (formatted through `fmt`) and an explicit `__repr__` that shows every field. It holds no business rules.

**`billing/fees.py`** implements the late-fee terms in `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` returns True only when the invoice is more than 5 days past due on `as_of`; the balance does not affect it. `late_fee(balance_cents, days_past_due)` charges 2% of the balance rounded up to the cent, capped at $40.00, and charges nothing within the 5-day grace period or for a zero or negative balance. All arithmetic is in integer cents.

**`billing/utils.py`** holds the helpers: `fmt` formats cents as dollars, `days_between` counts whole days, `parse_date` parses ISO dates, and `parse_invoice` builds an `Invoice` from a dict. `parse_invoice` validates its inputs, accepting integer or whole-cent string balances and requiring `YYYY-MM-DD` dates. It imports `Invoice` inside the function because `models.py` imports this module, so a top-level import would be circular.
