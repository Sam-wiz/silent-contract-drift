# Module notes

**`billing/__init__.py`** is the package entry point. It re-exports `Invoice` from `billing.models`, and `is_late` and `late_fee` from `billing.fees`, so callers can write `from billing import Invoice, is_late, late_fee`.

**`billing/fees.py`** holds the late-fee logic, implementing the "Late fees" section of `docs/SPEC.md` (v1.3). `is_late(invoice, as_of)` is True when the invoice is more than 5 days past its due date on `as_of`. `late_fee(balance_cents, days_past_due)` returns the fee in integer cents: zero for a non-positive balance or for 5 days or fewer past due, otherwise 2% of the balance rounded up to the whole cent and capped at $40.00.

**`billing/models.py`** defines `Invoice`, a dataclass with an id, customer, balance in integer cents, and due date. It adds a human-readable `__str__` (for example `INV-1 (acme): $1,234.56 due 2026-01-01`) and an explicit `__repr__` that shows the fields.

**`billing/utils.py`** contains small helpers: `fmt` formats cents as a dollar string, `days_between` counts whole days between two dates, `parse_date` parses an ISO `YYYY-MM-DD` string, and `parse_invoice` builds an `Invoice` from a dict, accepting `balance_cents` as an int or an integer string. It imports `Invoice` inside `parse_invoice` because `models` already imports from this module.
